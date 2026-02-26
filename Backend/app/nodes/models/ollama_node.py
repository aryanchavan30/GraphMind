from app.nodes.base import BaseNode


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
