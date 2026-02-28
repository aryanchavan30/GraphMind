from app.nodes.base import BaseNode
from app.core.model_utils import build_chat_model, model_import_and_init


class RAGChainNode(BaseNode):
    node_type = "rag_chain"
    category = "rag"
    display_name = "RAG Chain"
    description = "Generate answer using retrieved context and LLM"
    fields = [
        {"key": "provider", "label": "LLM Provider", "type": "select",
         "options": ["openai", "groq", "ollama"], "default": "groq"},
        {"key": "model", "label": "Model", "type": "text",
         "default": "llama-3.3-70b-versatile"},
        {"key": "apiKey", "label": "API Key (leave empty for env)", "type": "text", "default": ""},
        {"key": "promptTemplate", "label": "Prompt Template", "type": "textarea",
         "default": "Use the following context to answer the question.\n\nContext:\n{context}\n\nQuestion:\n{question}\n\nAnswer:"},
        {"key": "temperature", "label": "Temperature", "type": "range",
         "min": 0, "max": 2, "step": 0.1, "default": 0.3},
    ]
    input_ports = [{"id": "in", "label": "Input"}]
    output_ports = [{"id": "out", "label": "Output"}]

    def execute(self, state: dict, config: dict) -> dict:
        from langchain_core.messages import HumanMessage
        provider = config.get("provider", "groq")
        template = config.get("promptTemplate",
            "Use the following context to answer the question.\n\nContext:\n{context}\n\nQuestion:\n{question}\n\nAnswer:")
        context = state.get("data", {}).get("retrieved_context", "")
        question = ""
        msgs = state.get("messages", [])
        if msgs:
            question = msgs[-1].content if hasattr(msgs[-1], "content") else str(msgs[-1])
        prompt_text = template.replace("{context}", context).replace("{question}", question)
        llm = build_chat_model(provider, config)
        response = llm.invoke([HumanMessage(content=prompt_text)])
        return {"messages": [response], "current_output": response.content}

    def generate_code(self, node_id: str, config: dict) -> dict:
        safe_id = node_id.replace("-", "_")
        provider = config.get("provider", "groq")
        template = config.get("promptTemplate", "Context:\\n{context}\\n\\nQuestion:\\n{question}\\n\\nAnswer:")
        imp, init = model_import_and_init(provider, config)
        return {
            "imports": {imp},
            "code": f"""
{safe_id}_llm = {init}

def {safe_id}(state):
    template = {repr(template)}
    context = state.get("data", {{}}).get("retrieved_context", "")
    question = state["messages"][-1].content if state["messages"] else ""
    prompt = template.replace("{{context}}", context).replace("{{question}}", question)
    response = {safe_id}_llm.invoke([HumanMessage(content=prompt)])
    return {{"messages": [response], "current_output": response.content}}
""",
            "registration": f'graph.add_node("{node_id}", {safe_id})',
        }
