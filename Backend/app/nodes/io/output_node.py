from app.nodes.base import BaseNode


class OutputNode(BaseNode):
    node_type = "output"
    category = "io"
    display_name = "Output"
    description = "Displays the final output of the workflow"
    fields = []
    input_ports = [{"id": "in", "label": "Input"}]
    output_ports = []
