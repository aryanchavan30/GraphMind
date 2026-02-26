from app.nodes.base import BaseNode


class VectorStoreNode(BaseNode):
    node_type = "vector_store"
    category = "rag"
    display_name = "Vector Store"
    description = "Store document embeddings in FAISS or Chroma"
    fields = [
        {"key": "provider", "label": "Provider", "type": "select",
         "options": ["faiss", "chroma"], "default": "faiss"},
        {"key": "collectionName", "label": "Collection Name", "type": "text",
         "default": "default"},
    ]
    input_ports = [
        {"id": "in", "label": "Chunks"},
        {"id": "embeddings", "label": "Embeddings"},
    ]
    output_ports = [{"id": "out", "label": "Vector Store"}]
