from typing import Any


class BaseNode:
    node_type: str = ""
    category: str = ""
    display_name: str = ""
    description: str = ""
    fields: list[dict] = []
    input_ports: list[dict] = []
    output_ports: list[dict] = []
    is_conditional: bool = False

    def get_metadata(self) -> dict:
        return {
            "node_type": self.node_type,
            "category": self.category,
            "display_name": self.display_name,
            "description": self.description,
            "fields": self.fields,
            "input_ports": self.input_ports,
            "output_ports": self.output_ports,
        }

    def execute(self, state: dict, config: dict) -> dict:
        """Execute the node logic. Override in subclasses."""
        return state

    def generate_code(self, node_id: str, config: dict) -> dict:
        """Generate export code for this node.

        Returns: {"imports": set[str], "code": str, "registration": str}
        Default: passthrough function.
        """
        safe_id = node_id.replace("-", "_")
        return {
            "imports": set(),
            "code": f"\ndef {safe_id}(state):\n    return state\n",
            "registration": f'graph.add_node("{node_id}", {safe_id})',
        }
