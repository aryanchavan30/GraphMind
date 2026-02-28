"""Shared model-building utilities used by multiple node types."""

import os


def provider_from_node_type(node_type: str) -> str:
    """Map a model node_type to a provider string."""
    if "openai" in node_type:
        return "openai"
    elif "groq" in node_type:
        return "groq"
    elif "ollama" in node_type:
        return "ollama"
    return "groq"


def build_chat_model(provider: str, config: dict):
    """Instantiate a LangChain chat model from provider + config."""
    if provider == "openai":
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(
            model=config.get("model", "gpt-4o-mini"),
            temperature=float(config.get("temperature", 0.7)),
            api_key=config.get("apiKey") or os.getenv("OPENAI_API_KEY", ""),
        )
    elif provider == "ollama":
        from langchain_ollama import ChatOllama
        return ChatOllama(
            model=config.get("model", "llama3.2"),
            base_url=config.get("baseUrl", "http://localhost:11434"),
            temperature=float(config.get("temperature", 0.7)),
        )
    else:  # groq (default)
        from langchain_groq import ChatGroq
        return ChatGroq(
            model=config.get("model", "llama-3.3-70b-versatile"),
            temperature=float(config.get("temperature", 0.7)),
            api_key=config.get("apiKey") or os.getenv("GROQ_API_KEY", ""),
        )


def model_import_and_init(provider: str, config: dict) -> tuple[str, str]:
    """Return (import_line, init_expression) for code generation."""
    model_name = config.get("model", "gpt-4o-mini")
    temperature = config.get("temperature", 0.7)

    if provider == "openai":
        api_key_env = "OPENAI_API_KEY"
        return (
            "from langchain_openai import ChatOpenAI",
            f'ChatOpenAI(model="{model_name}", temperature={temperature}, api_key=os.getenv("{api_key_env}", ""))',
        )
    elif provider == "ollama":
        base_url = config.get("baseUrl", "http://localhost:11434")
        return (
            "from langchain_ollama import ChatOllama",
            f'ChatOllama(model="{model_name}", temperature={temperature}, base_url="{base_url}")',
        )
    else:  # groq
        api_key_env = "GROQ_API_KEY"
        return (
            "from langchain_groq import ChatGroq",
            f'ChatGroq(model="{model_name}", temperature={temperature}, api_key=os.getenv("{api_key_env}", ""))',
        )
