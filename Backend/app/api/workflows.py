import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from app.db.database import get_session
from app.db.models import User, Workflow, WorkflowVersion
from app.auth.dependencies import get_current_user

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
    current_version: int = 1
    created_at: str
    updated_at: str

    model_config = {"from_attributes": True}


def _to_response(wf: Workflow) -> dict:
    return {
        "id": str(wf.id),
        "name": wf.name,
        "description": wf.description,
        "graph_data": wf.graph_data,
        "current_version": wf.current_version,
        "created_at": wf.created_at.isoformat(),
        "updated_at": wf.updated_at.isoformat(),
    }


async def _get_user_workflow(
    workflow_id: str, user: User, session: AsyncSession
) -> Workflow:
    """Get a workflow and verify ownership. Raises 404 if not found or not owned."""
    wf = await session.get(Workflow, uuid.UUID(workflow_id))
    if not wf or wf.user_id != user.id:
        raise HTTPException(status_code=404, detail="Workflow not found")
    return wf


@router.get("/workflows")
async def list_workflows(
    session: AsyncSession = Depends(get_session),
    user: User = Depends(get_current_user),
):
    result = await session.execute(
        select(Workflow)
        .where(Workflow.user_id == user.id)
        .order_by(Workflow.updated_at.desc())
    )
    workflows = result.scalars().all()
    return [_to_response(wf) for wf in workflows]


@router.post("/workflows", status_code=201)
async def create_workflow(
    body: WorkflowCreate,
    session: AsyncSession = Depends(get_session),
    user: User = Depends(get_current_user),
):
    wf = Workflow(
        user_id=user.id,
        name=body.name,
        description=body.description,
        graph_data=body.graph_data,
    )
    session.add(wf)
    await session.commit()
    await session.refresh(wf)
    return _to_response(wf)


@router.get("/workflows/{workflow_id}")
async def get_workflow(
    workflow_id: str,
    session: AsyncSession = Depends(get_session),
    user: User = Depends(get_current_user),
):
    wf = await _get_user_workflow(workflow_id, user, session)
    return _to_response(wf)


@router.put("/workflows/{workflow_id}")
async def update_workflow(
    workflow_id: str,
    body: WorkflowUpdate,
    session: AsyncSession = Depends(get_session),
    user: User = Depends(get_current_user),
):
    wf = await _get_user_workflow(workflow_id, user, session)

    # Snapshot current version before overwriting graph_data
    if body.graph_data is not None and wf.graph_data:
        version = WorkflowVersion(
            workflow_id=wf.id,
            version=wf.current_version,
            graph_data=wf.graph_data,
        )
        session.add(version)
        wf.current_version += 1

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
async def delete_workflow(
    workflow_id: str,
    session: AsyncSession = Depends(get_session),
    user: User = Depends(get_current_user),
):
    wf = await _get_user_workflow(workflow_id, user, session)
    await session.delete(wf)
    await session.commit()


@router.get("/workflows/{workflow_id}/versions")
async def list_versions(
    workflow_id: str,
    session: AsyncSession = Depends(get_session),
    user: User = Depends(get_current_user),
):
    wf = await _get_user_workflow(workflow_id, user, session)
    result = await session.execute(
        select(WorkflowVersion)
        .where(WorkflowVersion.workflow_id == wf.id)
        .order_by(WorkflowVersion.version.desc())
    )
    versions = result.scalars().all()
    return [
        {
            "id": str(v.id),
            "version": v.version,
            "created_at": v.created_at.isoformat(),
        }
        for v in versions
    ]


@router.get("/workflows/{workflow_id}/versions/{version}")
async def get_version(
    workflow_id: str,
    version: int,
    session: AsyncSession = Depends(get_session),
    user: User = Depends(get_current_user),
):
    wf = await _get_user_workflow(workflow_id, user, session)
    result = await session.execute(
        select(WorkflowVersion)
        .where(WorkflowVersion.workflow_id == wf.id, WorkflowVersion.version == version)
    )
    v = result.scalar_one_or_none()
    if not v:
        raise HTTPException(status_code=404, detail=f"Version {version} not found")
    return {
        "id": str(v.id),
        "version": v.version,
        "graph_data": v.graph_data,
        "created_at": v.created_at.isoformat(),
    }


@router.post("/workflows/{workflow_id}/revert/{version}")
async def revert_to_version(
    workflow_id: str,
    version: int,
    session: AsyncSession = Depends(get_session),
    user: User = Depends(get_current_user),
):
    wf = await _get_user_workflow(workflow_id, user, session)
    result = await session.execute(
        select(WorkflowVersion)
        .where(WorkflowVersion.workflow_id == wf.id, WorkflowVersion.version == version)
    )
    v = result.scalar_one_or_none()
    if not v:
        raise HTTPException(status_code=404, detail=f"Version {version} not found")

    # Snapshot current state before reverting
    snapshot = WorkflowVersion(
        workflow_id=wf.id,
        version=wf.current_version,
        graph_data=wf.graph_data,
    )
    session.add(snapshot)
    wf.current_version += 1

    wf.graph_data = v.graph_data
    wf.updated_at = datetime.now(timezone.utc)
    await session.commit()
    await session.refresh(wf)
    return _to_response(wf)
