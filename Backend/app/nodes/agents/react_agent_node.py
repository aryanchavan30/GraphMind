from app.nodes.base import BaseNode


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
