import json
import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.database import async_session
from app.db.models import Workflow, WorkflowExecution
from app.core.executor import execute_workflow

router = APIRouter()


@router.websocket("/ws/execute/{workflow_id}")
async def ws_execute(websocket: WebSocket, workflow_id: str):
    await websocket.accept()

    try:
        # Get workflow from DB
        async with async_session() as session:
            wf = await session.get(Workflow, uuid.UUID(workflow_id))
            if not wf:
                await websocket.send_json({"type": "error", "error": "Workflow not found"})
                await websocket.close()
                return
            graph_data = wf.graph_data

            # Wait for execute command from client
            msg = await websocket.receive_json()
            if msg.get("type") != "execute":
                await websocket.send_json({"type": "error", "error": "Expected execute message"})
                await websocket.close()
                return

            user_input = msg.get("input", {})

            # Create execution record
            execution = WorkflowExecution(
                workflow_id=wf.id,
                status="running",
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

        # Execute
        try:
            result = await execute_workflow(
                graph_data=graph_data,
                user_input=user_input,
                on_node_start=on_node_start,
                on_node_complete=on_node_complete,
                on_node_error=on_node_error,
            )

            await websocket.send_json({"type": "execution_complete", "output": result})

            # Update execution record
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
