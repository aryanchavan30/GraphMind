"""Unit tests for node execute() methods."""

import pytest
from unittest.mock import patch, MagicMock
from langchain_core.messages import HumanMessage, AIMessage
from langchain_core.documents import Document


# ── Model nodes ──────────────────────────────────────────────────────────────

class TestChatOpenAINode:
    def test_execute_returns_messages_and_output(self, sample_state, mock_llm):
        from app.nodes.models.openai_node import ChatOpenAINode
        node = ChatOpenAINode()
        with patch("app.nodes.models.openai_node.build_chat_model", return_value=mock_llm):
            result = node.execute(sample_state, {"model": "gpt-4o-mini", "systemPrompt": "Hi"})
        assert "messages" in result
        assert "current_output" in result
        assert result["current_output"] == "Mock LLM response"
        assert len(result["messages"]) == 1


class TestChatGroqNode:
    def test_execute_returns_messages_and_output(self, sample_state, mock_llm):
        from app.nodes.models.groq_node import ChatGroqNode
        node = ChatGroqNode()
        with patch("app.nodes.models.groq_node.build_chat_model", return_value=mock_llm):
            result = node.execute(sample_state, {"model": "llama-3.3-70b-versatile"})
        assert result["current_output"] == "Mock LLM response"


class TestChatOllamaNode:
    def test_execute_returns_messages_and_output(self, sample_state, mock_llm):
        from app.nodes.models.ollama_node import ChatOllamaNode
        node = ChatOllamaNode()
        with patch("app.nodes.models.ollama_node.build_chat_model", return_value=mock_llm):
            result = node.execute(sample_state, {"model": "llama3.2"})
        assert result["current_output"] == "Mock LLM response"


# ── RAG nodes ────────────────────────────────────────────────────────────────

class TestDocumentLoaderNode:
    def test_text_source_returns_documents(self, sample_state):
        from app.nodes.rag.document_loader_node import DocumentLoaderNode
        node = DocumentLoaderNode()
        config = {"sourceType": "text", "source": "Hello world document"}
        result = node.execute(sample_state, config)
        docs = result["data"]["documents"]
        assert len(docs) == 1
        assert docs[0].page_content == "Hello world document"
        assert "Loaded 1 document(s)" in result["current_output"]

    def test_missing_pdf_returns_error(self, sample_state):
        from app.nodes.rag.document_loader_node import DocumentLoaderNode
        node = DocumentLoaderNode()
        config = {"sourceType": "pdf", "source": "/nonexistent/file.pdf"}
        result = node.execute(sample_state, config)
        assert result["data"]["documents"] == []
        assert "Error" in result["current_output"]


class TestTextSplitterNode:
    def test_splits_documents_into_chunks(self, sample_state):
        from app.nodes.rag.text_splitter_node import TextSplitterNode
        node = TextSplitterNode()
        long_text = "word " * 500
        sample_state["data"]["documents"] = [Document(page_content=long_text)]
        config = {"chunkSize": 200, "chunkOverlap": 50}
        result = node.execute(sample_state, config)
        assert len(result["data"]["chunks"]) > 1
        assert "Split into" in result["current_output"]

    def test_empty_documents_returns_empty_chunks(self, sample_state):
        from app.nodes.rag.text_splitter_node import TextSplitterNode
        node = TextSplitterNode()
        config = {"chunkSize": 1000, "chunkOverlap": 200}
        result = node.execute(sample_state, config)
        assert result["data"]["chunks"] == []


# ── Classifier ───────────────────────────────────────────────────────────────

class TestIntentClassifierNode:
    def test_returns_matched_intent(self, sample_state, mock_llm):
        from app.nodes.classifiers.intent_classifier_node import IntentClassifierNode
        mock_llm.invoke.return_value = AIMessage(content="greeting")
        node = IntentClassifierNode()
        assert node.is_conditional is True
        config = {"provider": "groq", "intents": ["greeting", "question"]}
        with patch("app.nodes.classifiers.intent_classifier_node.build_chat_model", return_value=mock_llm):
            result = node.execute(sample_state, config)
        assert result["data"]["intent"] == "greeting"

    def test_falls_back_to_first_intent(self, sample_state, mock_llm):
        from app.nodes.classifiers.intent_classifier_node import IntentClassifierNode
        mock_llm.invoke.return_value = AIMessage(content="unknown_intent")
        node = IntentClassifierNode()
        config = {"provider": "groq", "intents": ["greeting", "question"]}
        with patch("app.nodes.classifiers.intent_classifier_node.build_chat_model", return_value=mock_llm):
            result = node.execute(sample_state, config)
        assert result["data"]["intent"] == "greeting"


# ── Custom nodes ─────────────────────────────────────────────────────────────

class TestPostgresQueryNode:
    def test_execute_with_mock_connection(self, sample_state):
        from app.nodes.custom.postgres_node import PostgresQueryNode
        node = PostgresQueryNode()
        mock_conn = MagicMock()
        mock_cur = MagicMock()
        mock_cur.description = [("id",), ("name",)]
        mock_cur.fetchall.return_value = [(1, "test")]
        mock_conn.cursor.return_value = mock_cur

        with patch("psycopg2.connect", return_value=mock_conn):
            result = node.execute(sample_state, {"connectionString": "mock://", "query": "SELECT 1"})
        assert "messages" in result
        assert mock_conn.close.called


class TestMySQLQueryNode:
    def test_execute_with_mock_connection(self, sample_state):
        from app.nodes.custom.mysql_node import MySQLQueryNode
        node = MySQLQueryNode()
        mock_conn = MagicMock()
        mock_cur = MagicMock()
        mock_cur.description = [("id",)]
        mock_cur.fetchall.return_value = [{"id": 1}]
        mock_conn.cursor.return_value = mock_cur

        with patch("mysql.connector.connect", return_value=mock_conn):
            result = node.execute(sample_state, {"host": "localhost", "query": "SELECT 1"})
        assert "messages" in result
        assert mock_conn.close.called


class TestCustomRecipeNode:
    def test_execute_with_template(self, sample_state, mock_llm):
        from app.nodes.custom.recipe_node import CustomRecipeNode
        node = CustomRecipeNode()
        config = {"provider": "groq", "promptTemplate": "Summarize: {input}", "variables": "{}"}
        with patch("app.nodes.custom.recipe_node.build_chat_model", return_value=mock_llm):
            result = node.execute(sample_state, config)
        assert result["current_output"] == "Mock LLM response"


# ── Other nodes ──────────────────────────────────────────────────────────────

class TestWebSearchNode:
    def test_returns_placeholder(self, sample_state):
        from app.nodes.tools.web_search_node import WebSearchNode
        node = WebSearchNode()
        result = node.execute(sample_state, {})
        assert "Web search placeholder" in result["current_output"]


class TestShortTermMemoryNode:
    def test_passthrough(self, sample_state):
        from app.nodes.memory.short_term_node import ShortTermMemoryNode
        node = ShortTermMemoryNode()
        result = node.execute(sample_state, {})
        assert result is sample_state


# ── Metadata ─────────────────────────────────────────────────────────────────

class TestNodeMetadata:
    def test_all_nodes_have_metadata(self):
        from app.nodes.registry import get_all_nodes
        nodes = get_all_nodes()
        assert len(nodes) >= 18
        for n in nodes:
            assert "node_type" in n
            assert "category" in n
            assert "display_name" in n

    def test_generate_code_returns_expected_keys(self):
        from app.nodes.models.openai_node import ChatOpenAINode
        node = ChatOpenAINode()
        gen = node.generate_code("test-node-1", {"model": "gpt-4o-mini", "systemPrompt": "Hi"})
        assert "imports" in gen
        assert "code" in gen
        assert "registration" in gen
        assert "test_node_1" in gen["code"]
