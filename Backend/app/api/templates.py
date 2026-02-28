from fastapi import APIRouter, Depends
from app.db.models import User
from app.auth.dependencies import get_current_user

router = APIRouter()

TEMPLATES = {
    "rag": {
        "id": "rag",
        "name": "RAG Pipeline",
        "description": "Complete Retrieval-Augmented Generation pipeline: load documents, split, embed, store, retrieve, and generate answers.",
        "graph_data": {
            "nodes": [
                {
                    "id": "input_1",
                    "type": "inputNode",
                    "position": {"x": 50, "y": 300},
                    "data": {
                        "node_type": "input",
                        "label": "Input",
                        "category": "io",
                        "config": {},
                        "fields": [],
                        "input_ports": [],
                        "output_ports": [{"id": "out", "label": "Output"}],
                        "executionStatus": "idle",
                    },
                },
                {
                    "id": "doc_loader_1",
                    "type": "ragNode",
                    "position": {"x": 250, "y": 100},
                    "data": {
                        "node_type": "doc_loader",
                        "label": "Document Loader",
                        "category": "rag",
                        "config": {"sourceType": "text", "source": ""},
                        "fields": [
                            {"key": "sourceType", "label": "Source Type", "type": "select",
                             "options": ["pdf", "url", "text", "csv"], "default": "text"},
                            {"key": "source", "label": "Source", "type": "textarea", "default": ""},
                            {"key": "file", "label": "Upload File", "type": "file", "accept": ".pdf,.csv,.txt"},
                        ],
                        "input_ports": [{"id": "in", "label": "Input"}],
                        "output_ports": [{"id": "out", "label": "Documents"}],
                        "executionStatus": "idle",
                    },
                },
                {
                    "id": "text_splitter_1",
                    "type": "ragNode",
                    "position": {"x": 500, "y": 100},
                    "data": {
                        "node_type": "text_splitter",
                        "label": "Text Splitter",
                        "category": "rag",
                        "config": {"chunkSize": 1000, "chunkOverlap": 200, "splitterType": "recursive"},
                        "fields": [
                            {"key": "chunkSize", "label": "Chunk Size", "type": "number", "default": 1000},
                            {"key": "chunkOverlap", "label": "Chunk Overlap", "type": "number", "default": 200},
                            {"key": "splitterType", "label": "Splitter Type", "type": "select",
                             "options": ["recursive", "character", "token"], "default": "recursive"},
                        ],
                        "input_ports": [{"id": "in", "label": "Documents"}],
                        "output_ports": [{"id": "out", "label": "Chunks"}],
                        "executionStatus": "idle",
                    },
                },
                {
                    "id": "embeddings_1",
                    "type": "ragNode",
                    "position": {"x": 500, "y": 350},
                    "data": {
                        "node_type": "embeddings",
                        "label": "Embeddings",
                        "category": "rag",
                        "config": {"provider": "openai", "model": "text-embedding-3-small", "apiKey": ""},
                        "fields": [
                            {"key": "provider", "label": "Provider", "type": "select",
                             "options": ["openai", "huggingface", "ollama"], "default": "openai"},
                            {"key": "model", "label": "Model", "type": "text", "default": "text-embedding-3-small"},
                            {"key": "apiKey", "label": "API Key", "type": "text", "default": ""},
                        ],
                        "input_ports": [{"id": "in", "label": "Input"}],
                        "output_ports": [{"id": "out", "label": "Embeddings"}],
                        "executionStatus": "idle",
                    },
                },
                {
                    "id": "vector_store_1",
                    "type": "ragNode",
                    "position": {"x": 750, "y": 200},
                    "data": {
                        "node_type": "vector_store",
                        "label": "Vector Store",
                        "category": "rag",
                        "config": {"provider": "faiss", "collectionName": "default"},
                        "fields": [
                            {"key": "provider", "label": "Provider", "type": "select",
                             "options": ["faiss", "chroma"], "default": "faiss"},
                            {"key": "collectionName", "label": "Collection Name", "type": "text", "default": "default"},
                        ],
                        "input_ports": [{"id": "in", "label": "Chunks"}, {"id": "embeddings", "label": "Embeddings"}],
                        "output_ports": [{"id": "out", "label": "Vector Store"}],
                        "executionStatus": "idle",
                    },
                },
                {
                    "id": "retriever_1",
                    "type": "ragNode",
                    "position": {"x": 1000, "y": 200},
                    "data": {
                        "node_type": "retriever",
                        "label": "Retriever",
                        "category": "rag",
                        "config": {"searchType": "similarity", "topK": 4},
                        "fields": [
                            {"key": "searchType", "label": "Search Type", "type": "select",
                             "options": ["similarity", "mmr"], "default": "similarity"},
                            {"key": "topK", "label": "Top K", "type": "range", "min": 1, "max": 20, "step": 1, "default": 4},
                        ],
                        "input_ports": [{"id": "in", "label": "Query"}],
                        "output_ports": [{"id": "out", "label": "Context"}],
                        "executionStatus": "idle",
                    },
                },
                {
                    "id": "rag_chain_1",
                    "type": "ragNode",
                    "position": {"x": 1250, "y": 300},
                    "data": {
                        "node_type": "rag_chain",
                        "label": "RAG Chain",
                        "category": "rag",
                        "config": {
                            "provider": "groq",
                            "model": "llama-3.3-70b-versatile",
                            "apiKey": "",
                            "promptTemplate": "Use the following context to answer the question.\n\nContext:\n{context}\n\nQuestion:\n{question}\n\nAnswer:",
                            "temperature": 0.3,
                        },
                        "fields": [
                            {"key": "provider", "label": "Provider", "type": "select",
                             "options": ["openai", "groq", "ollama"], "default": "groq"},
                            {"key": "model", "label": "Model", "type": "text", "default": "llama-3.3-70b-versatile"},
                            {"key": "apiKey", "label": "API Key", "type": "text", "default": ""},
                            {"key": "promptTemplate", "label": "Prompt Template", "type": "textarea",
                             "default": "Context:\n{context}\n\nQuestion:\n{question}\n\nAnswer:"},
                            {"key": "temperature", "label": "Temperature", "type": "range",
                             "min": 0, "max": 2, "step": 0.1, "default": 0.3},
                        ],
                        "input_ports": [{"id": "in", "label": "Input"}],
                        "output_ports": [{"id": "out", "label": "Output"}],
                        "executionStatus": "idle",
                    },
                },
                {
                    "id": "output_1",
                    "type": "outputNode",
                    "position": {"x": 1500, "y": 300},
                    "data": {
                        "node_type": "output",
                        "label": "Output",
                        "category": "io",
                        "config": {},
                        "fields": [],
                        "input_ports": [{"id": "in", "label": "Input"}],
                        "output_ports": [],
                        "executionStatus": "idle",
                    },
                },
            ],
            "edges": [
                {"id": "e-input-doc", "source": "input_1", "target": "doc_loader_1", "sourceHandle": "out", "targetHandle": "in"},
                {"id": "e-doc-split", "source": "doc_loader_1", "target": "text_splitter_1", "sourceHandle": "out", "targetHandle": "in"},
                {"id": "e-input-emb", "source": "input_1", "target": "embeddings_1", "sourceHandle": "out", "targetHandle": "in"},
                {"id": "e-split-vs", "source": "text_splitter_1", "target": "vector_store_1", "sourceHandle": "out", "targetHandle": "in"},
                {"id": "e-emb-vs", "source": "embeddings_1", "target": "vector_store_1", "sourceHandle": "out", "targetHandle": "embeddings"},
                {"id": "e-vs-ret", "source": "vector_store_1", "target": "retriever_1", "sourceHandle": "out", "targetHandle": "in"},
                {"id": "e-ret-rag", "source": "retriever_1", "target": "rag_chain_1", "sourceHandle": "out", "targetHandle": "in"},
                {"id": "e-rag-out", "source": "rag_chain_1", "target": "output_1", "sourceHandle": "out", "targetHandle": "in"},
            ],
        },
    },
}


@router.get("/api/templates")
async def list_templates(user: User = Depends(get_current_user)):
    return [{"id": t["id"], "name": t["name"], "description": t["description"]} for t in TEMPLATES.values()]


@router.get("/api/templates/{template_id}")
async def get_template(template_id: str, user: User = Depends(get_current_user)):
    tpl = TEMPLATES.get(template_id)
    if not tpl:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Template not found")
    return tpl
