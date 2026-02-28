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

    def execute(self, state: dict, config: dict) -> dict:
        provider = config.get("provider", "faiss")
        d = state.get("data", {})
        chunks = d.get("chunks", [])
        emb_list = d.get("embeddings", [])
        emb = emb_list[0] if emb_list else None
        if not emb:
            return {"current_output": "Error: No embeddings model found"}
        if not chunks:
            return {"current_output": "Error: No chunks to index"}
        try:
            if provider == "chroma":
                from langchain_community.vectorstores import Chroma
                collection = config.get("collectionName", "default")
                vs = Chroma.from_documents(chunks, emb, collection_name=collection)
            else:  # faiss
                from langchain_community.vectorstores import FAISS
                vs = FAISS.from_documents(chunks, emb)
        except ImportError as e:
            pkg = str(e).split("'")[-2] if "'" in str(e) else str(e)
            return {"current_output": f"Error: Missing package. Run: pip install {pkg}"}
        retriever = vs.as_retriever()
        return {
            "data": {"retriever": retriever},
            "current_output": f"Indexed {len(chunks)} chunks in {provider}",
        }

    def generate_code(self, node_id: str, config: dict) -> dict:
        safe_id = node_id.replace("-", "_")
        provider = config.get("provider", "faiss")

        if provider == "chroma":
            imp = "from langchain_community.vectorstores import Chroma"
            collection = config.get("collectionName", "default")
            vs_code = f'Chroma.from_documents(state["data"]["chunks"], state["data"]["embeddings"][0], collection_name="{collection}")'
        else:
            imp = "from langchain_community.vectorstores import FAISS"
            vs_code = f'FAISS.from_documents(state["data"]["chunks"], state["data"]["embeddings"][0])'

        return {
            "imports": {imp},
            "code": f"""
def {safe_id}(state):
    vs = {vs_code}
    return {{"data": {{"retriever": vs.as_retriever()}}, "current_output": f"Indexed {{len(state['data']['chunks'])}} chunks"}}
""",
            "registration": f'graph.add_node("{node_id}", {safe_id})',
        }
