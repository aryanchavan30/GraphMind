from fastapi import APIRouter
from pydantic import BaseModel
from typing import Any

router = APIRouter()


class ExportRequest(BaseModel):
    graph_data: dict[str, Any]


@router.post("/api/export")
async def export_code(req: ExportRequest):
    """Generate a runnable Python script from the workflow graph."""
    raw_nodes = req.graph_data.get("nodes", [])
    raw_edges = req.graph_data.get("edges", [])

    node_map: dict[str, dict] = {}
    for n in raw_nodes:
        data = n.get("data", {})
        node_map[n["id"]] = {
            "id": n["id"],
            "type": data.get("node_type", "") or n.get("type", ""),
            "config": data.get("config", {}),
        }

    # Collect imports
    imports = set()
    imports.add("import os")
    imports.add("import operator")
    imports.add("import asyncio")
    imports.add("from typing import Any, Annotated, TypedDict")
    imports.add("from langgraph.graph import StateGraph, START, END")
    imports.add("from langchain_core.messages import HumanMessage, AIMessage, SystemMessage, BaseMessage")

    node_funcs = []
    node_registrations = []
    edge_lines = []

    # Identify classifier nodes
    classifier_ids = set()
    for nid, node in node_map.items():
        if node["type"] == "intent_classifier":
            classifier_ids.add(nid)

    for nid, node in node_map.items():
        ntype = node["type"]
        config = node["config"]
        safe_id = nid.replace("-", "_")

        if ntype in ("input", "output"):
            continue

        if ntype in ("chat_openai", "chat_groq", "chat_ollama"):
            model_name = config.get("model", "gpt-4o-mini")
            temperature = config.get("temperature", 0.7)
            api_key_env = "OPENAI_API_KEY" if "openai" in ntype else ("GROQ_API_KEY" if "groq" in ntype else "")
            system_prompt = config.get("systemPrompt", "You are a helpful assistant.")

            if "openai" in ntype:
                imports.add("from langchain_openai import ChatOpenAI")
                model_class = "ChatOpenAI"
                model_init = f'ChatOpenAI(model="{model_name}", temperature={temperature}, api_key=os.getenv("{api_key_env}", ""))'
            elif "groq" in ntype:
                imports.add("from langchain_groq import ChatGroq")
                model_class = "ChatGroq"
                model_init = f'ChatGroq(model="{model_name}", temperature={temperature}, api_key=os.getenv("{api_key_env}", ""))'
            else:
                imports.add("from langchain_ollama import ChatOllama")
                base_url = config.get("baseUrl", "http://localhost:11434")
                model_init = f'ChatOllama(model="{model_name}", temperature={temperature}, base_url="{base_url}")'

            node_funcs.append(f"""
{safe_id}_model = {model_init}

def {safe_id}(state):
    msgs = [SystemMessage(content={repr(system_prompt)})] + state["messages"]
    response = {safe_id}_model.invoke(msgs)
    return {{"messages": [response], "current_output": response.content}}
""")
            node_registrations.append(f'graph.add_node("{nid}", {safe_id})')

        elif ntype == "doc_loader":
            imports.add("from langchain_core.documents import Document")
            source_type = config.get("sourceType", "text")
            source = config.get("source", "")
            if source_type == "pdf":
                imports.add("from langchain_community.document_loaders import PDFPlumberLoader")
                loader_code = f'PDFPlumberLoader({repr(source)}).load()'
            elif source_type == "url":
                imports.add("from langchain_community.document_loaders import WebBaseLoader")
                loader_code = f'WebBaseLoader({repr(source)}).load()'
            elif source_type == "csv":
                imports.add("from langchain_community.document_loaders import CSVLoader")
                loader_code = f'CSVLoader({repr(source)}).load()'
            else:
                loader_code = f'[Document(page_content={repr(source)}, metadata={{"source": "raw_text"}})]'

            node_funcs.append(f"""
def {safe_id}(state):
    docs = {loader_code}
    return {{"documents": docs, "current_output": f"Loaded {{len(docs)}} document(s)"}}
""")
            node_registrations.append(f'graph.add_node("{nid}", {safe_id})')

        elif ntype == "text_splitter":
            imports.add("from langchain_text_splitters import RecursiveCharacterTextSplitter")
            chunk_size = config.get("chunkSize", 1000)
            chunk_overlap = config.get("chunkOverlap", 200)
            node_funcs.append(f"""
def {safe_id}(state):
    splitter = RecursiveCharacterTextSplitter(chunk_size={chunk_size}, chunk_overlap={chunk_overlap})
    chunks = splitter.split_documents(state.get("documents", []))
    return {{"chunks": chunks, "current_output": f"Split into {{len(chunks)}} chunk(s)"}}
""")
            node_registrations.append(f'graph.add_node("{nid}", {safe_id})')

        elif ntype == "embeddings":
            provider = config.get("provider", "openai")
            model_name = config.get("model", "text-embedding-3-small")
            if provider == "openai":
                imports.add("from langchain_openai import OpenAIEmbeddings")
                emb_init = f'OpenAIEmbeddings(model="{model_name}", api_key=os.getenv("OPENAI_API_KEY", ""))'
            elif provider == "huggingface":
                imports.add("from langchain_huggingface import HuggingFaceEmbeddings")
                emb_init = f'HuggingFaceEmbeddings(model_name="{model_name}")'
            else:
                imports.add("from langchain_ollama import OllamaEmbeddings")
                emb_init = f'OllamaEmbeddings(model="{model_name}")'

            node_funcs.append(f"""
{safe_id}_emb = {emb_init}

def {safe_id}(state):
    return {{"embeddings": [{safe_id}_emb], "current_output": "Embeddings model ready"}}
""")
            node_registrations.append(f'graph.add_node("{nid}", {safe_id})')

        elif ntype == "vector_store":
            provider = config.get("provider", "faiss")
            if provider == "chroma":
                imports.add("from langchain_community.vectorstores import Chroma")
                collection = config.get("collectionName", "default")
                vs_code = f'Chroma.from_documents(state["chunks"], state["embeddings"][0], collection_name="{collection}")'
            else:
                imports.add("from langchain_community.vectorstores import FAISS")
                vs_code = f'FAISS.from_documents(state["chunks"], state["embeddings"][0])'

            node_funcs.append(f"""
def {safe_id}(state):
    vs = {vs_code}
    return {{"retriever": vs.as_retriever(), "current_output": f"Indexed {{len(state['chunks'])}} chunks"}}
""")
            node_registrations.append(f'graph.add_node("{nid}", {safe_id})')

        elif ntype == "retriever":
            top_k = config.get("topK", 4)
            node_funcs.append(f"""
def {safe_id}(state):
    retriever = state["retriever"]
    retriever.search_kwargs = {{"k": {top_k}}}
    query = state["messages"][-1].content if state["messages"] else ""
    results = retriever.invoke(query)
    context = "\\n\\n".join(doc.page_content for doc in results)
    return {{"retrieved_context": context, "current_output": f"Retrieved {{len(results)}} document(s)"}}
""")
            node_registrations.append(f'graph.add_node("{nid}", {safe_id})')

        elif ntype == "rag_chain":
            provider = config.get("provider", "groq")
            model_name = config.get("model", "llama-3.3-70b-versatile")
            temperature = config.get("temperature", 0.3)
            template = config.get("promptTemplate", "Context:\\n{context}\\n\\nQuestion:\\n{question}\\n\\nAnswer:")
            api_key_env = "OPENAI_API_KEY" if provider == "openai" else "GROQ_API_KEY"
            if provider == "openai":
                imports.add("from langchain_openai import ChatOpenAI")
                llm_init = f'ChatOpenAI(model="{model_name}", temperature={temperature}, api_key=os.getenv("{api_key_env}", ""))'
            elif provider == "ollama":
                imports.add("from langchain_ollama import ChatOllama")
                llm_init = f'ChatOllama(model="{model_name}", temperature={temperature})'
            else:
                imports.add("from langchain_groq import ChatGroq")
                llm_init = f'ChatGroq(model="{model_name}", temperature={temperature}, api_key=os.getenv("{api_key_env}", ""))'

            node_funcs.append(f"""
{safe_id}_llm = {llm_init}

def {safe_id}(state):
    template = {repr(template)}
    context = state.get("retrieved_context", "")
    question = state["messages"][-1].content if state["messages"] else ""
    prompt = template.replace("{{context}}", context).replace("{{question}}", question)
    response = {safe_id}_llm.invoke([HumanMessage(content=prompt)])
    return {{"messages": [response], "current_output": response.content}}
""")
            node_registrations.append(f'graph.add_node("{nid}", {safe_id})')

        elif ntype == "intent_classifier":
            provider = config.get("provider", "groq")
            model_name = config.get("model", "llama-3.3-70b-versatile")
            temperature = config.get("temperature", 0)
            intents = config.get("intents", ["greeting", "question", "complaint"])
            cls_prompt = config.get("classificationPrompt", "Classify into: {intents}.\\nMessage: {message}\\nIntent:")
            api_key_env = "OPENAI_API_KEY" if provider == "openai" else "GROQ_API_KEY"
            if provider == "openai":
                imports.add("from langchain_openai import ChatOpenAI")
                llm_init = f'ChatOpenAI(model="{model_name}", temperature={temperature}, api_key=os.getenv("{api_key_env}", ""))'
            elif provider == "ollama":
                imports.add("from langchain_ollama import ChatOllama")
                llm_init = f'ChatOllama(model="{model_name}", temperature={temperature})'
            else:
                imports.add("from langchain_groq import ChatGroq")
                llm_init = f'ChatGroq(model="{model_name}", temperature={temperature}, api_key=os.getenv("{api_key_env}", ""))'

            node_funcs.append(f"""
{safe_id}_llm = {llm_init}

def {safe_id}(state):
    intents = {repr(intents)}
    template = {repr(cls_prompt)}
    message = state["messages"][-1].content if state["messages"] else ""
    prompt = template.replace("{{intents}}", ", ".join(intents)).replace("{{message}}", message)
    response = {safe_id}_llm.invoke([HumanMessage(content=prompt)])
    classified = response.content.strip().lower()
    matched = intents[0]
    for intent in intents:
        if intent.lower() == classified:
            matched = intent
            break
    return {{"intent": matched, "current_output": f"Intent: {{matched}}"}}
""")
            node_registrations.append(f'graph.add_node("{nid}", {safe_id})')

        elif ntype == "custom_recipe":
            provider = config.get("provider", "groq")
            model_name = config.get("model", "llama-3.3-70b-versatile")
            temperature = config.get("temperature", 0.7)
            template = config.get("promptTemplate", "{input}")
            api_key_env = "OPENAI_API_KEY" if provider == "openai" else "GROQ_API_KEY"
            if provider == "openai":
                imports.add("from langchain_openai import ChatOpenAI")
                llm_init = f'ChatOpenAI(model="{model_name}", temperature={temperature}, api_key=os.getenv("{api_key_env}", ""))'
            elif provider == "ollama":
                imports.add("from langchain_ollama import ChatOllama")
                llm_init = f'ChatOllama(model="{model_name}", temperature={temperature})'
            else:
                imports.add("from langchain_groq import ChatGroq")
                llm_init = f'ChatGroq(model="{model_name}", temperature={temperature}, api_key=os.getenv("{api_key_env}", ""))'

            node_funcs.append(f"""
{safe_id}_llm = {llm_init}

def {safe_id}(state):
    template = {repr(template)}
    input_text = state["messages"][-1].content if state["messages"] else ""
    prompt = template.replace("{{input}}", input_text)
    response = {safe_id}_llm.invoke([HumanMessage(content=prompt)])
    return {{"messages": [response], "current_output": response.content}}
""")
            node_registrations.append(f'graph.add_node("{nid}", {safe_id})')

        else:
            node_funcs.append(f"""
def {safe_id}(state):
    return state
""")
            node_registrations.append(f'graph.add_node("{nid}", {safe_id})')

    # Build edges
    classifier_edge_map: dict[str, dict[str, str]] = {cid: {} for cid in classifier_ids}

    for e in raw_edges:
        src_id = e.get("source", e.get("sourceId", ""))
        tgt_id = e.get("target", e.get("targetId", ""))
        handle = e.get("targetHandle", "in")
        source_handle = e.get("sourceHandle", "out")

        if handle in ("tools", "model", "memory", "embeddings", "vectorstore", "context"):
            continue

        src_node = node_map.get(src_id)
        tgt_node = node_map.get(tgt_id)
        if not src_node or not tgt_node:
            continue

        if src_id in classifier_ids and source_handle != "out":
            tgt_name = "END" if tgt_node["type"] == "output" else f'"{tgt_id}"'
            classifier_edge_map[src_id][source_handle] = tgt_name
        else:
            src_name = "START" if src_node["type"] == "input" else f'"{src_id}"'
            tgt_name = "END" if tgt_node["type"] == "output" else f'"{tgt_id}"'
            edge_lines.append(f"graph.add_edge({src_name}, {tgt_name})")

    # Generate conditional edge code
    for cid, intent_map in classifier_edge_map.items():
        if not intent_map:
            continue
        safe_cid = cid.replace("-", "_")
        mapping_str = ", ".join(f'"{k}": {v}' for k, v in intent_map.items())
        node_funcs.append(f"""
def {safe_cid}_router(state):
    intent = state.get("intent", "")
    mapping = {{{mapping_str}}}
    if intent in mapping:
        return intent
    return "{next(iter(intent_map))}"
""")
        edge_lines.append(f'graph.add_conditional_edges("{cid}", {safe_cid}_router, {{{mapping_str}}})')

    # Assemble the script
    code = f"""#!/usr/bin/env python3
\"\"\"Auto-generated LangGraph workflow script.\"\"\"

{chr(10).join(sorted(imports))}


# ── Reducers ─────────────────────────────────────────────────────────────
def _replace(_, new):
    return new


# ── State ─────────────────────────────────────────────────────────────────
class State(TypedDict):
    messages: Annotated[list[BaseMessage], operator.add]
    current_output: Annotated[str, _replace]
    documents: Annotated[list, _replace]
    chunks: Annotated[list, _replace]
    embeddings: Annotated[list, _replace]
    retriever: Annotated[Any, _replace]
    retrieved_context: Annotated[str, _replace]
    intent: Annotated[str, _replace]
    metadata: Annotated[dict, _replace]


# ── Node functions ────────────────────────────────────────────────────────
{"".join(node_funcs)}

# ── Build graph ───────────────────────────────────────────────────────────
graph = StateGraph(State)

{chr(10).join(node_registrations)}

{chr(10).join(edge_lines)}

compiled = graph.compile()


# ── Run ───────────────────────────────────────────────────────────────────
async def main():
    user_input = input("Enter your message: ")
    initial_state = {{
        "messages": [HumanMessage(content=user_input)],
        "current_output": "",
        "documents": [],
        "chunks": [],
        "embeddings": [],
        "retriever": None,
        "retrieved_context": "",
        "intent": "",
        "metadata": {{}},
    }}

    async for event in compiled.astream(initial_state):
        for node_id, output in event.items():
            if isinstance(output, dict) and output.get("current_output"):
                print(f"[{{node_id}}] {{output['current_output']}}")

    print("\\nDone!")

if __name__ == "__main__":
    asyncio.run(main())
"""

    return {"code": code.strip(), "filename": "workflow.py"}
