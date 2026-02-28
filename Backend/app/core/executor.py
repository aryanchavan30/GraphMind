"""
Workflow Executor — builds a real LangGraph StateGraph from the visual
node/edge JSON and streams execution via callbacks.
"""

import operator
import os
import uuid
from typing import Any, Annotated, TypedDict, Callable  # Any used in return types
from langgraph.graph import StateGraph, START, END
from langchain_core.messages import HumanMessage, BaseMessage
from app.nodes.registry import get_node


# ── Settings → Node config mapping ───────────────────────────────────────────

def _settings_defaults(node_type: str, settings: dict) -> dict:
    """Map global user settings to node config keys as fallback defaults."""
    defaults = {}
    if node_type in ("chat_openai", "rag_chain", "structured_output"):
        defaults["apiKey"] = settings.get("openai_api_key", "")
    if node_type in ("chat_groq", "guardrails", "intent_classifier", "agent_router"):
        defaults["apiKey"] = settings.get("groq_api_key", "")
    if node_type == "chat_ollama":
        defaults["baseUrl"] = settings.get("ollama_base_url", "http://localhost:11434")
    if node_type == "postgres_query":
        defaults["connectionString"] = settings.get("postgres_connection_string", "")
    if node_type == "mysql_query":
        defaults["host"] = settings.get("mysql_host", "localhost")
        defaults["port"] = settings.get("mysql_port", "3306")
        defaults["user"] = settings.get("mysql_user", "root")
        defaults["password"] = settings.get("mysql_password", "")
        defaults["database"] = settings.get("mysql_database", "")
    if node_type == "tool_web_search":
        defaults["apiKey"] = settings.get("tavily_api_key", "")
    if node_type == "embeddings":
        defaults["apiKey"] = settings.get("openai_api_key", "")
    if node_type == "react_agent":
        defaults["apiKey"] = settings.get("openai_api_key", "")
    # Remove empty string defaults so they don't shadow explicit node config
    return {k: v for k, v in defaults.items() if v}


# ── Reducers ─────────────────────────────────────────────────────────────────

def _replace(_, new):
    """Reducer: last writer wins (for parallel branches)."""
    return new


def _merge(old, new):
    """Reducer: shallow-merge dicts so each node can add keys."""
    return {**(old or {}), **new}


# ── LangGraph State ──────────────────────────────────────────────────────────

class State(TypedDict):
    messages: Annotated[list[BaseMessage], operator.add]
    current_output: Annotated[str, _replace]
    data: Annotated[dict, _merge]


# ── Graph builder ────────────────────────────────────────────────────────────

def build_graph(graph_data: dict, user_settings: dict | None = None, checkpointer: Any = None) -> Any:
    """
    Build a compiled LangGraph StateGraph from the visual node/edge JSON.
    Uses the plugin architecture: each node class defines its own execute().
    """
    raw_nodes = graph_data.get("nodes", [])
    raw_edges = graph_data.get("edges", [])
    settings = user_settings or {}

    # Extract node_type and config from ReactFlow node format
    node_map: dict[str, dict] = {}
    for n in raw_nodes:
        data = n.get("data", {})
        ntype = data.get("node_type", "") or n.get("type", "")
        node_config = data.get("config", {})

        # Merge: user settings as fallback, node config takes priority.
        # Only non-empty node config values override settings defaults,
        # so a node with apiKey="" won't overwrite a saved key.
        if settings:
            defaults = _settings_defaults(ntype, settings)
            node_overrides = {k: v for k, v in node_config.items()
                             if v is not None and v != ""}
            effective_config = {**node_config, **defaults, **node_overrides}
        else:
            effective_config = node_config

        node_map[n["id"]] = {
            "id": n["id"],
            "type": ntype,
            "config": effective_config,
        }

    # Build the StateGraph — delegate execution to node classes
    graph = StateGraph(State)

    classifier_ids = set()

    for nid, node in node_map.items():
        ntype = node["type"]
        config = node["config"]

        if ntype in ("input", "output"):
            continue  # mapped to START/END

        node_instance = get_node(ntype)
        if node_instance is None:
            # Unknown node type → passthrough
            graph.add_node(nid, lambda state: state)
            continue

        if node_instance.is_conditional:
            classifier_ids.add(nid)

        # Create closure to capture node instance + config
        def make_node_fn(inst, cfg):
            def node_fn(state: State) -> dict:
                return inst.execute(state, cfg)
            return node_fn

        graph.add_node(nid, make_node_fn(node_instance, config))

    # ── Collect edges from classifiers grouped by sourceHandle ────────
    classifier_edges: dict[str, dict[str, str]] = {cid: {} for cid in classifier_ids}
    normal_edges = []

    for e in raw_edges:
        src_id = e.get("source", e.get("sourceId", ""))
        tgt_id = e.get("target", e.get("targetId", ""))
        handle = e.get("targetHandle", "in")
        source_handle = e.get("sourceHandle", "out")

        if handle in ("tools", "model", "memory", "embeddings", "vectorstore", "context"):
            continue

        if src_id in classifier_ids and source_handle != "out":
            tgt_node = node_map.get(tgt_id)
            if tgt_node:
                tgt_name = END if tgt_node["type"] == "output" else tgt_id
                classifier_edges[src_id][source_handle] = tgt_name
        else:
            normal_edges.append(e)

    # ── Wire normal edges ─────────────────────────────────────────────
    for e in normal_edges:
        src_id = e.get("source", e.get("sourceId", ""))
        tgt_id = e.get("target", e.get("targetId", ""))

        src_node = node_map.get(src_id)
        tgt_node = node_map.get(tgt_id)
        if not src_node or not tgt_node:
            continue

        src_name = START if src_node["type"] == "input" else src_id
        tgt_name = END if tgt_node["type"] == "output" else tgt_id

        try:
            graph.add_edge(src_name, tgt_name)
        except Exception as ex:
            print(f"[warn] Could not add edge {src_name} → {tgt_name}: {ex}")

    # ── Wire conditional edges for classifiers ────────────────────────
    for cid, intent_map in classifier_edges.items():
        if not intent_map:
            continue

        def make_routing_fn(mapping):
            def routing_fn(state: State) -> str:
                intent = state.get("data", {}).get("intent", "")
                if intent in mapping:
                    return intent
                return next(iter(mapping))
            return routing_fn

        try:
            graph.add_conditional_edges(cid, make_routing_fn(intent_map), intent_map)
        except Exception as ex:
            print(f"[warn] Could not add conditional edges for {cid}: {ex}")

    # Guard: ensure at least one START edge exists
    has_input = any(n["type"] == "input" for n in node_map.values())
    if not has_input:
        raise ValueError(
            "Workflow has no Input node. Add an Input node and connect it to the first step."
        )

    return graph.compile(checkpointer=checkpointer)


# ── Execute ──────────────────────────────────────────────────────────────────

async def _fetch_user_settings(user_id: uuid.UUID) -> dict:
    """Load user settings from the database."""
    from app.db.database import async_session
    from app.db.models import UserSettings
    from sqlalchemy import select

    async with async_session() as session:
        result = await session.execute(
            select(UserSettings).where(UserSettings.user_id == user_id)
        )
        row = result.scalar_one_or_none()
        return row.settings_data if row else {}


async def execute_workflow(
    graph_data: dict,
    user_input: dict[str, Any],
    on_node_start: Callable | None = None,
    on_node_complete: Callable | None = None,
    on_node_error: Callable | None = None,
    on_token: Callable | None = None,
    user_id: uuid.UUID | None = None,
    recursion_limit: int = 25,
    thread_id: str | None = None,
) -> dict[str, Any]:
    """
    Build a LangGraph StateGraph from graph_data, run it with astream(),
    and send per-node callbacks. Supports checkpointing via thread_id.
    """
    user_settings = {}
    if user_id:
        user_settings = await _fetch_user_settings(user_id)

    # ── LangSmith observability ─────────────────────────────────────────
    _langsmith_env_keys = ("LANGCHAIN_TRACING_V2", "LANGCHAIN_API_KEY", "LANGCHAIN_PROJECT")
    _prev_env = {k: os.environ.get(k) for k in _langsmith_env_keys}
    langsmith_key = user_settings.get("langsmith_api_key", "")
    if langsmith_key:
        os.environ["LANGCHAIN_TRACING_V2"] = "true"
        os.environ["LANGCHAIN_API_KEY"] = langsmith_key
        os.environ["LANGCHAIN_PROJECT"] = user_settings.get("langsmith_project", "") or "graphmind"

    # ── Checkpointing ──────────────────────────────────────────────────
    checkpointer = None
    if thread_id:
        try:
            from app.core.checkpointer import get_checkpointer
            checkpointer = await get_checkpointer()
        except Exception:
            pass  # Fall back to no checkpointing if setup fails

    compiled_graph = build_graph(graph_data, user_settings=user_settings, checkpointer=checkpointer)

    initial_state: State = {
        "messages": [HumanMessage(content=user_input.get("text", ""))],
        "current_output": "",
        "data": {},
    }

    final_output = ""

    try:
        run_config = {"recursion_limit": recursion_limit}
        if thread_id:
            run_config["configurable"] = {"thread_id": thread_id}

        async for stream_type, chunk in compiled_graph.astream(
            initial_state,
            stream_mode=["updates", "messages"],
            config=run_config,
        ):
            if stream_type == "messages":
                # Token-level streaming: chunk is (AIMessageChunk, metadata)
                msg_chunk, metadata = chunk
                if hasattr(msg_chunk, "content") and msg_chunk.content:
                    if on_token:
                        await on_token(
                            metadata.get("langgraph_node", ""),
                            msg_chunk.content,
                        )
            elif stream_type == "updates":
                for node_id, node_output in chunk.items():
                    if on_node_start:
                        await on_node_start(node_id)

                    if isinstance(node_output, dict):
                        current = node_output.get("current_output", "")
                        if current:
                            final_output = current

                        if on_node_complete:
                            await on_node_complete(node_id, {"text": current})
    except Exception as e:
        if on_node_error:
            await on_node_error("graph", str(e))
        raise
    finally:
        # Restore previous env state to avoid leaking between users
        for k in _langsmith_env_keys:
            if _prev_env[k] is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = _prev_env[k]

    return {"text": final_output}
