from app.nodes.base import BaseNode


class DocumentLoaderNode(BaseNode):
    node_type = "doc_loader"
    category = "rag"
    display_name = "Document Loader"
    description = "Load documents from PDF, URL, CSV, or raw text"
    fields = [
        {"key": "sourceType", "label": "Source Type", "type": "select",
         "options": ["pdf", "url", "text", "csv"], "default": "text"},
        {"key": "source", "label": "Source (URL, text, or file path)", "type": "textarea",
         "default": "", "placeholder": "Enter URL, text content, or file path..."},
        {"key": "file", "label": "Upload File", "type": "file", "accept": ".pdf,.csv,.txt"},
    ]
    input_ports = [{"id": "in", "label": "Input"}]
    output_ports = [{"id": "out", "label": "Documents"}]
