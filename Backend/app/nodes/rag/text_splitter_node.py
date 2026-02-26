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
