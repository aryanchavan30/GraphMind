from app.nodes.base import BaseNode


class EmbeddingsNode(BaseNode):
    node_type = "embeddings"
    category = "rag"
    display_name = "Embeddings"
    description = "Create embedding model for vector operations"
    fields = [
        {"key": "provider", "label": "Provider", "type": "select",
         "options": ["openai", "huggingface", "ollama"], "default": "openai"},
        {"key": "model", "label": "Model", "type": "text",
         "default": "text-embedding-3-small"},
        {"key": "apiKey", "label": "API Key (leave empty for env)", "type": "text", "default": ""},
    ]
    input_ports = [{"id": "in", "label": "Input"}]
    output_ports = [{"id": "out", "label": "Embeddings"}]
