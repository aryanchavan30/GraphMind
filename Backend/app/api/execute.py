import asyncio
import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, HTTPException, Depends
from jose import JWTError
from pydantic import BaseModel
from sqlalchemy import select
from app.db.database import async_session, get_session, AsyncSession
from app.db.models import User, Workflow, WorkflowExecution
from app.core.executor import execute_workflow
from app.auth.dependencies import get_current_user
from app.auth.security import decode_access_token

router = APIRouter()

EXECUTION_TIMEOUT = 300  # 5 minutes


class ExecuteRequest(BaseModel):
    input: dict = {}


@router.post("/api/execute/{workflow_id}")
async def rest_execute(
    workflow_id: str,
    body: ExecuteRequest,
    user: User = Depends(get_current_user),
):
    """Execute a workflow synchronously and return the result."""
    async with async_session() as session:
        wf = await session.get(Workflow, uuid.UUID(workflow_id))
        if not wf or wf.user_id != user.id:
            raise HTTPException(status_code=404, detail="Workflow not found")
        graph_data = wf.graph_data

        execution = WorkflowExecution(
            workflow_id=wf.id,
            status="running",
            input_data=body.input,
            started_at=datetime.now(timezone.utc),
        )
        session.add(execution)
        await session.commit()
        await session.refresh(execution)
        execution_id = execution.id

    try:
        result = await asyncio.wait_for(
            execute_workflow(graph_data=graph_data, user_input=body.input, user_id=user.id),
            timeout=EXECUTION_TIMEOUT,
        )

        async with async_session() as session:
            exec_record = await session.get(WorkflowExecution, execution_id)
            exec_record.status = "success"
            exec_record.output_data = result
            exec_record.completed_at = datetime.now(timezone.utc)
            await session.commit()

        return {
            "execution_id": str(execution_id),
            "status": "success",
            "output": result,
        }

    except asyncio.TimeoutError:
        async with async_session() as session:
            exec_record = await session.get(WorkflowExecution, execution_id)
            exec_record.status = "error"
            exec_record.error_message = "Execution timed out"
            exec_record.completed_at = datetime.now(timezone.utc)
            await session.commit()
        raise HTTPException(status_code=504, detail="Execution timed out")

    except Exception as e:
        async with async_session() as session:
            exec_record = await session.get(WorkflowExecution, execution_id)
            exec_record.status = "error"
            exec_record.error_message = str(e)
            exec_record.completed_at = datetime.now(timezone.utc)
            await session.commit()
        raise HTTPException(status_code=500, detail=str(e))


class ResumeRequest(BaseModel):
    input: dict = {}


@router.post("/api/execute/{workflow_id}/resume/{execution_id}")
async def resume_execution(
    workflow_id: str,
    execution_id: str,
    body: ResumeRequest,
    user: User = Depends(get_current_user),
):
    """Resume a paused or failed execution from its checkpoint."""
    async with async_session() as session:
        wf = await session.get(Workflow, uuid.UUID(workflow_id))
        if not wf or wf.user_id != user.id:
            raise HTTPException(status_code=404, detail="Workflow not found")

        exec_record = await session.get(WorkflowExecution, uuid.UUID(execution_id))
        if not exec_record or exec_record.workflow_id != wf.id:
            raise HTTPException(status_code=404, detail="Execution not found")
        if not exec_record.thread_id:
            raise HTTPException(status_code=400, detail="Execution has no checkpoint thread")

        graph_data = wf.graph_data
        thread_id = exec_record.thread_id

    try:
        result = await asyncio.wait_for(
            execute_workflow(
                graph_data=graph_data,
                user_input=body.input,
                user_id=user.id,
                thread_id=thread_id,
            ),
            timeout=EXECUTION_TIMEOUT,
        )

        async with async_session() as session:
            exec_record = await session.get(WorkflowExecution, uuid.UUID(execution_id))
            exec_record.status = "success"
            exec_record.output_data = result
            exec_record.completed_at = datetime.now(timezone.utc)
            await session.commit()

        return {
            "execution_id": execution_id,
            "status": "success",
            "output": result,
        }
    except Exception as e:
        async with async_session() as session:
            exec_record = await session.get(WorkflowExecution, uuid.UUID(execution_id))
            exec_record.status = "error"
            exec_record.error_message = str(e)
            exec_record.completed_at = datetime.now(timezone.utc)
            await session.commit()
        raise HTTPException(status_code=500, detail=str(e))


async def _authenticate_ws(token: str) -> uuid.UUID:
    """Validate a JWT token for WebSocket connections. Returns user_id."""
    try:
        payload = decode_access_token(token)
        return uuid.UUID(payload["sub"])
    except (JWTError, KeyError, ValueError):
        raise ValueError("Invalid token")


@router.websocket("/ws/execute/{workflow_id}")
async def ws_execute(websocket: WebSocket, workflow_id: str):
    # Authenticate via query param: ws://...?token=<JWT>
    token = websocket.query_params.get("token")
    if not token:
        await websocket.close(code=4001, reason="Missing token")
        return

    try:
        user_id = await _authenticate_ws(token)
    except ValueError:
        await websocket.close(code=4001, reason="Invalid token")
        return

    await websocket.accept()

    try:
        async with async_session() as session:
            wf = await session.get(Workflow, uuid.UUID(workflow_id))
            if not wf or wf.user_id != user_id:
                await websocket.send_json({"type": "error", "error": "Workflow not found"})
                await websocket.close()
                return
            graph_data = wf.graph_data

            # Wait for execute command from client
            msg = await websocket.receive_json()
            user_input = msg.get("input", {})

            # Generate thread_id for checkpointing
            thread_id = str(uuid.uuid4())

            # Create execution record
            execution = WorkflowExecution(
                workflow_id=wf.id,
                status="running",
                thread_id=thread_id,
                input_data=user_input,
                started_at=datetime.now(timezone.utc),
            )
            session.add(execution)
            await session.commit()
            await session.refresh(execution)
            execution_id = execution.id

        # Define callbacks
        async def on_node_start(node_id: str):
            await websocket.send_json({"type": "node_start", "node_id": node_id})

        async def on_node_complete(node_id: str, output: dict):
            await websocket.send_json({"type": "node_complete", "node_id": node_id, "output": output})

        async def on_node_error(node_id: str, error: str):
            await websocket.send_json({"type": "node_error", "node_id": node_id, "error": error})

        async def on_token(node_id: str, token: str):
            await websocket.send_json({"type": "token", "node_id": node_id, "token": token})

        # Parse optional recursion_limit from client message
        recursion_limit = msg.get("recursion_limit", 25)

        # Execute
        try:
            result = await execute_workflow(
                graph_data=graph_data,
                user_input=user_input,
                on_node_start=on_node_start,
                on_node_complete=on_node_complete,
                on_node_error=on_node_error,
                on_token=on_token,
                user_id=user_id,
                recursion_limit=recursion_limit,
                thread_id=thread_id,
            )

            await websocket.send_json({
                "type": "execution_complete",
                "output": result,
                "thread_id": thread_id,
                "execution_id": str(execution_id),
            })

            async with async_session() as session:
                exec_record = await session.get(WorkflowExecution, execution_id)
                exec_record.status = "success"
                exec_record.output_data = result
                exec_record.completed_at = datetime.now(timezone.utc)
                await session.commit()

        except Exception as e:
            await websocket.send_json({"type": "execution_error", "error": str(e)})

            async with async_session() as session:
                exec_record = await session.get(WorkflowExecution, execution_id)
                exec_record.status = "error"
                exec_record.error_message = str(e)
                exec_record.completed_at = datetime.now(timezone.utc)
                await session.commit()

    except WebSocketDisconnect:
        pass
    except Exception as e:
        try:
            await websocket.send_json({"type": "error", "error": str(e)})
        except Exception:
            pass
