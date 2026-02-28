from app.nodes.base import BaseNode
from app.core.model_utils import build_chat_model, model_import_and_init


class ReActAgentNode(BaseNode):
    node_type = "react_agent"
    category = "agents"
    display_name = "ReAct Agent"
    description = "LangGraph ReAct agent that can use tools and reason step-by-step"
    fields = [
        {"key": "provider", "label": "Model Provider", "type": "select",
         "options": ["groq", "openai", "ollama"], "default": "groq"},
        {"key": "model", "label": "Model Name", "type": "text", "default": "llama-3.3-70b-versatile"},
        {"key": "apiKey", "label": "API Key (leave empty for env)", "type": "text", "default": ""},
        {"key": "systemPrompt", "label": "System Prompt", "type": "textarea",
         "default": "You are a helpful AI agent. Use your tools to answer questions."},
        {"key": "temperature", "label": "Temperature", "type": "range", "min": 0, "max": 2, "step": 0.1, "default": 0.3},
    ]
    input_ports = [
        {"id": "in", "label": "Input"},
        {"id": "tools", "label": "Tools"},
    ]
    output_ports = [{"id": "out", "label": "Output"}]

    def execute(self, state: dict, config: dict) -> dict:
        from langchain_core.messages import SystemMessage
        provider = config.get("provider", "groq")
        model = build_chat_model(provider, config)
        system_prompt = config.get("systemPrompt", "You are a helpful AI agent.")
        msgs = [SystemMessage(content=system_prompt)] + state["messages"]
        response = model.invoke(msgs)
        return {"messages": [response], "current_output": response.content}

    def generate_code(self, node_id: str, config: dict) -> dict:
        safe_id = node_id.replace("-", "_")
        provider = config.get("provider", "groq")
        imp, init = model_import_and_init(provider, config)
        system_prompt = config.get("systemPrompt", "You are a helpful AI agent.")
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
