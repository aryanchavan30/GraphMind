"""
Workflow Executor — builds a real LangGraph StateGraph from the visual
node/edge JSON and streams execution via callbacks.
"""

import os
import operator
import asyncio
import json
from typing import Any, Annotated, TypedDict, Callable
from langgraph.graph import StateGraph, START, END
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage, BaseMessage


# ── Reducers ─────────────────────────────────────────────────────────────────

def _replace(_, new):
    """Reducer: last writer wins (for parallel branches)."""
    return new


# ── LangGraph State ──────────────────────────────────────────────────────────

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


# ── Model builder ────────────────────────────────────────────────────────────

def build_model(node_type: str, config: dict):
    """Instantiate a LangChain chat model from node type + config."""
    if node_type == "chat_openai":
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(
            model=config.get("model", "gpt-4o-mini"),
            temperature=float(config.get("temperature", 0.7)),
            api_key=config.get("apiKey") or os.getenv("OPENAI_API_KEY", ""),
        )
    elif node_type == "chat_groq":
        from langchain_groq import ChatGroq
        return ChatGroq(
            model=config.get("model", "llama-3.3-70b-versatile"),
            temperature=float(config.get("temperature", 0.7)),
            api_key=config.get("apiKey") or os.getenv("GROQ_API_KEY", ""),
        )
    elif node_type == "chat_ollama":
        from langchain_ollama import ChatOllama
        return ChatOllama(
            model=config.get("model", "llama3.2"),
            base_url=config.get("baseUrl", "http://localhost:11434"),
            temperature=float(config.get("temperature", 0.7)),
        )
    else:
        raise ValueError(f"Unknown model type: {node_type}")


def build_agent_model(config: dict):
    """Build a model for the ReAct agent node based on its provider config."""
    provider = config.get("provider", "groq")
    if provider == "openai":
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(
            model=config.get("model", "gpt-4o-mini"),
            temperature=float(config.get("temperature", 0.3)),
            api_key=config.get("apiKey") or os.getenv("OPENAI_API_KEY", ""),
        )
    elif provider == "ollama":
        from langchain_ollama import ChatOllama
        return ChatOllama(
            model=config.get("model", "llama3.2"),
            base_url=config.get("baseUrl", "http://localhost:11434"),
            temperature=float(config.get("temperature", 0.3)),
        )
    else:  # groq
        from langchain_groq import ChatGroq
        return ChatGroq(
            model=config.get("model", "llama-3.3-70b-versatile"),
            temperature=float(config.get("temperature", 0.3)),
            api_key=config.get("apiKey") or os.getenv("GROQ_API_KEY", ""),
        )


# ── Graph builder ────────────────────────────────────────────────────────────

def build_graph(graph_data: dict) -> Any:
    """
    Build a compiled LangGraph StateGraph from the visual node/edge JSON.

    Input/Output nodes map to START/END.
    Model nodes become LangGraph node functions that invoke the LLM.
    Agent nodes use create_react_agent under the hood.
    """
    raw_nodes = graph_data.get("nodes", [])
    raw_edges = graph_data.get("edges", [])

    # Extract node_type and config from ReactFlow node format
    node_map: dict[str, dict] = {}
    for n in raw_nodes:
        data = n.get("data", {})
        node_map[n["id"]] = {
            "id": n["id"],
            "type": data.get("node_type", "") or n.get("type", ""),
            "config": data.get("config", {}),
        }

    # Build adjacency (skip special handle connections like tools/model/memory)
    adjacency: dict[str, list[str]] = {nid: [] for nid in node_map}
    for e in raw_edges:
        src = e.get("source", e.get("sourceId", ""))
        tgt = e.get("target", e.get("targetId", ""))
        handle = e.get("targetHandle", "in")
        if handle in ("tools", "model", "memory", "embeddings", "vectorstore", "context"):
            continue  # these are sub-connections, not flow edges
        if src in adjacency:
            adjacency[src].append(tgt)

    # Build the StateGraph
    graph = StateGraph(State)

    for nid, node in node_map.items():
        ntype = node["type"]
        config = node["config"]

        if ntype in ("input", "output"):
            continue  # mapped to START/END

        if ntype in ("chat_openai", "chat_groq", "chat_ollama"):
            model = build_model(ntype, config)
            system_prompt = config.get("systemPrompt", "You are a helpful assistant.")

            # Closure to capture model + prompt
            def make_model_node(m, sp):
                def model_node(state: State) -> dict:
                    msgs = [SystemMessage(content=sp)] + state["messages"]
                    response = m.invoke(msgs)
                    return {"messages": [response], "current_output": response.content}
                return model_node

            graph.add_node(nid, make_model_node(model, system_prompt))

        elif ntype == "react_agent":
            model = build_agent_model(config)
            system_prompt = config.get("systemPrompt", "You are a helpful AI agent.")

            def make_agent_node(m, sp):
                def agent_node(state: State) -> dict:
                    msgs = [SystemMessage(content=sp)] + state["messages"]
                    response = m.invoke(msgs)
                    return {"messages": [response], "current_output": response.content}
                return agent_node

            graph.add_node(nid, make_agent_node(model, system_prompt))

        elif ntype == "tool_web_search":
            def web_search_node(state: State) -> dict:
                return {
                    "messages": [AIMessage(content="[Web search tool: connect to an agent node]")],
                    "current_output": "Web search placeholder",
                }
            graph.add_node(nid, web_search_node)

        elif ntype == "postgres_query":
            def make_pg_node(cfg):
                def pg_node(state: State) -> dict:
                    import psycopg2
                    conn = psycopg2.connect(cfg.get("connectionString", ""))
                    try:
                        cur = conn.cursor()
                        cur.execute(cfg.get("query", "SELECT 1"))
                        if cur.description:
                            cols = [d[0] for d in cur.description]
                            rows = cur.fetchall()
                            result = str([dict(zip(cols, r)) for r in rows])
                        else:
                            conn.commit()
                            result = f"Rows affected: {cur.rowcount}"
                    finally:
                        conn.close()
                    return {"messages": [AIMessage(content=result)], "current_output": result}
                return pg_node
            graph.add_node(nid, make_pg_node(config))

        elif ntype == "mysql_query":
            def make_mysql_node(cfg):
                def mysql_node(state: State) -> dict:
                    import mysql.connector
                    conn = mysql.connector.connect(
                        host=cfg.get("host", "localhost"),
                        port=int(cfg.get("port", 3306)),
                        user=cfg.get("user", "root"),
                        password=cfg.get("password", ""),
                        database=cfg.get("database", ""),
                    )
                    try:
                        cur = conn.cursor(dictionary=True)
                        cur.execute(cfg.get("query", "SELECT 1"))
                        if cur.description:
                            result = str(cur.fetchall())
                        else:
                            conn.commit()
                            result = f"Rows affected: {cur.rowcount}"
                    finally:
                        conn.close()
                    return {"messages": [AIMessage(content=result)], "current_output": result}
                return mysql_node
            graph.add_node(nid, make_mysql_node(config))

        elif ntype == "memory_short_term":
            def memory_node(state: State) -> dict:
                return state  # passthrough, checkpointer handled at compile time
            graph.add_node(nid, memory_node)

        elif ntype == "doc_loader":
            def make_doc_loader(cfg):
                def doc_loader_node(state: State) -> dict:
                    from langchain_core.documents import Document
                    source_type = cfg.get("sourceType", "text")
                    source = cfg.get("source", "")
                    docs = []
                    try:
                        if source_type == "pdf":
                            if not source or not os.path.isfile(source):
                                return {"documents": [], "current_output": f"Error: PDF file not found at '{source}'. Upload a file or provide a valid path."}
                            from langchain_community.document_loaders import PDFPlumberLoader
                            loader = PDFPlumberLoader(source)
                            docs = loader.load()
                        elif source_type == "url":
                            if not source or not source.startswith(("http://", "https://")):
                                return {"documents": [], "current_output": f"Error: Invalid URL '{source}'. Provide a URL starting with http:// or https://"}
                            from langchain_community.document_loaders import WebBaseLoader
                            loader = WebBaseLoader(source)
                            docs = loader.load()
                        elif source_type == "csv":
                            if not source or not os.path.isfile(source):
                                return {"documents": [], "current_output": f"Error: CSV file not found at '{source}'. Upload a file or provide a valid path."}
                            from langchain_community.document_loaders import CSVLoader
                            loader = CSVLoader(source)
                            docs = loader.load()
                        else:  # text
                            docs = [Document(page_content=source, metadata={"source": "raw_text"})]
                    except ImportError as e:
                        pkg = str(e).split("'")[-2] if "'" in str(e) else str(e)
                        return {"documents": [], "current_output": f"Error: Missing package. Run: pip install {pkg}"}
                    return {
                        "documents": docs,
                        "current_output": f"Loaded {len(docs)} document(s)",
                    }
                return doc_loader_node
            graph.add_node(nid, make_doc_loader(config))

        elif ntype == "text_splitter":
            def make_text_splitter(cfg):
                def text_splitter_node(state: State) -> dict:
                    try:
                        from langchain_text_splitters import RecursiveCharacterTextSplitter
                    except ImportError:
                        return {"chunks": [], "current_output": "Error: Missing package. Run: pip install langchain-text-splitters"}
                    chunk_size = int(cfg.get("chunkSize", 1000))
                    chunk_overlap = int(cfg.get("chunkOverlap", 200))
                    splitter = RecursiveCharacterTextSplitter(
                        chunk_size=chunk_size, chunk_overlap=chunk_overlap
                    )
                    docs = state.get("documents", [])
                    chunks = splitter.split_documents(docs) if docs else []
                    return {
                        "chunks": chunks,
                        "current_output": f"Split into {len(chunks)} chunk(s)",
                    }
                return text_splitter_node
            graph.add_node(nid, make_text_splitter(config))

        elif ntype == "embeddings":
            def make_embeddings(cfg):
                def embeddings_node(state: State) -> dict:
                    provider = cfg.get("provider", "openai")
                    model_name = cfg.get("model", "text-embedding-3-small")
                    api_key = cfg.get("apiKey", "")
                    try:
                        if provider == "openai":
                            from langchain_openai import OpenAIEmbeddings
                            emb = OpenAIEmbeddings(
                                model=model_name,
                                api_key=api_key or os.getenv("OPENAI_API_KEY", ""),
                            )
                        elif provider == "huggingface":
                            from langchain_huggingface import HuggingFaceEmbeddings
                            emb = HuggingFaceEmbeddings(model_name=model_name)
                        else:  # ollama
                            from langchain_ollama import OllamaEmbeddings
                            emb = OllamaEmbeddings(model=model_name)
                    except ImportError as e:
                        pkg = str(e).split("'")[-2] if "'" in str(e) else str(e)
                        return {"embeddings": [], "current_output": f"Error: Missing package. Run: pip install {pkg}"}
                    return {
                        "embeddings": [emb],
                        "current_output": f"Embeddings model ready ({provider}/{model_name})",
                    }
                return embeddings_node
            graph.add_node(nid, make_embeddings(config))

        elif ntype == "vector_store":
            def make_vector_store(cfg):
                def vector_store_node(state: State) -> dict:
                    provider = cfg.get("provider", "faiss")
                    chunks = state.get("chunks", [])
                    emb_list = state.get("embeddings", [])
                    emb = emb_list[0] if emb_list else None
                    if not emb:
                        return {"current_output": "Error: No embeddings model found"}
                    if not chunks:
                        return {"current_output": "Error: No chunks to index"}
                    try:
                        if provider == "chroma":
                            from langchain_community.vectorstores import Chroma
                            collection = cfg.get("collectionName", "default")
                            vs = Chroma.from_documents(chunks, emb, collection_name=collection)
                        else:  # faiss
                            from langchain_community.vectorstores import FAISS
                            vs = FAISS.from_documents(chunks, emb)
                    except ImportError as e:
                        pkg = str(e).split("'")[-2] if "'" in str(e) else str(e)
                        return {"current_output": f"Error: Missing package. Run: pip install {pkg}"}
                    retriever = vs.as_retriever()
                    return {
                        "retriever": retriever,
                        "current_output": f"Indexed {len(chunks)} chunks in {provider}",
                    }
                return vector_store_node
            graph.add_node(nid, make_vector_store(config))

        elif ntype == "retriever":
            def make_retriever(cfg):
                def retriever_node(state: State) -> dict:
                    retriever = state.get("retriever")
                    if not retriever:
                        return {"current_output": "Error: No retriever available"}
                    top_k = int(cfg.get("topK", 4))
                    search_type = cfg.get("searchType", "similarity")
                    retriever.search_kwargs = {"k": top_k}
                    if search_type == "mmr":
                        retriever.search_type = "mmr"
                    query = ""
                    msgs = state.get("messages", [])
                    if msgs:
                        query = msgs[-1].content if hasattr(msgs[-1], "content") else str(msgs[-1])
                    results = retriever.invoke(query)
                    context = "\n\n".join(doc.page_content for doc in results)
                    return {
                        "retrieved_context": context,
                        "current_output": f"Retrieved {len(results)} document(s)",
                    }
                return retriever_node
            graph.add_node(nid, make_retriever(config))

        elif ntype == "rag_chain":
            def make_rag_chain(cfg):
                def rag_chain_node(state: State) -> dict:
                    provider = cfg.get("provider", "groq")
                    model_name = cfg.get("model", "llama-3.3-70b-versatile")
                    api_key = cfg.get("apiKey", "")
                    temperature = float(cfg.get("temperature", 0.3))
                    template = cfg.get("promptTemplate",
                        "Use the following context to answer the question.\n\nContext:\n{context}\n\nQuestion:\n{question}\n\nAnswer:")
                    context = state.get("retrieved_context", "")
                    question = ""
                    msgs = state.get("messages", [])
                    if msgs:
                        question = msgs[-1].content if hasattr(msgs[-1], "content") else str(msgs[-1])
                    prompt_text = template.replace("{context}", context).replace("{question}", question)
                    if provider == "openai":
                        from langchain_openai import ChatOpenAI
                        llm = ChatOpenAI(model=model_name, temperature=temperature,
                                         api_key=api_key or os.getenv("OPENAI_API_KEY", ""))
                    elif provider == "ollama":
                        from langchain_ollama import ChatOllama
                        llm = ChatOllama(model=model_name, temperature=temperature)
                    else:  # groq
                        from langchain_groq import ChatGroq
                        llm = ChatGroq(model=model_name, temperature=temperature,
                                       api_key=api_key or os.getenv("GROQ_API_KEY", ""))
                    response = llm.invoke([HumanMessage(content=prompt_text)])
                    return {
                        "messages": [response],
                        "current_output": response.content,
                    }
                return rag_chain_node
            graph.add_node(nid, make_rag_chain(config))

        elif ntype == "intent_classifier":
            def make_classifier(cfg):
                def classifier_node(state: State) -> dict:
                    provider = cfg.get("provider", "groq")
                    model_name = cfg.get("model", "llama-3.3-70b-versatile")
                    api_key = cfg.get("apiKey", "")
                    temperature = float(cfg.get("temperature", 0))
                    intents = cfg.get("intents", ["greeting", "question", "complaint"])
                    prompt_template = cfg.get("classificationPrompt",
                        "Classify the following user message into exactly one of these intents: {intents}.\n\nMessage: {message}\n\nRespond with ONLY the intent label, nothing else.")
                    message = ""
                    msgs = state.get("messages", [])
                    if msgs:
                        message = msgs[-1].content if hasattr(msgs[-1], "content") else str(msgs[-1])
                    prompt_text = prompt_template.replace("{intents}", ", ".join(intents)).replace("{message}", message)
                    if provider == "openai":
                        from langchain_openai import ChatOpenAI
                        llm = ChatOpenAI(model=model_name, temperature=temperature,
                                         api_key=api_key or os.getenv("OPENAI_API_KEY", ""))
                    elif provider == "ollama":
                        from langchain_ollama import ChatOllama
                        llm = ChatOllama(model=model_name, temperature=temperature)
                    else:  # groq
                        from langchain_groq import ChatGroq
                        llm = ChatGroq(model=model_name, temperature=temperature,
                                       api_key=api_key or os.getenv("GROQ_API_KEY", ""))
                    response = llm.invoke([HumanMessage(content=prompt_text)])
                    classified = response.content.strip().lower()
                    # Match to closest intent
                    matched = intents[0] if intents else "unknown"
                    for intent in intents:
                        if intent.lower() == classified:
                            matched = intent
                            break
                    return {
                        "intent": matched,
                        "current_output": f"Intent: {matched}",
                    }
                return classifier_node
            graph.add_node(nid, make_classifier(config))

        elif ntype == "custom_recipe":
            def make_recipe(cfg):
                def recipe_node(state: State) -> dict:
                    provider = cfg.get("provider", "groq")
                    model_name = cfg.get("model", "llama-3.3-70b-versatile")
                    api_key = cfg.get("apiKey", "")
                    temperature = float(cfg.get("temperature", 0.7))
                    template = cfg.get("promptTemplate", "{input}")
                    variables_raw = cfg.get("variables", "{}")
                    try:
                        variables = json.loads(variables_raw) if isinstance(variables_raw, str) else variables_raw
                    except json.JSONDecodeError:
                        variables = {}
                    # Get input from last message
                    input_text = ""
                    msgs = state.get("messages", [])
                    if msgs:
                        input_text = msgs[-1].content if hasattr(msgs[-1], "content") else str(msgs[-1])
                    prompt_text = template.replace("{input}", input_text)
                    for k, v in variables.items():
                        prompt_text = prompt_text.replace(f"{{{k}}}", str(v))
                    if provider == "openai":
                        from langchain_openai import ChatOpenAI
                        llm = ChatOpenAI(model=model_name, temperature=temperature,
                                         api_key=api_key or os.getenv("OPENAI_API_KEY", ""))
                    elif provider == "ollama":
                        from langchain_ollama import ChatOllama
                        llm = ChatOllama(model=model_name, temperature=temperature)
                    else:  # groq
                        from langchain_groq import ChatGroq
                        llm = ChatGroq(model=model_name, temperature=temperature,
                                       api_key=api_key or os.getenv("GROQ_API_KEY", ""))
                    response = llm.invoke([HumanMessage(content=prompt_text)])
                    return {
                        "messages": [response],
                        "current_output": response.content,
                    }
                return recipe_node
            graph.add_node(nid, make_recipe(config))

        else:
            # Unknown node → passthrough
            def passthrough(state: State) -> dict:
                return state
            graph.add_node(nid, passthrough)

    # ── Identify classifier nodes for conditional edges ─────────────────
    classifier_ids = set()
    for nid, node in node_map.items():
        if node["type"] == "intent_classifier":
            classifier_ids.add(nid)

    # ── Collect edges from classifiers grouped by sourceHandle ────────
    classifier_edges: dict[str, dict[str, str]] = {cid: {} for cid in classifier_ids}
    normal_edges = []

    for e in raw_edges:
        src_id = e.get("source", e.get("sourceId", ""))
        tgt_id = e.get("target", e.get("targetId", ""))
        handle = e.get("targetHandle", "in")
        source_handle = e.get("sourceHandle", "out")

        if handle in ("tools", "model", "memory", "embeddings", "vectorstore", "context"):
            continue

        if src_id in classifier_ids and source_handle != "out":
            # This is a conditional edge — sourceHandle is the intent label
            tgt_node = node_map.get(tgt_id)
            if tgt_node:
                tgt_name = END if tgt_node["type"] == "output" else tgt_id
                classifier_edges[src_id][source_handle] = tgt_name
        else:
            normal_edges.append(e)

    # ── Wire normal edges ─────────────────────────────────────────────
    for e in normal_edges:
        src_id = e.get("source", e.get("sourceId", ""))
        tgt_id = e.get("target", e.get("targetId", ""))

        src_node = node_map.get(src_id)
        tgt_node = node_map.get(tgt_id)
        if not src_node or not tgt_node:
            continue

        src_name = START if src_node["type"] == "input" else src_id
        tgt_name = END if tgt_node["type"] == "output" else tgt_id

        try:
            graph.add_edge(src_name, tgt_name)
        except Exception as ex:
            print(f"[warn] Could not add edge {src_name} → {tgt_name}: {ex}")

    # ── Wire conditional edges for classifiers ────────────────────────
    for cid, intent_map in classifier_edges.items():
        if not intent_map:
            continue

        def make_routing_fn(mapping):
            def routing_fn(state: State) -> str:
                intent = state.get("intent", "")
                if intent in mapping:
                    return intent
                # Fallback to first mapped intent
                return next(iter(mapping))
            return routing_fn

        try:
            graph.add_conditional_edges(cid, make_routing_fn(intent_map), intent_map)
        except Exception as ex:
            print(f"[warn] Could not add conditional edges for {cid}: {ex}")

    return graph.compile()


# ── Execute ──────────────────────────────────────────────────────────────────

async def execute_workflow(
    graph_data: dict,
    user_input: dict[str, Any],
    on_node_start: Callable | None = None,
    on_node_complete: Callable | None = None,
    on_node_error: Callable | None = None,
) -> dict[str, Any]:
    """
    Build a LangGraph StateGraph from graph_data, run it with astream(),
    and send per-node callbacks.
    """
    compiled_graph = build_graph(graph_data)

    initial_state: State = {
        "messages": [HumanMessage(content=user_input.get("text", ""))],
        "current_output": "",
        "documents": [],
        "chunks": [],
        "embeddings": [],
        "retriever": None,
        "retrieved_context": "",
        "intent": "",
        "metadata": {},
    }

    final_output = ""

    try:
        async for event in compiled_graph.astream(initial_state):
            for node_id, node_output in event.items():
                if on_node_start:
                    await on_node_start(node_id)

                if isinstance(node_output, dict):
                    current = node_output.get("current_output", "")
                    if current:
                        final_output = current

                    if on_node_complete:
                        await on_node_complete(node_id, {"text": current})
    except Exception as e:
        if on_node_error:
            await on_node_error("graph", str(e))
        raise

    return {"text": final_output}
