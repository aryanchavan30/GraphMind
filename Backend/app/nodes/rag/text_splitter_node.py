from app.nodes.base import BaseNode


class TextSplitterNode(BaseNode):
    node_type = "text_splitter"
    category = "rag"
    display_name = "Text Splitter"
    description = "Split documents into chunks for embedding"
    fields = [
        {"key": "chunkSize", "label": "Chunk Size", "type": "number",
         "default": 1000, "min": 100, "max": 10000, "step": 100},
        {"key": "chunkOverlap", "label": "Chunk Overlap", "type": "number",
         "default": 200, "min": 0, "max": 2000, "step": 50},
        {"key": "splitterType", "label": "Splitter Type", "type": "select",
         "options": ["recursive", "character", "token"], "default": "recursive"},
    ]
    input_ports = [{"id": "in", "label": "Documents"}]
    output_ports = [{"id": "out", "label": "Chunks"}]

    def execute(self, state: dict, config: dict) -> dict:
        try:
            from langchain_text_splitters import RecursiveCharacterTextSplitter
        except ImportError:
            return {"data": {"chunks": []}, "current_output": "Error: Missing package. Run: pip install langchain-text-splitters"}
        chunk_size = int(config.get("chunkSize", 1000))
        chunk_overlap = int(config.get("chunkOverlap", 200))
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size, chunk_overlap=chunk_overlap
        )
        docs = state.get("data", {}).get("documents", [])
        chunks = splitter.split_documents(docs) if docs else []
        return {"data": {"chunks": chunks}, "current_output": f"Split into {len(chunks)} chunk(s)"}

    def generate_code(self, node_id: str, config: dict) -> dict:
        safe_id = node_id.replace("-", "_")
        chunk_size = config.get("chunkSize", 1000)
        chunk_overlap = config.get("chunkOverlap", 200)
        return {
            "imports": {"from langchain_text_splitters import RecursiveCharacterTextSplitter"},
            "code": f"""
def {safe_id}(state):
    splitter = RecursiveCharacterTextSplitter(chunk_size={chunk_size}, chunk_overlap={chunk_overlap})
    chunks = splitter.split_documents(state.get("data", {{}}).get("documents", []))
    return {{"data": {{"chunks": chunks}}, "current_output": f"Split into {{len(chunks)}} chunk(s)"}}
""",
            "registration": f'graph.add_node("{node_id}", {safe_id})',
        }
