from app.nodes.base import BaseNode
from app.core.model_utils import build_chat_model, model_import_and_init


class ChatOllamaNode(BaseNode):
    node_type = "chat_ollama"
    category = "models"
    display_name = "ChatOllama"
    description = "Ollama local models (Llama, Mistral, Phi, etc.)"
    fields = [
        {"key": "model", "label": "Model", "type": "text", "default": "llama3.2"},
        {"key": "baseUrl", "label": "Ollama Base URL", "type": "text", "default": "http://localhost:11434"},
        {"key": "systemPrompt", "label": "System Prompt", "type": "textarea", "default": "You are a helpful assistant."},
        {"key": "temperature", "label": "Temperature", "type": "range", "min": 0, "max": 2, "step": 0.1, "default": 0.7},
    ]
    input_ports = [{"id": "in", "label": "Input"}]
    output_ports = [{"id": "out", "label": "Output"}]

    def execute(self, state: dict, config: dict) -> dict:
        from langchain_core.messages import SystemMessage
        model = build_chat_model("ollama", config)
        system_prompt = config.get("systemPrompt", "You are a helpful assistant.")
        msgs = [SystemMessage(content=system_prompt)] + state["messages"]
        response = model.invoke(msgs)
        return {"messages": [response], "current_output": response.content}

    def generate_code(self, node_id: str, config: dict) -> dict:
        safe_id = node_id.replace("-", "_")
        imp, init = model_import_and_init("ollama", config)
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
