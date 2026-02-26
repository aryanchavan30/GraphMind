from app.nodes.base import BaseNode


class RetrieverNode(BaseNode):
    node_type = "retriever"
    category = "rag"
    display_name = "Retriever"
    description = "Retrieve relevant documents from vector store"
    fields = [
        {"key": "searchType", "label": "Search Type", "type": "select",
         "options": ["similarity", "mmr"], "default": "similarity"},
        {"key": "topK", "label": "Top K Results", "type": "range",
         "min": 1, "max": 20, "step": 1, "default": 4},
    ]
    input_ports = [{"id": "in", "label": "Query"}]
    output_ports = [{"id": "out", "label": "Context"}]
