from app.nodes.base import BaseNode
from app.nodes.io.input_node import InputNode
from app.nodes.io.output_node import OutputNode
from app.nodes.models.openai_node import ChatOpenAINode
from app.nodes.models.groq_node import ChatGroqNode
from app.nodes.models.ollama_node import ChatOllamaNode
from app.nodes.models.structured_output_node import StructuredOutputNode
from app.nodes.agents.react_agent_node import ReActAgentNode
from app.nodes.agents.router_node import RouterNode
from app.nodes.memory.short_term_node import ShortTermMemoryNode
from app.nodes.memory.long_term_node import LongTermMemoryNode
from app.nodes.tools.web_search_node import WebSearchNode
from app.nodes.tools.custom_tool_node import CustomToolNode
from app.nodes.tools.mcp_tool_node import MCPToolNode
from app.nodes.custom.postgres_node import PostgresQueryNode
from app.nodes.custom.mysql_node import MySQLQueryNode
from app.nodes.custom.guardrails_node import GuardrailsNode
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


# Register all nodes
_register(InputNode)
_register(OutputNode)
_register(ChatOpenAINode)
_register(ChatGroqNode)
_register(ChatOllamaNode)
_register(StructuredOutputNode)
_register(ReActAgentNode)
_register(RouterNode)
_register(ShortTermMemoryNode)
_register(LongTermMemoryNode)
_register(WebSearchNode)
_register(CustomToolNode)
_register(MCPToolNode)
_register(PostgresQueryNode)
_register(MySQLQueryNode)
_register(GuardrailsNode)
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
