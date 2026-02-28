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

    def execute(self, state: dict, config: dict) -> dict:
        retriever = state.get("data", {}).get("retriever")
        if not retriever:
            return {"current_output": "Error: No retriever available"}
        top_k = int(config.get("topK", 4))
        search_type = config.get("searchType", "similarity")
        retriever.search_kwargs = {"k": top_k}
        if search_type == "mmr":
            retriever.search_type = "mmr"
        query = ""
        msgs = state.get("messages", [])
        if msgs:
            query = msgs[-1].content if hasattr(msgs[-1], "content") else str(msgs[-1])
        results = retriever.invoke(query)
        context = "\n\n".join(doc.page_content for doc in results)
        return {
            "data": {"retrieved_context": context},
            "current_output": f"Retrieved {len(results)} document(s)",
        }

    def generate_code(self, node_id: str, config: dict) -> dict:
        safe_id = node_id.replace("-", "_")
        top_k = config.get("topK", 4)
        return {
            "imports": set(),
            "code": f"""
def {safe_id}(state):
    retriever = state["data"]["retriever"]
    retriever.search_kwargs = {{"k": {top_k}}}
    query = state["messages"][-1].content if state["messages"] else ""
    results = retriever.invoke(query)
    context = "\\n\\n".join(doc.page_content for doc in results)
    return {{"data": {{"retrieved_context": context}}, "current_output": f"Retrieved {{len(results)}} document(s)"}}
""",
            "registration": f'graph.add_node("{node_id}", {safe_id})',
        }
