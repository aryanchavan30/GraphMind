from app.nodes.base import BaseNode


class IntentClassifierNode(BaseNode):
    node_type = "intent_classifier"
    category = "classifiers"
    display_name = "Intent Classifier"
    description = "Classify input intent and route to different branches"
    fields = [
        {"key": "provider", "label": "LLM Provider", "type": "select",
         "options": ["openai", "groq", "ollama"], "default": "groq"},
        {"key": "model", "label": "Model", "type": "text",
         "default": "llama-3.3-70b-versatile"},
        {"key": "apiKey", "label": "API Key (leave empty for env)", "type": "text", "default": ""},
        {"key": "intents", "label": "Intent Labels", "type": "dynamic_list",
         "default": ["greeting", "question", "complaint"],
         "placeholder": "Enter intent label..."},
        {"key": "classificationPrompt", "label": "Classification Prompt", "type": "textarea",
         "default": "Classify the following user message into exactly one of these intents: {intents}.\n\nMessage: {message}\n\nRespond with ONLY the intent label, nothing else."},
        {"key": "temperature", "label": "Temperature", "type": "range",
         "min": 0, "max": 2, "step": 0.1, "default": 0},
    ]
    input_ports = [{"id": "in", "label": "Input"}]
    output_ports = [{"id": "out", "label": "Output"}]
