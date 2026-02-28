import os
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

    def execute(self, state: dict, config: dict) -> dict:
        provider = config.get("provider", "openai")
        model_name = config.get("model", "text-embedding-3-small")
        api_key = config.get("apiKey", "")
        try:
            if provider == "openai":
                from langchain_openai import OpenAIEmbeddings
                emb = OpenAIEmbeddings(
                    model=model_name,
                    api_key=api_key or os.getenv("OPENAI_API_KEY", ""),
                )
            elif provider == "huggingface":
                from langchain_huggingface import HuggingFaceEmbeddings
                emb = HuggingFaceEmbeddings(model_name=model_name)
            else:  # ollama
                from langchain_ollama import OllamaEmbeddings
                emb = OllamaEmbeddings(model=model_name)
        except ImportError as e:
            pkg = str(e).split("'")[-2] if "'" in str(e) else str(e)
            return {"data": {"embeddings": []}, "current_output": f"Error: Missing package. Run: pip install {pkg}"}
        return {
            "data": {"embeddings": [emb]},
            "current_output": f"Embeddings model ready ({provider}/{model_name})",
        }

    def generate_code(self, node_id: str, config: dict) -> dict:
        safe_id = node_id.replace("-", "_")
        provider = config.get("provider", "openai")
        model_name = config.get("model", "text-embedding-3-small")

        if provider == "openai":
            imp = "from langchain_openai import OpenAIEmbeddings"
            emb_init = f'OpenAIEmbeddings(model="{model_name}", api_key=os.getenv("OPENAI_API_KEY", ""))'
        elif provider == "huggingface":
            imp = "from langchain_huggingface import HuggingFaceEmbeddings"
            emb_init = f'HuggingFaceEmbeddings(model_name="{model_name}")'
        else:
            imp = "from langchain_ollama import OllamaEmbeddings"
            emb_init = f'OllamaEmbeddings(model="{model_name}")'

        return {
            "imports": {imp},
            "code": f"""
{safe_id}_emb = {emb_init}

def {safe_id}(state):
    return {{"data": {{"embeddings": [{safe_id}_emb]}}, "current_output": "Embeddings model ready"}}
""",
            "registration": f'graph.add_node("{node_id}", {safe_id})',
        }
