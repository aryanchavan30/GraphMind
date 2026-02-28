import os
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

    def execute(self, state: dict, config: dict) -> dict:
        from langchain_core.documents import Document
        source_type = config.get("sourceType", "text")
        source = config.get("source", "")
        docs = []
        try:
            if source_type == "pdf":
                if not source or not os.path.isfile(source):
                    return {"data": {"documents": []}, "current_output": f"Error: PDF file not found at '{source}'."}
                from langchain_community.document_loaders import PDFPlumberLoader
                docs = PDFPlumberLoader(source).load()
            elif source_type == "url":
                if not source or not source.startswith(("http://", "https://")):
                    return {"data": {"documents": []}, "current_output": f"Error: Invalid URL '{source}'."}
                from langchain_community.document_loaders import WebBaseLoader
                docs = WebBaseLoader(source).load()
            elif source_type == "csv":
                if not source or not os.path.isfile(source):
                    return {"data": {"documents": []}, "current_output": f"Error: CSV file not found at '{source}'."}
                from langchain_community.document_loaders import CSVLoader
                docs = CSVLoader(source).load()
            else:  # text
                docs = [Document(page_content=source, metadata={"source": "raw_text"})]
        except ImportError as e:
            pkg = str(e).split("'")[-2] if "'" in str(e) else str(e)
            return {"data": {"documents": []}, "current_output": f"Error: Missing package. Run: pip install {pkg}"}
        return {"data": {"documents": docs}, "current_output": f"Loaded {len(docs)} document(s)"}

    def generate_code(self, node_id: str, config: dict) -> dict:
        safe_id = node_id.replace("-", "_")
        source_type = config.get("sourceType", "text")
        source = config.get("source", "")
        imports = {"from langchain_core.documents import Document"}

        if source_type == "pdf":
            imports.add("from langchain_community.document_loaders import PDFPlumberLoader")
            loader_code = f"PDFPlumberLoader({repr(source)}).load()"
        elif source_type == "url":
            imports.add("from langchain_community.document_loaders import WebBaseLoader")
            loader_code = f"WebBaseLoader({repr(source)}).load()"
        elif source_type == "csv":
            imports.add("from langchain_community.document_loaders import CSVLoader")
            loader_code = f"CSVLoader({repr(source)}).load()"
        else:
            loader_code = f'[Document(page_content={repr(source)}, metadata={{"source": "raw_text"}})]'

        return {
            "imports": imports,
            "code": f"""
def {safe_id}(state):
    docs = {loader_code}
    return {{"data": {{"documents": docs}}, "current_output": f"Loaded {{len(docs)}} document(s)"}}
""",
            "registration": f'graph.add_node("{node_id}", {safe_id})',
        }
