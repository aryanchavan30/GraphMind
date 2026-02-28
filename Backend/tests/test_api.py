"""REST API endpoint tests."""

import pytest
from unittest.mock import patch, AsyncMock
from httpx import AsyncClient, ASGITransport
from app.main import app


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest_asyncio.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


# Need to import pytest_asyncio for the fixture
import pytest_asyncio


class TestNodesEndpoint:
    @pytest.mark.asyncio
    async def test_list_nodes_returns_all(self, client):
        resp = await client.get("/api/nodes")
        assert resp.status_code == 200
        nodes = resp.json()
        assert isinstance(nodes, list)
        assert len(nodes) >= 18
        node_types = {n["node_type"] for n in nodes}
        assert "input" in node_types
        assert "output" in node_types
        assert "chat_openai" in node_types
        assert "intent_classifier" in node_types


class TestValidateEndpoint:
    @pytest.mark.asyncio
    async def test_missing_input_node(self, client):
        resp = await client.post("/api/validate", json={
            "nodes": [{"id": "n1", "data": {"node_type": "output", "config": {}}}],
            "edges": [],
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["valid"] is False
        assert any("Input" in e for e in data["errors"])

    @pytest.mark.asyncio
    async def test_valid_simple_graph(self, client):
        resp = await client.post("/api/validate", json={
            "nodes": [
                {"id": "n1", "data": {"node_type": "input", "config": {}}},
                {"id": "n2", "data": {"node_type": "chat_openai", "config": {}}},
                {"id": "n3", "data": {"node_type": "output", "config": {}}},
            ],
            "edges": [
                {"source": "n1", "target": "n2", "sourceHandle": "out", "targetHandle": "in"},
                {"source": "n2", "target": "n3", "sourceHandle": "out", "targetHandle": "in"},
            ],
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["valid"] is True


class TestExportEndpoint:
    @pytest.mark.asyncio
    async def test_export_generates_code(self, client, simple_graph_data):
        resp = await client.post("/api/export", json={"graph_data": simple_graph_data})
        assert resp.status_code == 200
        data = resp.json()
        assert "code" in data
        assert "filename" in data
        code = data["code"]
        assert "StateGraph" in code
        assert "def " in code
        assert "async def main()" in code
        assert "data: Annotated[dict, _merge]" in code

    @pytest.mark.asyncio
    async def test_export_with_rag_pipeline(self, client, rag_graph_data):
        resp = await client.post("/api/export", json={"graph_data": rag_graph_data})
        assert resp.status_code == 200
        code = resp.json()["code"]
        assert "RecursiveCharacterTextSplitter" in code


class TestExecuteEndpoint:
    @pytest.mark.asyncio
    async def test_execute_returns_404_for_missing_workflow(self, client):
        resp = await client.post(
            "/api/execute/00000000-0000-0000-0000-000000000000",
            json={"input": {"text": "Hi"}},
        )
        assert resp.status_code == 404


class TestHealthEndpoint:
    @pytest.mark.asyncio
    async def test_health(self, client):
        resp = await client.get("/")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"
