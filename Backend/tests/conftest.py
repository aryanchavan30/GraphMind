import os
import pytest
import pytest_asyncio
from unittest.mock import MagicMock
from langchain_core.messages import HumanMessage, AIMessage

# Use SQLite for tests (no Postgres required)
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///./test.db"

from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from app.db.database import Base


@pytest_asyncio.fixture
async def db_session():
    """Create a fresh in-memory SQLite database for each test."""
    engine = create_async_engine("sqlite+aiosqlite://", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with session_factory() as session:
        yield session
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest.fixture
def mock_llm():
    """A mock LangChain LLM that returns a canned response."""
    mock = MagicMock()
    response = AIMessage(content="Mock LLM response")
    mock.invoke.return_value = response
    return mock


@pytest.fixture
def sample_state():
    """A minimal LangGraph state dict."""
    return {
        "messages": [HumanMessage(content="Hello")],
        "current_output": "",
        "data": {},
    }


@pytest.fixture
def simple_graph_data():
    """Input → Model → Output graph."""
    return {
        "nodes": [
            {"id": "n1", "data": {"node_type": "input", "config": {}}},
            {"id": "n2", "data": {"node_type": "chat_openai", "config": {
                "model": "gpt-4o-mini", "systemPrompt": "You are helpful.", "temperature": 0.7
            }}},
            {"id": "n3", "data": {"node_type": "output", "config": {}}},
        ],
        "edges": [
            {"source": "n1", "target": "n2", "sourceHandle": "out", "targetHandle": "in"},
            {"source": "n2", "target": "n3", "sourceHandle": "out", "targetHandle": "in"},
        ],
    }


@pytest.fixture
def rag_graph_data():
    """Full RAG pipeline graph data."""
    return {
        "nodes": [
            {"id": "input1", "data": {"node_type": "input", "config": {}}},
            {"id": "loader1", "data": {"node_type": "doc_loader", "config": {"sourceType": "text", "source": "Test document content."}}},
            {"id": "splitter1", "data": {"node_type": "text_splitter", "config": {"chunkSize": 500, "chunkOverlap": 50}}},
            {"id": "emb1", "data": {"node_type": "embeddings", "config": {"provider": "openai", "model": "text-embedding-3-small"}}},
            {"id": "vs1", "data": {"node_type": "vector_store", "config": {"provider": "faiss"}}},
            {"id": "ret1", "data": {"node_type": "retriever", "config": {"topK": 4}}},
            {"id": "rag1", "data": {"node_type": "rag_chain", "config": {"provider": "groq", "model": "llama-3.3-70b-versatile"}}},
            {"id": "output1", "data": {"node_type": "output", "config": {}}},
        ],
        "edges": [
            {"source": "input1", "target": "loader1", "sourceHandle": "out", "targetHandle": "in"},
            {"source": "loader1", "target": "splitter1", "sourceHandle": "out", "targetHandle": "in"},
            {"source": "splitter1", "target": "vs1", "sourceHandle": "out", "targetHandle": "in"},
            {"source": "emb1", "target": "vs1", "sourceHandle": "out", "targetHandle": "embeddings"},
            {"source": "vs1", "target": "ret1", "sourceHandle": "out", "targetHandle": "in"},
            {"source": "ret1", "target": "rag1", "sourceHandle": "out", "targetHandle": "in"},
            {"source": "rag1", "target": "output1", "sourceHandle": "out", "targetHandle": "in"},
        ],
    }


@pytest.fixture
def classifier_graph_data():
    """Classifier with conditional edges."""
    return {
        "nodes": [
            {"id": "in1", "data": {"node_type": "input", "config": {}}},
            {"id": "cls1", "data": {"node_type": "intent_classifier", "config": {
                "provider": "groq", "model": "llama-3.3-70b-versatile", "intents": ["greeting", "question"],
            }}},
            {"id": "m1", "data": {"node_type": "chat_openai", "config": {"model": "gpt-4o-mini", "systemPrompt": "Greet!", "temperature": 0.7}}},
            {"id": "m2", "data": {"node_type": "chat_groq", "config": {"model": "llama-3.3-70b-versatile", "systemPrompt": "Answer!", "temperature": 0.7}}},
            {"id": "out1", "data": {"node_type": "output", "config": {}}},
        ],
        "edges": [
            {"source": "in1", "target": "cls1", "sourceHandle": "out", "targetHandle": "in"},
            {"source": "cls1", "target": "m1", "sourceHandle": "greeting", "targetHandle": "in"},
            {"source": "cls1", "target": "m2", "sourceHandle": "question", "targetHandle": "in"},
            {"source": "m1", "target": "out1", "sourceHandle": "out", "targetHandle": "in"},
            {"source": "m2", "target": "out1", "sourceHandle": "out", "targetHandle": "in"},
        ],
    }
