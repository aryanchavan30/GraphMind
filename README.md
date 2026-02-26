# LangGraph Workflow Builder

A visual, low-code/no-code platform for building AI workflows powered by [LangGraph](https://langchain-ai.github.io/langgraph/) and [LangChain](https://www.langchain.com/). Drag, drop, and connect nodes on a canvas to create complex AI pipelines — from simple chatbots to full RAG systems and intent-based routing — then execute them in real time or export as standalone Python scripts.

---

## Features

- **Visual Workflow Builder** — Drag-and-drop canvas powered by React Flow with 19 configurable node types
- **Real-Time Execution** — Run workflows via WebSocket with live node-by-node status updates
- **RAG Pipeline** — Built-in nodes for document loading, text splitting, embeddings, vector storage, and retrieval
- **Intent Classification** — Conditional routing based on LLM-powered intent classification
- **Multiple LLM Providers** — OpenAI, Groq, and Ollama support out of the box
- **Code Export** — Generate standalone Python scripts from any workflow
- **Templates** — One-click RAG pipeline template to get started quickly
- **Workflow Persistence** — Save, load, and manage workflows in PostgreSQL
- **Validation** — Pre-run checks for missing connections, configuration errors, and RAG ordering

---

## Architecture

```
┌──────────────────────────────────────────────────────────┐
│                     Frontend (React)                     │
│  React Flow Canvas  │  Zustand Store  │  Tailwind CSS    │
│  Port 5173 (Vite dev server)                             │
└────────────┬──────────────────────┬──────────────────────┘
             │ REST (/api/*)        │ WebSocket (/ws/*)
             ▼                      ▼
┌──────────────────────────────────────────────────────────┐
│                   Backend (FastAPI)                       │
│  REST APIs  │  WebSocket  │  LangGraph Executor          │
│  Port 8000 (Uvicorn)                                     │
└────────────┬─────────────────────────────────────────────┘
             │
             ▼
┌──────────────────────┐    ┌──────────────────────────────┐
│   PostgreSQL 5432    │    │  LLM Providers               │
│   workflow_builder   │    │  OpenAI / Groq / Ollama      │
└──────────────────────┘    └──────────────────────────────┘
```

---

## Node Types (19)

| Category | Nodes | Description |
|----------|-------|-------------|
| **I/O** | `input`, `output` | Workflow entry/exit points |
| **Models** | `chat_openai`, `chat_groq`, `chat_ollama` | LLM chat nodes |
| **Agents** | `react_agent` | ReAct agent with tool binding |
| **Memory** | `memory_short_term` | Conversation memory |
| **Tools** | `tool_web_search` | Tavily web search |
| **RAG** | `doc_loader`, `text_splitter`, `embeddings`, `vector_store`, `retriever`, `rag_chain` | Full RAG pipeline |
| **Classifiers** | `intent_classifier` | Intent-based conditional routing |
| **Custom** | `postgres_query`, `mysql_query`, `custom_recipe` | Database queries & custom templates |

---

## Prerequisites

- **Python 3.11+**
- **Node.js 18+** and **npm**
- **PostgreSQL 14+** (running locally or remotely)
- **Git**

Optional (depending on which nodes you use):
- **OpenAI API key** — for OpenAI model nodes
- **Groq API key** — for Groq model nodes
- **Ollama** — running locally for Ollama model nodes
- **Tavily API key** — for web search nodes

---

## Setup Guide

### 1. Clone the Repository

```bash
git clone <your-repo-url> LanggraphLowCodeNoCode
cd LanggraphLowCodeNoCode
```

### 2. Set Up PostgreSQL

Create the database. Using `psql`:

```sql
CREATE DATABASE workflow_builder;
```

Or via command line:

```bash
createdb workflow_builder
```

> The app auto-creates all tables on first startup — no manual migrations needed.

### 3. Backend Setup

```bash
cd Backend
```

**Create and activate a virtual environment:**

```bash
# Windows
python -m venv .venv
.venv\Scripts\activate

# macOS / Linux
python3 -m venv .venv
source .venv/bin/activate
```

**Install dependencies:**

```bash
pip install -r requirements.txt
```

**Configure environment variables:**

Create a `.env` file in the `Backend/` directory:

```env
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/workflow_builder
DATABASE_URL_SYNC=postgresql://postgres:postgres@localhost:5432/workflow_builder

# Add the API keys for the providers you plan to use
OPENAI_API_KEY=your-openai-api-key
GROQ_API_KEY=your-groq-api-key
TAVILY_API_KEY=your-tavily-api-key
```

> Replace `postgres:postgres` with your actual PostgreSQL username and password.

**Start the backend server:**

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

You should see:

```
INFO:     Uvicorn running on http://0.0.0.0:8000
INFO:     Application startup complete.
```

If any optional RAG packages are missing, you'll see warnings (not errors) — the core app still runs.

### 4. Frontend Setup

Open a **new terminal** and navigate to the frontend:

```bash
cd Frontend
```

**Install dependencies:**

```bash
npm install
```

**Start the development server:**

```bash
npm run dev
```

The frontend starts at **http://localhost:5173**. The Vite dev server automatically proxies `/api/*` and `/ws/*` requests to the backend at `localhost:8000`.

### 5. Open the App

Navigate to **http://localhost:5173** in your browser. You should see the workflow builder canvas.

---

## Quick Start

1. **Create a workflow** — Click "New Workflow" in the left sidebar
2. **Add nodes** — Drag nodes from the node palette onto the canvas
3. **Connect nodes** — Drag from an output port (right side) to an input port (left side)
4. **Configure nodes** — Click a node to open the config panel on the right
5. **Run** — Click the "Run" button in the top bar
6. **Export** — Click "Export" to download the workflow as a standalone Python script

### Example: Simple Chatbot

1. Drag **Input** node onto canvas
2. Drag **Chat OpenAI** (or Chat Groq) node
3. Drag **Output** node
4. Connect: Input → Chat OpenAI → Output
5. Click Chat OpenAI, set your model and system prompt
6. Click **Run**, type a message in the prompt

### Example: RAG Pipeline (One-Click)

1. Open the **Templates** tab in the sidebar
2. Click **RAG Pipeline**
3. A pre-built 8-node pipeline loads on the canvas
4. Configure the Document Loader with your source (PDF, URL, or text)
5. Set your embedding and LLM provider API keys
6. Click **Run**

---

## Project Structure

```
LanggraphLowCodeNoCode/
├── Backend/
│   ├── app/
│   │   ├── main.py                  # FastAPI entry point
│   │   ├── api/
│   │   │   ├── workflows.py         # CRUD: /api/workflows
│   │   │   ├── nodes.py             # GET /api/nodes + POST /api/validate
│   │   │   ├── execute.py           # WebSocket: /ws/execute/{id}
│   │   │   ├── export.py            # POST /api/export
│   │   │   ├── templates.py         # GET /api/templates
│   │   │   └── upload.py            # POST /api/upload
│   │   ├── core/
│   │   │   └── executor.py          # LangGraph compiler & runner
│   │   ├── db/
│   │   │   ├── database.py          # SQLAlchemy async engine
│   │   │   ├── models.py            # Workflow & Execution ORM models
│   │   │   └── init_db.py           # Auto-create tables
│   │   └── nodes/                   # Node type definitions
│   │       ├── base.py              # BaseNode abstract class
│   │       ├── registry.py          # Node registry (19 types)
│   │       ├── io/                  # Input & Output nodes
│   │       ├── models/              # OpenAI, Groq, Ollama
│   │       ├── agents/              # ReAct agent
│   │       ├── memory/              # Short-term memory
│   │       ├── tools/               # Web search
│   │       ├── rag/                 # 6 RAG pipeline nodes
│   │       ├── classifiers/         # Intent classifier
│   │       └── custom/              # DB queries, recipe
│   ├── uploads/                     # Uploaded files (PDF, CSV, TXT)
│   ├── requirements.txt
│   ├── .env                         # Environment variables
│   └── BACKEND_DOCUMENTATION.md     # Detailed backend docs
│
├── Frontend/
│   ├── src/
│   │   ├── App.tsx                  # Main React component
│   │   ├── main.tsx                 # ReactDOM entry
│   │   ├── api/
│   │   │   └── workflowApi.ts       # API client (Axios)
│   │   ├── components/
│   │   │   ├── Canvas/
│   │   │   │   ├── WorkflowCanvas.tsx   # React Flow canvas
│   │   │   │   └── ContextMenu.tsx      # Right-click menu
│   │   │   ├── Nodes/               # Visual node components
│   │   │   │   ├── InputNode.tsx
│   │   │   │   ├── OutputNode.tsx
│   │   │   │   ├── ModelNode.tsx
│   │   │   │   ├── AgentNode.tsx
│   │   │   │   ├── MemoryNode.tsx
│   │   │   │   ├── ToolNode.tsx
│   │   │   │   ├── RAGNode.tsx
│   │   │   │   ├── ClassifierNode.tsx
│   │   │   │   └── CustomNode.tsx
│   │   │   ├── Panels/
│   │   │   │   ├── NodeConfigPanel.tsx  # Node config form
│   │   │   │   └── ExecutionPanel.tsx   # Execution results
│   │   │   ├── Sidebar/
│   │   │   │   ├── Sidebar.tsx          # Workflow list + templates
│   │   │   │   └── NodePanel.tsx        # Node palette
│   │   │   └── TopBar/
│   │   │       └── TopBar.tsx           # Action buttons
│   │   ├── hooks/
│   │   │   ├── useWorkflow.ts       # Zustand state store
│   │   │   └── useWebSocket.ts      # WebSocket hook
│   │   └── types/
│   │       ├── workflow.ts          # Workflow interfaces
│   │       └── nodes.ts             # Node type definitions
│   ├── package.json
│   ├── vite.config.ts               # Vite + proxy config
│   └── index.html
│
├── .gitignore
└── README.md                        # This file
```

---

## API Reference

### REST Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/` | Health check |
| `GET` | `/api/nodes` | List all available node types |
| `POST` | `/api/validate` | Validate workflow graph |
| `GET` | `/api/workflows` | List all saved workflows |
| `POST` | `/api/workflows` | Create a new workflow |
| `GET` | `/api/workflows/{id}` | Get workflow by ID |
| `PUT` | `/api/workflows/{id}` | Update workflow |
| `DELETE` | `/api/workflows/{id}` | Delete workflow |
| `POST` | `/api/export` | Export workflow as Python code |
| `GET` | `/api/templates` | List available templates |
| `GET` | `/api/templates/{id}` | Load a template |
| `POST` | `/api/upload` | Upload a file (PDF, CSV, TXT) |

### WebSocket

| Endpoint | Description |
|----------|-------------|
| `ws://localhost:8000/ws/execute/{workflow_id}` | Execute workflow with real-time streaming |

**WebSocket message flow:**

```
Client → { "input": "user message here" }
Server → { "type": "node_start", "node_id": "...", "node_name": "..." }
Server → { "type": "node_end", "node_id": "...", "output": {...} }
Server → { "type": "result", "output": {...} }
Server → { "type": "error", "message": "..." }  (on failure)
```

---

## Adding a New Node Type

1. **Create the node definition** in `Backend/app/nodes/<category>/your_node.py`:

```python
from app.nodes.base import BaseNode

class YourNode(BaseNode):
    node_type = "your_node"
    label = "Your Node"
    category = "custom"          # io, models, agents, memory, tools, rag, classifiers, custom
    icon = "Sparkles"            # Any lucide-react icon name
    description = "What this node does"
    input_ports = [{"id": "in", "label": "In"}]
    output_ports = [{"id": "out", "label": "Out"}]
    fields = [
        {"key": "myParam", "label": "My Parameter", "type": "text", "default": "hello"},
        {"key": "count", "label": "Count", "type": "number", "default": 5},
        {"key": "mode", "label": "Mode", "type": "select", "options": ["fast", "slow"]},
    ]
```

2. **Register it** in `Backend/app/nodes/registry.py`:

```python
from app.nodes.custom.your_node import YourNode
_register(YourNode)
```

3. **Add the executor handler** in `Backend/app/core/executor.py` inside `build_graph()`:

```python
elif ntype == "your_node":
    my_param = config.get("myParam", "hello")
    def make_your_node(param):
        def _node(state):
            # Your logic here
            return {"current_output": f"Processed with {param}"}
        return _node
    graph.add_node(nid, make_your_node(my_param))
```

4. **Map it to a frontend component** in `Frontend/src/components/Canvas/WorkflowCanvas.tsx`:

```typescript
// In NODE_TYPE_TO_COMPONENT
'your_node': 'customNode',   // reuse existing, or create a new component
```

5. Restart the backend — the new node appears automatically in the sidebar.

> For detailed examples of every existing node, see `Backend/BACKEND_DOCUMENTATION.md`.

---

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `DATABASE_URL` | Yes | PostgreSQL async connection string |
| `DATABASE_URL_SYNC` | Yes | PostgreSQL sync connection string (used by Alembic) |
| `OPENAI_API_KEY` | If using OpenAI nodes | OpenAI API key |
| `GROQ_API_KEY` | If using Groq nodes | Groq API key |
| `TAVILY_API_KEY` | If using web search | Tavily search API key |

---

## Tech Stack

### Backend
- **[FastAPI](https://fastapi.tiangolo.com/)** — Async Python web framework
- **[LangGraph](https://langchain-ai.github.io/langgraph/)** — Stateful graph execution engine
- **[LangChain](https://www.langchain.com/)** — LLM framework (models, tools, document loaders)
- **[SQLAlchemy 2.0](https://www.sqlalchemy.org/)** — Async ORM with PostgreSQL
- **[Uvicorn](https://www.uvicorn.org/)** — ASGI server

### Frontend
- **[React 19](https://react.dev/)** + **TypeScript**
- **[React Flow](https://reactflow.dev/)** (`@xyflow/react`) — Node-based graph UI
- **[Zustand](https://zustand.docs.pmnd.rs/)** — Lightweight state management
- **[Tailwind CSS 4](https://tailwindcss.com/)** — Utility-first CSS
- **[Vite](https://vite.dev/)** — Build tool & dev server
- **[Axios](https://axios-http.com/)** — HTTP client
- **[Lucide React](https://lucide.dev/)** — Icon library

---

## Troubleshooting

### Backend won't start

- **PostgreSQL not running** — Make sure PostgreSQL is running and the `workflow_builder` database exists
- **Wrong credentials** — Check `DATABASE_URL` in `.env` matches your PostgreSQL username/password
- **Missing dependencies** — Run `pip install -r requirements.txt` again

### Frontend can't reach backend

- Make sure the backend is running on port **8000**
- The Vite proxy in `vite.config.ts` forwards `/api/*` and `/ws/*` to `localhost:8000`
- If you changed the backend port, update `vite.config.ts` accordingly

### RAG nodes fail at runtime

- RAG packages are optional. Install them with:
  ```bash
  pip install langchain-community langchain-huggingface langchain-text-splitters faiss-cpu chromadb pdfplumber
  ```
- Check the backend terminal for specific `ImportError` messages

### "Can receive only one value per step" error

- This is resolved — all State fields use `Annotated` reducers for parallel branch support
- If you add custom State fields, wrap them with `Annotated[type, _replace]`

### Execution panel doesn't disappear

- The panel auto-dismisses after 5 seconds
- You can also click the X button to close it manually

---

## License

This project is for educational and personal use.
