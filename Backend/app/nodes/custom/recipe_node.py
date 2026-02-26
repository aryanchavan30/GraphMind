from app.nodes.base import BaseNode


class CustomRecipeNode(BaseNode):
    node_type = "custom_recipe"
    category = "custom"
    display_name = "Custom Recipe"
    description = "Custom LLM recipe with prompt template and variables"
    fields = [
        {"key": "recipeName", "label": "Recipe Name", "type": "text", "default": "My Recipe"},
        {"key": "promptTemplate", "label": "Prompt Template", "type": "textarea",
         "default": "Process the following input:\n\n{input}",
         "placeholder": "Use {input} for user input, and custom {variable} names..."},
        {"key": "variables", "label": "Variables (JSON)", "type": "textarea",
         "default": "{}", "placeholder": '{"key": "value"}'},
        {"key": "provider", "label": "LLM Provider", "type": "select",
         "options": ["openai", "groq", "ollama"], "default": "groq"},
        {"key": "model", "label": "Model", "type": "text",
         "default": "llama-3.3-70b-versatile"},
        {"key": "apiKey", "label": "API Key (leave empty for env)", "type": "text", "default": ""},
        {"key": "temperature", "label": "Temperature", "type": "range",
         "min": 0, "max": 2, "step": 0.1, "default": 0.7},
    ]
    input_ports = [{"id": "in", "label": "Input"}]
    output_ports = [{"id": "out", "label": "Output"}]
