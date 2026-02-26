# Backend Complete Documentation

Full source code walkthrough of every file in the backend with detailed explanations.

---

## Table of Contents

1. [Architecture Overview](#1-architecture-overview)
2. [Entry Point — main.py](#2-entry-point--mainpy)
3. [Database Layer](#3-database-layer)
   - 3.1 [database.py — Connection & Session](#31-databasepy--connection--session)
   - 3.2 [models.py — ORM Models](#32-modelspy--orm-models)
   - 3.3 [init_db.py — Table Creation](#33-init_dbpy--table-creation)
4. [Node System](#4-node-system)
   - 4.1 [base.py — BaseNode Class](#41-basepy--basenode-class)
   - 4.2 [registry.py — Node Registration](#42-registrypy--node-registration)
   - 4.3 [I/O Nodes](#43-io-nodes)
   - 4.4 [Model Nodes](#44-model-nodes)
   - 4.5 [Agent Nodes](#45-agent-nodes)
   - 4.6 [Memory Nodes](#46-memory-nodes)
   - 4.7 [Tool Nodes](#47-tool-nodes)
   - 4.8 [RAG Nodes](#48-rag-nodes)
   - 4.9 [Classifier Nodes](#49-classifier-nodes)
   - 4.10 [Custom Nodes](#410-custom-nodes)
5. [API Layer](#5-api-layer)
   - 5.1 [workflows.py — CRUD](#51-workflowspy--crud)
   - 5.2 [nodes.py — Node Listing & Validation](#52-nodespy--node-listing--validation)
   - 5.3 [execute.py — WebSocket Execution](#53-executepy--websocket-execution)
   - 5.4 [export.py — Code Generation](#54-exportpy--code-generation)
   - 5.5 [templates.py — Pre-built Templates](#55-templatespy--pre-built-templates)
   - 5.6 [upload.py — File Upload](#56-uploadpy--file-upload)
6. [Core Executor](#6-core-executor)
   - 6.1 [State Definition](#61-state-definition)
   - 6.2 [Model Builders](#62-model-builders)
   - 6.3 [Graph Builder — build_graph()](#63-graph-builder--build_graph)
   - 6.4 [Edge Wiring & Conditional Routing](#64-edge-wiring--conditional-routing)
   - 6.5 [Execution — execute_workflow()](#65-execution--execute_workflow)
7. [How to Add a New Node](#7-how-to-add-a-new-node)
8. [Full Request Lifecycle](#8-full-request-lifecycle)
9. [Environment Variables](#9-environment-variables)

---

## 1. Architecture Overview

```
Backend/
├── .env                          # API keys & database URL
├── requirements.txt              # Python dependencies (pinned)
├── uploads/                      # Uploaded PDF/CSV/TXT files
└── app/
    ├── main.py                   # FastAPI app, CORS, routers
    ├── db/
    │   ├── database.py           # SQLAlchemy engine + async session
    │   ├── models.py             # Workflow & WorkflowExecution tables
    │   └── init_db.py            # Auto-creates tables on startup
    ├── api/
    │   ├── workflows.py          # REST: /api/workflows (CRUD)
    │   ├── nodes.py              # REST: /api/nodes + /api/validate
    │   ├── execute.py            # WebSocket: /ws/execute/{id}
    │   ├── export.py             # REST: /api/export (code gen)
    │   ├── templates.py          # REST: /api/templates
    │   └── upload.py             # REST: /api/upload
    ├── core/
    │   └── executor.py           # THE BRAIN — LangGraph compilation & execution
    └── nodes/                    # Node definitions (metadata only)
        ├── base.py               # BaseNode class
        ├── registry.py           # Registration of all 19 nodes
        ├── io/                   # input, output
        ├── models/               # chat_openai, chat_groq, chat_ollama
        ├── agents/               # react_agent
        ├── memory/               # memory_short_term
        ├── tools/                # tool_web_search
        ├── rag/                  # 6 RAG pipeline nodes
        ├── classifiers/          # intent_classifier
        └── custom/               # postgres_query, mysql_query, custom_recipe
```

**How it works at a high level:**

1. Frontend calls `GET /api/nodes` — backend returns metadata for all 19 node types
2. User drags nodes onto canvas, connects edges, configures fields
3. User clicks "Save" — frontend calls `PUT /api/workflows/{id}` with the full `graph_data` JSON (all nodes + edges + positions + configs)
4. User clicks "Run" — frontend opens WebSocket to `/ws/execute/{id}`
5. Backend fetches `graph_data` from DB, passes it to `executor.py`
6. Executor builds a real **LangGraph StateGraph** from the JSON — each node becomes a Python function, each edge becomes a graph edge
7. Executor runs `.astream()` and sends real-time WebSocket callbacks as each node completes
8. Frontend shows green checkmarks and the final output

---

## 2. Entry Point — main.py

```python
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.db.init_db import init_db


def _check_optional_deps():
    """Check optional dependencies at startup and warn about missing ones."""
    optional = {
        "langchain_community": "langchain-community",
        "langchain_huggingface": "langchain-huggingface",
        "langchain_text_splitters": "langchain-text-splitters",
        "faiss": "faiss-cpu",
        "chromadb": "chromadb",
        "pdfplumber": "pdfplumber",
    }
    missing = []
    for module, pip_name in optional.items():
        try:
            __import__(module)
        except ImportError:
            missing.append(pip_name)
    if missing:
        print(f"\n⚠️  Missing optional packages (RAG features will fail at runtime):")
        print(f"   pip install {' '.join(missing)}\n")


@asynccontextmanager
async def lifespan(app: FastAPI):
    _check_optional_deps()
    await init_db()
    yield


app = FastAPI(title="LangGraph Workflow Builder", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def health():
    return {"status": "ok"}


# Router imports
from app.api.workflows import router as workflows_router
from app.api.nodes import router as nodes_router
from app.api.execute import router as execute_router
from app.api.export import router as export_router
from app.api.templates import router as templates_router
from app.api.upload import router as upload_router

app.include_router(workflows_router, prefix="/api")
app.include_router(nodes_router, prefix="/api")
app.include_router(execute_router)
app.include_router(export_router)
app.include_router(templates_router)
app.include_router(upload_router)
```

**What this does:**
- `_check_optional_deps()` runs at startup and prints which RAG-related packages are missing so you see the warning in the terminal immediately (not at runtime when a node fails)
- `lifespan` is FastAPI's startup/shutdown hook — it checks deps then creates database tables
- CORS is wide open (`allow_origins=["*"]`) for local development
- Each API module is a separate `APIRouter` registered with a prefix
- The `/` health endpoint lets you quickly check if the server is running

---

## 3. Database Layer

### 3.1 database.py — Connection & Session

```python
import os
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+asyncpg://postgres:postgres@localhost:5432/workflow_builder"
)

engine = create_async_engine(DATABASE_URL, echo=False)
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


async def get_session() -> AsyncSession:
    async with async_session() as session:
        yield session
```

**Key points:**
- Uses `asyncpg` driver for async PostgreSQL — all database calls are non-blocking
- `get_session()` is a FastAPI dependency — inject it into route handlers with `Depends(get_session)`
- `expire_on_commit=False` means objects remain usable after commit without re-querying
- `Base` is the declarative base that all ORM models inherit from

### 3.2 models.py — ORM Models

```python
import uuid
from datetime import datetime, timezone
from sqlalchemy import String, Text, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.database import Base


class Workflow(Base):
    __tablename__ = "workflows"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    graph_data: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    executions: Mapped[list["WorkflowExecution"]] = relationship(
        back_populates="workflow", cascade="all, delete-orphan"
    )


class WorkflowExecution(Base):
    __tablename__ = "workflow_executions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workflow_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("workflows.id", ondelete="CASCADE")
    )
    status: Mapped[str] = mapped_column(String(50), default="pending")
    input_data: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    output_data: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    workflow: Mapped["Workflow"] = relationship(back_populates="executions")
```

**Key points:**
- `graph_data` is **JSONB** — stores the entire visual canvas (nodes, edges, positions, configs) as a single JSON column
- `WorkflowExecution` tracks every run — input, output, status, timing, errors
- `cascade="all, delete-orphan"` means deleting a workflow also deletes all its execution history
- UUIDs are auto-generated via `default=uuid.uuid4`

### 3.3 init_db.py — Table Creation

```python
from app.db.database import engine, Base
from app.db.models import Workflow, WorkflowExecution  # noqa — ensure models are registered

async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
```

**Key point:** The model imports are critical — without them, SQLAlchemy doesn't know about the tables and `create_all` would create nothing.

---

## 4. Node System

### 4.1 base.py — BaseNode Class

```python
from typing import Any

class BaseNode:
    node_type: str = ""           # Unique ID like "chat_openai", "doc_loader"
    category: str = ""            # Sidebar group: "models", "rag", "classifiers", etc.
    display_name: str = ""        # What user sees: "ChatOpenAI"
    description: str = ""         # Tooltip/help text
    fields: list[dict] = []       # Config UI fields (see field types below)
    input_ports: list[dict] = []  # Left-side connection handles
    output_ports: list[dict] = [] # Right-side connection handles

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
```

**This is the contract.** Every node class only declares metadata. It does NOT contain execution logic. The execution logic lives in `executor.py`.

**Field types:**
| Type | Renders as | Extra properties |
|------|-----------|-----------------|
| `text` | Single-line input | `placeholder` |
| `textarea` | Multi-line input | `placeholder` |
| `select` | Dropdown | `options: ["a","b","c"]` |
| `range` | Slider | `min`, `max`, `step` |
| `number` | Number input | `min`, `max`, `step` |
| `file` | File upload button | `accept: ".pdf,.csv,.txt"` |
| `dynamic_list` | Editable list of strings | `placeholder` |

### 4.2 registry.py — Node Registration

```python
from app.nodes.base import BaseNode
from app.nodes.io.input_node import InputNode
from app.nodes.io.output_node import OutputNode
from app.nodes.models.openai_node import ChatOpenAINode
from app.nodes.models.groq_node import ChatGroqNode
from app.nodes.models.ollama_node import ChatOllamaNode
from app.nodes.agents.react_agent_node import ReActAgentNode
from app.nodes.memory.short_term_node import ShortTermMemoryNode
from app.nodes.tools.web_search_node import WebSearchNode
from app.nodes.custom.postgres_node import PostgresQueryNode
from app.nodes.custom.mysql_node import MySQLQueryNode
from app.nodes.rag.document_loader_node import DocumentLoaderNode
from app.nodes.rag.text_splitter_node import TextSplitterNode
from app.nodes.rag.embeddings_node import EmbeddingsNode
from app.nodes.rag.vector_store_node import VectorStoreNode
from app.nodes.rag.retriever_node import RetrieverNode
from app.nodes.rag.rag_chain_node import RAGChainNode
from app.nodes.classifiers.intent_classifier_node import IntentClassifierNode
from app.nodes.custom.recipe_node import CustomRecipeNode

_REGISTRY: dict[str, BaseNode] = {}

def _register(node_cls: type[BaseNode]):
    instance = node_cls()
    _REGISTRY[instance.node_type] = instance

# Register all 19 nodes
_register(InputNode)
_register(OutputNode)
_register(ChatOpenAINode)
_register(ChatGroqNode)
_register(ChatOllamaNode)
_register(ReActAgentNode)
_register(ShortTermMemoryNode)
_register(WebSearchNode)
_register(PostgresQueryNode)
_register(MySQLQueryNode)
_register(DocumentLoaderNode)
_register(TextSplitterNode)
_register(EmbeddingsNode)
_register(VectorStoreNode)
_register(RetrieverNode)
_register(RAGChainNode)
_register(IntentClassifierNode)
_register(CustomRecipeNode)

def get_all_nodes() -> list[dict]:
    return [node.get_metadata() for node in _REGISTRY.values()]

def get_node(node_type: str) -> BaseNode | None:
    return _REGISTRY.get(node_type)
```

**How it works:** Each node class is instantiated once. `get_all_nodes()` returns all metadata as a list of dicts — this is what `GET /api/nodes` returns to the frontend. The frontend uses this to populate the sidebar.

### 4.3 I/O Nodes

**input_node.py:**
```python
from app.nodes.base import BaseNode

class InputNode(BaseNode):
    node_type = "input"
    category = "io"
    display_name = "Input"
    description = "Takes text input from the user to start the workflow"
    fields = []
    input_ports = []                              # No inputs — this IS the start
    output_ports = [{"id": "out", "label": "Output"}]
```

**output_node.py:**
```python
from app.nodes.base import BaseNode

class OutputNode(BaseNode):
    node_type = "output"
    category = "io"
    display_name = "Output"
    description = "Displays the final output of the workflow"
    fields = []
    input_ports = [{"id": "in", "label": "Input"}]
    output_ports = []                             # No outputs — this IS the end
```

**Special behavior:** In the executor, `input` maps to LangGraph's `START` and `output` maps to `END`. They don't get actual node functions.

### 4.4 Model Nodes

**openai_node.py:**
```python
from app.nodes.base import BaseNode

class ChatOpenAINode(BaseNode):
    node_type = "chat_openai"
    category = "models"
    display_name = "ChatOpenAI"
    description = "OpenAI chat model (GPT-4o, GPT-4, GPT-3.5)"
    fields = [
        {"key": "model", "label": "Model", "type": "select",
         "options": ["gpt-4o", "gpt-4o-mini", "gpt-4-turbo", "gpt-3.5-turbo"], "default": "gpt-4o-mini"},
        {"key": "apiKey", "label": "API Key (leave empty for env)", "type": "text", "default": ""},
        {"key": "systemPrompt", "label": "System Prompt", "type": "textarea",
         "default": "You are a helpful assistant."},
        {"key": "temperature", "label": "Temperature", "type": "range",
         "min": 0, "max": 2, "step": 0.1, "default": 0.7},
    ]
    input_ports = [{"id": "in", "label": "Input"}]
    output_ports = [{"id": "out", "label": "Output"}]
```

**groq_node.py:**
```python
from app.nodes.base import BaseNode

class ChatGroqNode(BaseNode):
    node_type = "chat_groq"
    category = "models"
    display_name = "ChatGroq"
    description = "Groq-hosted models (Llama 3, Mixtral, Gemma)"
    fields = [
        {"key": "model", "label": "Model", "type": "select",
         "options": ["llama-3.3-70b-versatile", "llama-3.1-8b-instant",
                     "mixtral-8x7b-32768", "gemma2-9b-it"],
         "default": "llama-3.3-70b-versatile"},
        {"key": "apiKey", "label": "API Key (leave empty for env)", "type": "text", "default": ""},
        {"key": "systemPrompt", "label": "System Prompt", "type": "textarea",
         "default": "You are a helpful assistant."},
        {"key": "temperature", "label": "Temperature", "type": "range",
         "min": 0, "max": 2, "step": 0.1, "default": 0.7},
    ]
    input_ports = [{"id": "in", "label": "Input"}]
    output_ports = [{"id": "out", "label": "Output"}]
```

**ollama_node.py:**
```python
from app.nodes.base import BaseNode

class ChatOllamaNode(BaseNode):
    node_type = "chat_ollama"
    category = "models"
    display_name = "ChatOllama"
    description = "Ollama local models (Llama, Mistral, Phi, etc.)"
    fields = [
        {"key": "model", "label": "Model", "type": "text", "default": "llama3.2"},
        {"key": "baseUrl", "label": "Ollama Base URL", "type": "text",
         "default": "http://localhost:11434"},
        {"key": "systemPrompt", "label": "System Prompt", "type": "textarea",
         "default": "You are a helpful assistant."},
        {"key": "temperature", "label": "Temperature", "type": "range",
         "min": 0, "max": 2, "step": 0.1, "default": 0.7},
    ]
    input_ports = [{"id": "in", "label": "Input"}]
    output_ports = [{"id": "out", "label": "Output"}]
```

### 4.5 Agent Nodes

```python
from app.nodes.base import BaseNode

class ReActAgentNode(BaseNode):
    node_type = "react_agent"
    category = "agents"
    display_name = "ReAct Agent"
    description = "LangGraph ReAct agent that can use tools and reason step-by-step"
    fields = [
        {"key": "provider", "label": "Model Provider", "type": "select",
         "options": ["groq", "openai", "ollama"], "default": "groq"},
        {"key": "model", "label": "Model Name", "type": "text",
         "default": "llama-3.3-70b-versatile"},
        {"key": "apiKey", "label": "API Key (leave empty for env)", "type": "text", "default": ""},
        {"key": "systemPrompt", "label": "System Prompt", "type": "textarea",
         "default": "You are a helpful AI agent. Use your tools to answer questions."},
        {"key": "temperature", "label": "Temperature", "type": "range",
         "min": 0, "max": 2, "step": 0.1, "default": 0.3},
    ]
    input_ports = [
        {"id": "in", "label": "Input"},
        {"id": "tools", "label": "Tools"},    # Special handle — filtered in executor
    ]
    output_ports = [{"id": "out", "label": "Output"}]
```

**Note:** The `tools` input port has a special handle ID. In the executor, edges targeting `tools` are skipped when building flow edges — they're configuration connections, not data flow.

### 4.6 Memory Nodes

```python
from app.nodes.base import BaseNode

class ShortTermMemoryNode(BaseNode):
    node_type = "memory_short_term"
    category = "memory"
    display_name = "Short-Term Memory"
    description = "In-memory checkpointer for conversation history within a session"
    fields = []
    input_ports = [{"id": "in", "label": "Input"}]
    output_ports = [{"id": "out", "label": "Checkpointer"}]
```

### 4.7 Tool Nodes

```python
from app.nodes.base import BaseNode

class WebSearchNode(BaseNode):
    node_type = "tool_web_search"
    category = "tools"
    display_name = "Web Search"
    description = "Search the web using DuckDuckGo (free) or Tavily (API key required)"
    fields = [
        {"key": "provider", "label": "Search Provider", "type": "select",
         "options": ["duckduckgo", "tavily"], "default": "duckduckgo"},
        {"key": "maxResults", "label": "Max Results", "type": "range",
         "min": 1, "max": 20, "step": 1, "default": 5},
    ]
    input_ports = [{"id": "in", "label": "Query"}]
    output_ports = [{"id": "out", "label": "Tool"}]
```

### 4.8 RAG Nodes

Six nodes forming a complete Retrieval-Augmented Generation pipeline:

**document_loader_node.py:**
```python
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
```

**text_splitter_node.py:**
```python
from app.nodes.base import BaseNode

class TextSplitterNode(BaseNode):
    node_type = "text_splitter"
    category = "rag"
    display_name = "Text Splitter"
    description = "Split documents into chunks for embedding"
    fields = [
        {"key": "chunkSize", "label": "Chunk Size", "type": "number",
         "default": 1000, "min": 100, "max": 10000, "step": 100},
        {"key": "chunkOverlap", "label": "Chunk Overlap", "type": "number",
         "default": 200, "min": 0, "max": 2000, "step": 50},
        {"key": "splitterType", "label": "Splitter Type", "type": "select",
         "options": ["recursive", "character", "token"], "default": "recursive"},
    ]
    input_ports = [{"id": "in", "label": "Documents"}]
    output_ports = [{"id": "out", "label": "Chunks"}]
```

**embeddings_node.py:**
```python
from app.nodes.base import BaseNode

class EmbeddingsNode(BaseNode):
    node_type = "embeddings"
    category = "rag"
    display_name = "Embeddings"
    description = "Create embedding model for vector operations"
    fields = [
        {"key": "provider", "label": "Provider", "type": "select",
         "options": ["openai", "huggingface", "ollama"], "default": "openai"},
        {"key": "model", "label": "Model", "type": "text",
         "default": "text-embedding-3-small"},
        {"key": "apiKey", "label": "API Key (leave empty for env)", "type": "text", "default": ""},
    ]
    input_ports = [{"id": "in", "label": "Input"}]
    output_ports = [{"id": "out", "label": "Embeddings"}]
```

**vector_store_node.py:**
```python
from app.nodes.base import BaseNode

class VectorStoreNode(BaseNode):
    node_type = "vector_store"
    category = "rag"
    display_name = "Vector Store"
    description = "Store document embeddings in FAISS or Chroma"
    fields = [
        {"key": "provider", "label": "Provider", "type": "select",
         "options": ["faiss", "chroma"], "default": "faiss"},
        {"key": "collectionName", "label": "Collection Name", "type": "text",
         "default": "default"},
    ]
    input_ports = [
        {"id": "in", "label": "Chunks"},
        {"id": "embeddings", "label": "Embeddings"},  # Special sub-connection
    ]
    output_ports = [{"id": "out", "label": "Vector Store"}]
```

**Note:** `embeddings` is a special handle — edges targeting it are filtered out of flow edges.

**retriever_node.py:**
```python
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
```

**rag_chain_node.py:**
```python
from app.nodes.base import BaseNode

class RAGChainNode(BaseNode):
    node_type = "rag_chain"
    category = "rag"
    display_name = "RAG Chain"
    description = "Generate answer using retrieved context and LLM"
    fields = [
        {"key": "provider", "label": "LLM Provider", "type": "select",
         "options": ["openai", "groq", "ollama"], "default": "groq"},
        {"key": "model", "label": "Model", "type": "text",
         "default": "llama-3.3-70b-versatile"},
        {"key": "apiKey", "label": "API Key (leave empty for env)", "type": "text", "default": ""},
        {"key": "promptTemplate", "label": "Prompt Template", "type": "textarea",
         "default": "Use the following context to answer the question.\n\n"
                    "Context:\n{context}\n\nQuestion:\n{question}\n\nAnswer:"},
        {"key": "temperature", "label": "Temperature", "type": "range",
         "min": 0, "max": 2, "step": 0.1, "default": 0.3},
    ]
    input_ports = [{"id": "in", "label": "Input"}]
    output_ports = [{"id": "out", "label": "Output"}]
```

### 4.9 Classifier Nodes

```python
from app.nodes.base import BaseNode

class IntentClassifierNode(BaseNode):
    node_type = "intent_classifier"
    category = "classifiers"
    display_name = "Intent Classifier"
    description = "Classify input intent and route to different branches"
    fields = [
        {"key": "provider", "label": "LLM Provider", "type": "select",
         "options": ["openai", "groq", "ollama"], "default": "groq"},
        {"key": "model", "label": "Model", "type": "text",
         "default": "llama-3.3-70b-versatile"},
        {"key": "apiKey", "label": "API Key (leave empty for env)", "type": "text", "default": ""},
        {"key": "intents", "label": "Intent Labels", "type": "dynamic_list",
         "default": ["greeting", "question", "complaint"],
         "placeholder": "Enter intent label..."},
        {"key": "classificationPrompt", "label": "Classification Prompt", "type": "textarea",
         "default": "Classify the following user message into exactly one of these intents: "
                    "{intents}.\n\nMessage: {message}\n\nRespond with ONLY the intent label."},
        {"key": "temperature", "label": "Temperature", "type": "range",
         "min": 0, "max": 2, "step": 0.1, "default": 0},
    ]
    input_ports = [{"id": "in", "label": "Input"}]
    output_ports = [{"id": "out", "label": "Output"}]
```

**Special behavior:** The frontend generates one output handle per intent label. In the executor, these are wired as `add_conditional_edges()` instead of normal `add_edge()`.

### 4.10 Custom Nodes

**postgres_node.py:**
```python
from app.nodes.base import BaseNode

class PostgresQueryNode(BaseNode):
    node_type = "postgres_query"
    category = "custom"
    display_name = "PostgreSQL Query"
    description = "Execute a SQL query against a PostgreSQL database"
    fields = [
        {"key": "connectionString", "label": "Connection String", "type": "text",
         "default": "postgresql://user:pass@localhost:5432/mydb"},
        {"key": "query", "label": "SQL Query", "type": "textarea", "default": "SELECT 1;"},
    ]
    input_ports = [{"id": "in", "label": "Input"}]
    output_ports = [{"id": "out", "label": "Output"}]
```

**mysql_node.py:**
```python
from app.nodes.base import BaseNode

class MySQLQueryNode(BaseNode):
    node_type = "mysql_query"
    category = "custom"
    display_name = "MySQL Query"
    description = "Execute a SQL query against a MySQL database"
    fields = [
        {"key": "host", "label": "Host", "type": "text", "default": "localhost"},
        {"key": "port", "label": "Port", "type": "text", "default": "3306"},
        {"key": "user", "label": "User", "type": "text", "default": "root"},
        {"key": "password", "label": "Password", "type": "text", "default": ""},
        {"key": "database", "label": "Database", "type": "text", "default": ""},
        {"key": "query", "label": "SQL Query", "type": "textarea", "default": "SELECT 1;"},
    ]
    input_ports = [{"id": "in", "label": "Input"}]
    output_ports = [{"id": "out", "label": "Output"}]
```

**recipe_node.py:**
```python
from app.nodes.base import BaseNode

class CustomRecipeNode(BaseNode):
    node_type = "custom_recipe"
    category = "custom"
    display_name = "Custom Recipe"
    description = "Custom LLM recipe with prompt template and variables"
    fields = [
        {"key": "recipeName", "label": "Recipe Name", "type": "text", "default": "My Recipe"},
        {"key": "promptTemplate", "label": "Prompt Template", "type": "textarea",
         "default": "Process the following input:\n\n{input}",
         "placeholder": "Use {input} for user input, and custom {variable} names..."},
        {"key": "variables", "label": "Variables (JSON)", "type": "textarea",
         "default": "{}", "placeholder": '{"key": "value"}'},
        {"key": "provider", "label": "LLM Provider", "type": "select",
         "options": ["openai", "groq", "ollama"], "default": "groq"},
        {"key": "model", "label": "Model", "type": "text",
         "default": "llama-3.3-70b-versatile"},
        {"key": "apiKey", "label": "API Key (leave empty for env)", "type": "text", "default": ""},
        {"key": "temperature", "label": "Temperature", "type": "range",
         "min": 0, "max": 2, "step": 0.1, "default": 0.7},
    ]
    input_ports = [{"id": "in", "label": "Input"}]
    output_ports = [{"id": "out", "label": "Output"}]
```

---

## 5. API Layer

### 5.1 workflows.py — CRUD

**Endpoints:**
| Method | Path | Purpose |
|--------|------|---------|
| GET | `/api/workflows` | List all workflows (newest first) |
| POST | `/api/workflows` | Create a new workflow |
| GET | `/api/workflows/{id}` | Get a single workflow |
| PUT | `/api/workflows/{id}` | Update name, description, or graph_data |
| DELETE | `/api/workflows/{id}` | Delete workflow + all its executions |

The `graph_data` field is the most important — it stores the entire visual canvas as JSON:
```json
{
  "nodes": [
    {
      "id": "chat_openai_1",
      "type": "modelNode",
      "position": {"x": 400, "y": 200},
      "data": {
        "node_type": "chat_openai",
        "label": "ChatOpenAI",
        "category": "models",
        "config": {"model": "gpt-4o-mini", "temperature": 0.7, "systemPrompt": "..."},
        "fields": [...],
        "input_ports": [...],
        "output_ports": [...]
      }
    }
  ],
  "edges": [
    {"id": "e1", "source": "input_1", "target": "chat_openai_1",
     "sourceHandle": "out", "targetHandle": "in"}
  ]
}
```

### 5.2 nodes.py — Node Listing & Validation

**`GET /api/nodes`** — Returns metadata for all 19 registered node types. The frontend calls this once on load to populate the sidebar.

**`POST /api/validate`** — Validates graph structure without executing. Checks:
1. Exactly 1 Input node exists
2. At least 1 Output node exists
3. All edges reference valid node IDs
4. No orphaned/disconnected nodes
5. Intent Classifier: all intent labels have outgoing edges
6. Retriever: has upstream Vector Store connection
7. RAG Chain: has upstream Retriever connection

### 5.3 execute.py — WebSocket Execution

This is the real-time execution endpoint. The flow:

```
Frontend                          Backend
   |                                |
   |── WebSocket connect ──────────>| /ws/execute/{workflow_id}
   |                                | Fetch workflow from DB
   |                                |
   |── {"type":"execute",  ────────>| Create WorkflowExecution record
   |    "input":{"text":"Hi"}}      | Call execute_workflow()
   |                                |
   |<── {"type":"node_start",  ─────| Node begins processing
   |     "node_id":"chat_openai_1"} |
   |                                |
   |<── {"type":"node_complete", ───| Node finished
   |     "node_id":"chat_openai_1", |
   |     "output":{"text":"..."}}   |
   |                                |
   |<── {"type":"execution_complete",| All nodes done
   |     "output":{"text":"..."}}   | Update DB record → "success"
   |                                |
   |── close ──────────────────────>|
```

### 5.4 export.py — Code Generation

**`POST /api/export`** — Takes `graph_data` and generates a standalone Python script. The script includes:
- All necessary imports
- State TypedDict definition
- Node functions for each node in the graph
- Graph construction with `add_node()` and `add_edge()`
- Conditional edges for classifiers
- An `async def main()` that accepts user input and runs the graph

### 5.5 templates.py — Pre-built Templates

**`GET /api/templates`** — Returns list of available templates (currently: RAG Pipeline)
**`GET /api/templates/{id}`** — Returns full `graph_data` for a template

The RAG template includes 8 pre-positioned nodes: Input → DocLoader → TextSplitter → Embeddings → VectorStore → Retriever → RAGChain → Output, with all edges pre-wired.

### 5.6 upload.py — File Upload

**`POST /api/upload`** — Accepts multipart file upload (PDF, CSV, TXT). Saves to `Backend/uploads/` with a UUID filename. Returns `{file_id, filename, path}` — the `path` is then stored in the Document Loader node's `source` config field.

---

## 6. Core Executor

This is the most important file in the entire backend. It converts visual JSON into a running LangGraph.

### 6.1 State Definition

```python
def _replace(_, new):
    """Reducer: last writer wins (for parallel branches)."""
    return new

class State(TypedDict):
    messages: Annotated[list[BaseMessage], operator.add]  # Accumulates all messages
    current_output: Annotated[str, _replace]              # Last node's output text
    documents: Annotated[list, _replace]                  # Loaded Document objects
    chunks: Annotated[list, _replace]                     # Split text chunks
    embeddings: Annotated[list, _replace]                 # Embedding model (in a list)
    retriever: Annotated[Any, _replace]                   # Retriever instance
    retrieved_context: Annotated[str, _replace]           # Retrieved text for RAG
    intent: Annotated[str, _replace]                      # Classified intent label
    metadata: Annotated[dict, _replace]                   # General-purpose metadata
```

**Why `_replace`?** When the graph has parallel branches (like Input fanning out to both DocLoader and Embeddings), both nodes run in the same LangGraph step and both try to write `current_output`. Without a reducer, LangGraph throws `INVALID_CONCURRENT_GRAPH_UPDATE`. The `_replace` reducer says "last writer wins."

**Why `operator.add` for messages?** Messages should accumulate — each model response gets appended to the conversation history.

### 6.2 Model Builders

Two helper functions create LangChain model instances:

- `build_model(node_type, config)` — For model nodes (chat_openai, chat_groq, chat_ollama). Reads model name, temperature, API key from the config dict.
- `build_agent_model(config)` — For agent nodes. Reads provider from config to determine which model class to use.

Both use **lazy imports** — `from langchain_openai import ChatOpenAI` is inside the function, not at the top of the file. This means the backend starts even if langchain-openai isn't installed.

### 6.3 Graph Builder — build_graph()

This is the core function. It takes `graph_data` (the JSON from the database) and returns a compiled LangGraph.

**Step 1: Parse nodes**
```python
node_map = {}
for n in raw_nodes:
    data = n.get("data", {})
    node_map[n["id"]] = {
        "id": n["id"],
        "type": data.get("node_type", ""),
        "config": data.get("config", {}),
    }
```

**Step 2: Build adjacency, skip special handles**
```python
for e in raw_edges:
    handle = e.get("targetHandle", "in")
    if handle in ("tools", "model", "memory", "embeddings", "vectorstore", "context"):
        continue  # Not flow edges — configuration connections
    adjacency[src].append(tgt)
```

**Step 3: Create node functions**

For each node, an `elif` chain checks the `node_type` and creates a function:

```python
if ntype in ("chat_openai", "chat_groq", "chat_ollama"):
    model = build_model(ntype, config)
    def make_model_node(m, sp):
        def model_node(state: State) -> dict:
            msgs = [SystemMessage(content=sp)] + state["messages"]
            response = m.invoke(msgs)
            return {"messages": [response], "current_output": response.content}
        return model_node
    graph.add_node(nid, make_model_node(model, system_prompt))
```

**The closure pattern** (`make_model_node`) is critical. Without it, all nodes would share the same `model` and `system_prompt` variable (Python's late binding closure). The `make_` function captures the current values.

Each node function:
1. Reads what it needs from `state` (messages, documents, etc.)
2. Does its work (calls LLM, splits text, retrieves docs, etc.)
3. Returns a dict with **only the keys it wants to update**

### 6.4 Edge Wiring & Conditional Routing

**Normal edges:**
```python
src_name = START if src_node["type"] == "input" else src_id
tgt_name = END if tgt_node["type"] == "output" else tgt_id
graph.add_edge(src_name, tgt_name)
```

**Classifier conditional edges:**
```python
# Edges from classifier where sourceHandle is an intent label (not "out")
classifier_edges[src_id][source_handle] = tgt_name

# Later:
def make_routing_fn(mapping):
    def routing_fn(state: State) -> str:
        intent = state.get("intent", "")
        if intent in mapping:
            return intent
        return next(iter(mapping))  # Fallback to first intent
    return routing_fn

graph.add_conditional_edges(cid, make_routing_fn(intent_map), intent_map)
```

This is how the Intent Classifier routes to different branches based on the classified intent.

### 6.5 Execution — execute_workflow()

```python
async def execute_workflow(graph_data, user_input, on_node_start, on_node_complete, on_node_error):
    compiled_graph = build_graph(graph_data)

    initial_state = {
        "messages": [HumanMessage(content=user_input.get("text", ""))],
        "current_output": "",
        "documents": [], "chunks": [], "embeddings": [],
        "retriever": None, "retrieved_context": "", "intent": "", "metadata": {},
    }

    async for event in compiled_graph.astream(initial_state):
        for node_id, node_output in event.items():
            await on_node_start(node_id)
            current = node_output.get("current_output", "")
            await on_node_complete(node_id, {"text": current})

    return {"text": final_output}
```

`astream()` yields events as each node completes. The callbacks send WebSocket messages to the frontend in real-time.

---

## 7. How to Add a New Node

### Step 1: Create the node definition file

Create `Backend/app/nodes/<category>/my_node.py`:

```python
from app.nodes.base import BaseNode

class MyNode(BaseNode):
    node_type = "my_node"         # Must be unique across all nodes
    category = "custom"            # Sidebar group
    display_name = "My Node"       # What user sees
    description = "Does something"
    fields = [
        # Add configuration fields here
    ]
    input_ports = [{"id": "in", "label": "Input"}]
    output_ports = [{"id": "out", "label": "Output"}]
```

### Step 2: Register it

In `Backend/app/nodes/registry.py`:
```python
from app.nodes.custom.my_node import MyNode
_register(MyNode)
```

Now `GET /api/nodes` returns it and the frontend sidebar shows it.

### Step 3: Add execution logic

In `Backend/app/core/executor.py`, add before the `else: passthrough` block:

```python
elif ntype == "my_node":
    def make_my_node(cfg):
        def my_node_fn(state: State) -> dict:
            # Read input from state
            msgs = state.get("messages", [])
            user_text = msgs[-1].content if msgs else ""

            # Your logic here
            result = f"Processed: {user_text}"

            return {
                "messages": [AIMessage(content=result)],
                "current_output": result,
            }
        return my_node_fn
    graph.add_node(nid, make_my_node(config))
```

### Step 4: Map to frontend component

In `Frontend/src/components/Canvas/WorkflowCanvas.tsx`:
```typescript
const NODE_TYPE_TO_COMPONENT = {
    // ...
    my_node: 'customNode',  // Reuse existing, or create a new component
};
```

That's it — **4 changes** and your node works end-to-end.

---

## 8. Full Request Lifecycle

```
1. Browser loads → GET /api/nodes → 19 node type definitions
2. User drags "ChatGroq" to canvas → creates ReactFlow node with config defaults
3. User connects Input → ChatGroq → Output → creates edges
4. User configures system prompt, temperature in side panel
5. User clicks "Save" → PUT /api/workflows/{id} → stores graph_data in PostgreSQL
6. User types "Hello" and clicks "Run":
   a. Frontend saves again (PUT)
   b. Frontend opens WebSocket to /ws/execute/{id}
   c. Frontend sends {"type":"execute","input":{"text":"Hello"}}
   d. Backend loads graph_data from DB
   e. executor.py: build_graph() parses JSON → creates StateGraph
      - Input node → START
      - ChatGroq node → LangGraph node function (calls Groq API)
      - Output node → END
      - Edges: START → chat_groq_1, chat_groq_1 → END
   f. executor.py: execute_workflow() runs astream()
      - Initial state: messages=[HumanMessage("Hello")]
      - chat_groq_1 runs: SystemMessage + messages → Groq → AIMessage
      - State updated: messages=[Human,AI], current_output="Hi there!"
   g. WebSocket sends: node_start → node_complete → execution_complete
   h. Frontend shows green checkmarks + "Hi there!" in the execution panel
   i. Panel auto-dismisses after 5 seconds
7. User clicks "Export" → POST /api/export → downloads workflow.py
```

---

## 9. Environment Variables

Set these in `Backend/.env`:

```bash
# Database (required)
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/workflow_builder

# LLM API keys (at least one required for model nodes)
OPENAI_API_KEY=sk-...
GROQ_API_KEY=gsk_...

# Optional — Ollama runs locally, no key needed
# Just have Ollama running at http://localhost:11434
```

Run the backend:
```bash
cd Backend
pip install -r requirements.txt
uvicorn app.main:app --reload
```
