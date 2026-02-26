from typing import Any


class BaseNode:
    node_type: str = ""
    category: str = ""
    display_name: str = ""
    description: str = ""
    # Simple list of config fields: [{"key": "model", "label": "Model", "type": "select", "options": [...], "default": "..."}]
    fields: list[dict] = []
    input_ports: list[dict] = []
    output_ports: list[dict] = []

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
