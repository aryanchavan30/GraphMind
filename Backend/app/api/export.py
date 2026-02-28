from fastapi import APIRouter, Depends
from pydantic import BaseModel
from typing import Any
from app.nodes.registry import get_node
from app.db.models import User
from app.auth.dependencies import get_current_user

router = APIRouter()


class ExportRequest(BaseModel):
    graph_data: dict[str, Any]


@router.post("/api/export")
async def export_code(req: ExportRequest, user: User = Depends(get_current_user)):
    """Generate a runnable Python script from the workflow graph."""
    raw_nodes = req.graph_data.get("nodes", [])
    raw_edges = req.graph_data.get("edges", [])

    node_map: dict[str, dict] = {}
    for n in raw_nodes:
        data = n.get("data", {})
        node_map[n["id"]] = {
            "id": n["id"],
            "type": data.get("node_type", "") or n.get("type", ""),
            "config": data.get("config", {}),
        }

    # Collect imports
    imports = set()
    imports.add("import os")
    imports.add("import operator")
    imports.add("import asyncio")
    imports.add("from typing import Annotated, TypedDict")
    imports.add("from langgraph.graph import StateGraph, START, END")
    imports.add("from langchain_core.messages import HumanMessage, AIMessage, SystemMessage, BaseMessage")

    node_funcs = []
    node_registrations = []
    edge_lines = []

    # Identify classifier nodes
    classifier_ids = set()
    for nid, node in node_map.items():
        node_instance = get_node(node["type"])
        if node_instance and node_instance.is_conditional:
            classifier_ids.add(nid)

    # Generate node code via plugin architecture
    for nid, node in node_map.items():
        ntype = node["type"]
        config = node["config"]

        if ntype in ("input", "output"):
            continue

        node_instance = get_node(ntype)
        if node_instance:
            gen = node_instance.generate_code(nid, config)
            imports.update(gen["imports"])
            node_funcs.append(gen["code"])
            node_registrations.append(gen["registration"])
        else:
            safe_id = nid.replace("-", "_")
            node_funcs.append(f"\ndef {safe_id}(state):\n    return state\n")
            node_registrations.append(f'graph.add_node("{nid}", {safe_id})')

    # Build edges
    classifier_edge_map: dict[str, dict[str, str]] = {cid: {} for cid in classifier_ids}

    for e in raw_edges:
        src_id = e.get("source", e.get("sourceId", ""))
        tgt_id = e.get("target", e.get("targetId", ""))
        handle = e.get("targetHandle", "in")
        source_handle = e.get("sourceHandle", "out")

        if handle in ("tools", "model", "memory", "embeddings", "vectorstore", "context"):
            continue

        src_node = node_map.get(src_id)
        tgt_node = node_map.get(tgt_id)
        if not src_node or not tgt_node:
            continue

        if src_id in classifier_ids and source_handle != "out":
            tgt_name = "END" if tgt_node["type"] == "output" else f'"{tgt_id}"'
            classifier_edge_map[src_id][source_handle] = tgt_name
        else:
            src_name = "START" if src_node["type"] == "input" else f'"{src_id}"'
            tgt_name = "END" if tgt_node["type"] == "output" else f'"{tgt_id}"'
            edge_lines.append(f"graph.add_edge({src_name}, {tgt_name})")

    # Generate conditional edge code
    for cid, intent_map in classifier_edge_map.items():
        if not intent_map:
            continue
        safe_cid = cid.replace("-", "_")
        mapping_str = ", ".join(f'"{k}": {v}' for k, v in intent_map.items())
        node_funcs.append(f"""
def {safe_cid}_router(state):
    intent = state.get("data", {{}}).get("intent", "")
    mapping = {{{mapping_str}}}
    if intent in mapping:
        return intent
    return "{next(iter(intent_map))}"
""")
        edge_lines.append(f'graph.add_conditional_edges("{cid}", {safe_cid}_router, {{{mapping_str}}})')

    # Assemble the script
    code = f"""#!/usr/bin/env python3
\"\"\"Auto-generated LangGraph workflow script.\"\"\"

{chr(10).join(sorted(imports))}


# ── Reducers ─────────────────────────────────────────────────────────────
def _replace(_, new):
    return new

def _merge(old, new):
    return {{**(old or {{}}), **new}}


# ── State ─────────────────────────────────────────────────────────────────
class State(TypedDict):
    messages: Annotated[list[BaseMessage], operator.add]
    current_output: Annotated[str, _replace]
    data: Annotated[dict, _merge]


# ── Node functions ────────────────────────────────────────────────────────
{"".join(node_funcs)}

# ── Build graph ───────────────────────────────────────────────────────────
graph = StateGraph(State)

{chr(10).join(node_registrations)}

{chr(10).join(edge_lines)}

compiled = graph.compile()


# ── Run ───────────────────────────────────────────────────────────────────
async def main():
    user_input = input("Enter your message: ")
    initial_state = {{
        "messages": [HumanMessage(content=user_input)],
        "current_output": "",
        "data": {{}},
    }}

    async for event in compiled.astream(initial_state):
        for node_id, output in event.items():
            if isinstance(output, dict) and output.get("current_output"):
                print(f"[{{node_id}}] {{output['current_output']}}")

    print("\\nDone!")

if __name__ == "__main__":
    asyncio.run(main())
"""

    return {"code": code.strip(), "filename": "workflow.py"}
