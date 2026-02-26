from app.nodes.base import BaseNode


class ChatOpenAINode(BaseNode):
    node_type = "chat_openai"
    category = "models"
    display_name = "ChatOpenAI"
    description = "OpenAI chat model (GPT-4o, GPT-4, GPT-3.5)"
    fields = [
        {"key": "model", "label": "Model", "type": "select",
         "options": ["gpt-4o", "gpt-4o-mini", "gpt-4-turbo", "gpt-3.5-turbo"], "default": "gpt-4o-mini"},
        {"key": "apiKey", "label": "API Key (leave empty for env)", "type": "text", "default": ""},
        {"key": "systemPrompt", "label": "System Prompt", "type": "textarea", "default": "You are a helpful assistant."},
        {"key": "temperature", "label": "Temperature", "type": "range", "min": 0, "max": 2, "step": 0.1, "default": 0.7},
    ]
    input_ports = [{"id": "in", "label": "Input"}]
    output_ports = [{"id": "out", "label": "Output"}]
