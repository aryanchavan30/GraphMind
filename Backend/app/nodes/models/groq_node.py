from app.nodes.base import BaseNode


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
