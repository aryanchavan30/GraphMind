from app.nodes.base import BaseNode


class InputNode(BaseNode):
    node_type = "input"
    category = "io"
    display_name = "Input"
    description = "Takes text input from the user to start the workflow"
    fields = []
    input_ports = []
    output_ports = [{"id": "out", "label": "Output"}]
