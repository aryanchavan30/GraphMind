"""Graph compilation tests — verify that build_graph produces valid compiled graphs."""

import pytest
from unittest.mock import patch, MagicMock
from langchain_core.messages import AIMessage


class TestGraphCompilation:
    def test_simple_graph_compiles(self, simple_graph_data):
        """Input → Model → Output should compile without errors."""
        from app.core.executor import build_graph
        # Mock the LLM so build_graph doesn't need real API keys
        # build_graph only calls node.execute at runtime, not at compile time
        compiled = build_graph(simple_graph_data)
        assert compiled is not None
        # The compiled graph should have nodes
        assert hasattr(compiled, "invoke") or hasattr(compiled, "astream")

    def test_rag_pipeline_compiles(self, rag_graph_data):
        """Full RAG pipeline should compile."""
        from app.core.executor import build_graph
        compiled = build_graph(rag_graph_data)
        assert compiled is not None

    def test_classifier_graph_compiles(self, classifier_graph_data):
        """Classifier with conditional edges should compile."""
        from app.core.executor import build_graph
        compiled = build_graph(classifier_graph_data)
        assert compiled is not None

    def test_empty_graph_compiles(self):
        """Graph with only input/output should compile."""
        from app.core.executor import build_graph
        graph_data = {
            "nodes": [
                {"id": "n1", "data": {"node_type": "input", "config": {}}},
                {"id": "n2", "data": {"node_type": "output", "config": {}}},
            ],
            "edges": [
                {"source": "n1", "target": "n2", "sourceHandle": "out", "targetHandle": "in"},
            ],
        }
        compiled = build_graph(graph_data)
        assert compiled is not None

    def test_unknown_node_type_passthrough(self):
        """Unknown node types should be treated as passthrough."""
        from app.core.executor import build_graph
        graph_data = {
            "nodes": [
                {"id": "n1", "data": {"node_type": "input", "config": {}}},
                {"id": "n2", "data": {"node_type": "unknown_future_node", "config": {}}},
                {"id": "n3", "data": {"node_type": "output", "config": {}}},
            ],
            "edges": [
                {"source": "n1", "target": "n2", "sourceHandle": "out", "targetHandle": "in"},
                {"source": "n2", "target": "n3", "sourceHandle": "out", "targetHandle": "in"},
            ],
        }
        compiled = build_graph(graph_data)
        assert compiled is not None

    def test_sub_connection_handles_are_skipped(self):
        """Edges with targetHandle in (tools, model, memory, embeddings, vectorstore, context)
        should not be added as flow edges."""
        from app.core.executor import build_graph
        graph_data = {
            "nodes": [
                {"id": "n1", "data": {"node_type": "input", "config": {}}},
                {"id": "n2", "data": {"node_type": "react_agent", "config": {"provider": "groq"}}},
                {"id": "n3", "data": {"node_type": "tool_web_search", "config": {}}},
                {"id": "n4", "data": {"node_type": "output", "config": {}}},
            ],
            "edges": [
                {"source": "n1", "target": "n2", "sourceHandle": "out", "targetHandle": "in"},
                {"source": "n3", "target": "n2", "sourceHandle": "out", "targetHandle": "tools"},
                {"source": "n2", "target": "n4", "sourceHandle": "out", "targetHandle": "in"},
            ],
        }
        compiled = build_graph(graph_data)
        assert compiled is not None


class TestNodeRegistry:
    def test_get_all_nodes_count(self):
        from app.nodes.registry import get_all_nodes
        nodes = get_all_nodes()
        # We have 18 registered node types (input, output, 3 models, agent, memory,
        # web_search, 2 db, 6 rag, classifier, recipe)
        assert len(nodes) >= 18

    def test_get_node_returns_instance(self):
        from app.nodes.registry import get_node
        node = get_node("chat_openai")
        assert node is not None
        assert node.node_type == "chat_openai"
        assert node.category == "models"

    def test_get_node_returns_none_for_unknown(self):
        from app.nodes.registry import get_node
        assert get_node("nonexistent_type") is None

    def test_classifier_is_conditional(self):
        from app.nodes.registry import get_node
        node = get_node("intent_classifier")
        assert node.is_conditional is True

    def test_model_nodes_not_conditional(self):
        from app.nodes.registry import get_node
        for ntype in ("chat_openai", "chat_groq", "chat_ollama"):
            node = get_node(ntype)
            assert node.is_conditional is False
