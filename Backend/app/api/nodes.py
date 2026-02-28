from fastapi import APIRouter, Depends
from pydantic import BaseModel
from typing import Any
from app.nodes.registry import get_all_nodes
from app.db.models import User
from app.auth.dependencies import get_current_user

router = APIRouter()


@router.get("/nodes")
async def list_nodes(user: User = Depends(get_current_user)):
    return get_all_nodes()


class ValidateRequest(BaseModel):
    nodes: list[dict[str, Any]]
    edges: list[dict[str, Any]]


@router.post("/validate")
async def validate_graph(req: ValidateRequest, user: User = Depends(get_current_user)):
    """Validate graph structure without running it."""
    errors: list[str] = []
    node_ids = set()

    for n in req.nodes:
        node_ids.add(n.get("id", ""))

    # Extract node types
    input_nodes = []
    output_nodes = []
    for n in req.nodes:
        data = n.get("data", {})
        ntype = data.get("node_type", "") or n.get("type", "")
        if ntype == "input":
            input_nodes.append(n)
        elif ntype == "output":
            output_nodes.append(n)

    if not input_nodes:
        errors.append("No Input node found. Add an Input node.")
    if not output_nodes:
        errors.append("No Output node found. Add an Output node.")
    if len(input_nodes) > 1:
        errors.append("Multiple Input nodes found. Use only one.")

    # Check edges reference valid nodes
    for e in req.edges:
        src = e.get("source", e.get("sourceId", ""))
        tgt = e.get("target", e.get("targetId", ""))
        if src not in node_ids:
            errors.append(f"Edge references unknown source node: {src}")
        if tgt not in node_ids:
            errors.append(f"Edge references unknown target node: {tgt}")

    # Check that nodes are connected (no orphans besides input/output with 0 edges)
    connected_ids = set()
    for e in req.edges:
        connected_ids.add(e.get("source", e.get("sourceId", "")))
        connected_ids.add(e.get("target", e.get("targetId", "")))

    for n in req.nodes:
        nid = n.get("id", "")
        if nid not in connected_ids and len(req.nodes) > 1:
            data = n.get("data", {})
            label = data.get("label", nid)
            errors.append(f"Node \"{label}\" is not connected to any other node.")

    # ── Intent Classifier: check all intents have wired edges ─────────
    for n in req.nodes:
        data = n.get("data", {})
        ntype = data.get("node_type", "") or n.get("type", "")
        nid = n.get("id", "")

        if ntype == "intent_classifier":
            intents = data.get("config", {}).get("intents", [])
            wired_handles = set()
            for e in req.edges:
                if e.get("source", e.get("sourceId", "")) == nid:
                    sh = e.get("sourceHandle", "out")
                    if sh != "out":
                        wired_handles.add(sh)
            for intent in intents:
                if intent and intent not in wired_handles:
                    label = data.get("label", nid)
                    errors.append(f"Intent Classifier \"{label}\": intent \"{intent}\" has no outgoing edge.")

    # ── RAG: check retriever has upstream vector store ────────────────
    node_types_by_id = {}
    for n in req.nodes:
        data = n.get("data", {})
        node_types_by_id[n.get("id", "")] = data.get("node_type", "") or n.get("type", "")

    target_sources: dict[str, set[str]] = {}
    for e in req.edges:
        tgt = e.get("target", e.get("targetId", ""))
        src = e.get("source", e.get("sourceId", ""))
        target_sources.setdefault(tgt, set()).add(src)

    for n in req.nodes:
        data = n.get("data", {})
        ntype = data.get("node_type", "") or n.get("type", "")
        nid = n.get("id", "")
        label = data.get("label", nid)

        if ntype == "retriever":
            upstream_types = {node_types_by_id.get(s, "") for s in target_sources.get(nid, set())}
            if "vector_store" not in upstream_types:
                errors.append(f"Retriever \"{label}\" has no upstream Vector Store connected.")

        if ntype == "rag_chain":
            upstream_types = {node_types_by_id.get(s, "") for s in target_sources.get(nid, set())}
            if "retriever" not in upstream_types:
                errors.append(f"RAG Chain \"{label}\" has no upstream Retriever connected.")

    return {"valid": len(errors) == 0, "errors": errors}
