import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from app.db.database import get_session
from app.db.models import Workflow

router = APIRouter()


class WorkflowCreate(BaseModel):
    name: str
    description: str | None = None
    graph_data: dict = {}


class WorkflowUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    graph_data: dict | None = None


class WorkflowResponse(BaseModel):
    id: str
    name: str
    description: str | None
    graph_data: dict
    created_at: str
    updated_at: str

    model_config = {"from_attributes": True}


def _to_response(wf: Workflow) -> dict:
    return {
        "id": str(wf.id),
        "name": wf.name,
        "description": wf.description,
        "graph_data": wf.graph_data,
        "created_at": wf.created_at.isoformat(),
        "updated_at": wf.updated_at.isoformat(),
    }


@router.get("/workflows")
async def list_workflows(session: AsyncSession = Depends(get_session)):
    result = await session.execute(select(Workflow).order_by(Workflow.updated_at.desc()))
    workflows = result.scalars().all()
    return [_to_response(wf) for wf in workflows]


@router.post("/workflows", status_code=201)
async def create_workflow(body: WorkflowCreate, session: AsyncSession = Depends(get_session)):
    wf = Workflow(
        name=body.name,
        description=body.description,
        graph_data=body.graph_data,
    )
    session.add(wf)
    await session.commit()
    await session.refresh(wf)
    return _to_response(wf)


@router.get("/workflows/{workflow_id}")
async def get_workflow(workflow_id: str, session: AsyncSession = Depends(get_session)):
    wf = await session.get(Workflow, uuid.UUID(workflow_id))
    if not wf:
        raise HTTPException(status_code=404, detail="Workflow not found")
    return _to_response(wf)


@router.put("/workflows/{workflow_id}")
async def update_workflow(workflow_id: str, body: WorkflowUpdate, session: AsyncSession = Depends(get_session)):
    wf = await session.get(Workflow, uuid.UUID(workflow_id))
    if not wf:
        raise HTTPException(status_code=404, detail="Workflow not found")
    if body.name is not None:
        wf.name = body.name
    if body.description is not None:
        wf.description = body.description
    if body.graph_data is not None:
        wf.graph_data = body.graph_data
    wf.updated_at = datetime.now(timezone.utc)
    await session.commit()
    await session.refresh(wf)
    return _to_response(wf)


@router.delete("/workflows/{workflow_id}", status_code=204)
async def delete_workflow(workflow_id: str, session: AsyncSession = Depends(get_session)):
    wf = await session.get(Workflow, uuid.UUID(workflow_id))
    if not wf:
        raise HTTPException(status_code=404, detail="Workflow not found")
    await session.delete(wf)
    await session.commit()
