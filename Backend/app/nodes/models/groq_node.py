from app.nodes.base import BaseNode
from app.core.model_utils import build_chat_model, model_import_and_init


class ChatGroqNode(BaseNode):
    node_type = "chat_groq"
    category = "models"
    display_name = "ChatGroq"
    description = "Groq-hosted models (Llama 3, Mixtral, Gemma)"
    fields = [
        {"key": "model", "label": "Model", "type": "select",
         "options": ["llama-3.3-70b-versatile", "llama-3.1-8b-instant", "mixtral-8x7b-32768", "gemma2-9b-it"], "default": "llama-3.3-70b-versatile"},
        {"key": "apiKey", "label": "API Key (leave empty for env)", "type": "text", "default": ""},
        {"key": "systemPrompt", "label": "System Prompt", "type": "textarea", "default": "You are a helpful assistant."},
        {"key": "temperature", "label": "Temperature", "type": "range", "min": 0, "max": 2, "step": 0.1, "default": 0.7},
    ]
    input_ports = [{"id": "in", "label": "Input"}]
    output_ports = [{"id": "out", "label": "Output"}]

    def execute(self, state: dict, config: dict) -> dict:
        from langchain_core.messages import SystemMessage
        model = build_chat_model("groq", config)
        system_prompt = config.get("systemPrompt", "You are a helpful assistant.")
        msgs = [SystemMessage(content=system_prompt)] + state["messages"]
        response = model.invoke(msgs)
        return {"messages": [response], "current_output": response.content}

    def generate_code(self, node_id: str, config: dict) -> dict:
        safe_id = node_id.replace("-", "_")
        imp, init = model_import_and_init("groq", config)
        system_prompt = config.get("systemPrompt", "You are a helpful assistant.")
        return {
            "imports": {imp},
            "code": f"""
{safe_id}_model = {init}

def {safe_id}(state):
    msgs = [SystemMessage(content={repr(system_prompt)})] + state["messages"]
    response = {safe_id}_model.invoke(msgs)
    return {{"messages": [response], "current_output": response.content}}
""",
            "registration": f'graph.add_node("{node_id}", {safe_id})',
        }
