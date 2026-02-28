from app.nodes.base import BaseNode


class ShortTermMemoryNode(BaseNode):
    node_type = "memory_short_term"
    category = "memory"
    display_name = "Short-Term Memory"
    description = "In-memory checkpointer for conversation history within a session"
    fields = []
    input_ports = [{"id": "in", "label": "Input"}]
    output_ports = [{"id": "out", "label": "Checkpointer"}]

    def execute(self, state: dict, config: dict) -> dict:
        return state  # passthrough, checkpointer handled at compile time
