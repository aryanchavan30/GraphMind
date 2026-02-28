import { useEffect, useRef, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useWorkflowStore } from '../hooks/useWorkflow';
import { useAuthStore } from '../hooks/useAuth';
import {
  fetchWorkflow, fetchNodes, updateWorkflow,
  validateWorkflow, exportWorkflowCode,
} from '../api/workflowApi';
import type { Workflow, WsMessage } from '../types/workflow';
import TopBar from '../components/TopBar/TopBar';
import Sidebar from '../components/Sidebar/Sidebar';
import WorkflowCanvas from '../components/Canvas/WorkflowCanvas';
import NodeConfigPanel from '../components/Panels/NodeConfigPanel';
import ExecutionPanel from '../components/Panels/ExecutionPanel';

const WS_BASE = `ws://${window.location.hostname}:8000`;

export default function EditorPage() {
  const { workflowId: paramId } = useParams<{ workflowId: string }>();
  const navigate = useNavigate();
  const { } = useAuthStore();
  const wsRef = useRef<WebSocket | null>(null);

  const {
    workflowId, selectedNodeId,
    setWorkflow, setNodeTypes, setIsExecuting,
    setNodeExecutionStatus, setExecutionOutput, resetExecutionState,
    appendToken,
  } = useWorkflowStore();

  // Load node types on mount
  useEffect(() => {
    fetchNodes().then(setNodeTypes).catch(console.error);
  }, [setNodeTypes]);

  // Load workflow from URL param
  useEffect(() => {
    if (!paramId) return;
    fetchWorkflow(paramId)
      .then((wf) => {
        const gd = wf.graph_data ?? { nodes: [], edges: [] };
        setWorkflow(wf.id, wf.name, gd.nodes ?? [], gd.edges ?? []);
      })
      .catch((err) => {
        console.error('Failed to load workflow:', err);
        navigate('/dashboard');
      });
  }, [paramId, setWorkflow, navigate]);

  const handleLoadWorkflow = useCallback((wf: Workflow) => {
    const gd = wf.graph_data ?? { nodes: [], edges: [] };
    setWorkflow(wf.id, wf.name, gd.nodes ?? [], gd.edges ?? []);
    navigate(`/editor/${wf.id}`, { replace: true });
  }, [setWorkflow, navigate]);

  const handleSave = useCallback(async () => {
    if (!workflowId) return;
    const { workflowName } = useWorkflowStore.getState();
    const { nodes: currentNodes, edges: currentEdges } = useWorkflowStore.getState();
    try {
      await updateWorkflow(workflowId, {
        name: workflowName,
        graph_data: { nodes: currentNodes, edges: currentEdges },
      });
    } catch (err) {
      console.error('Save failed:', err);
    }
  }, [workflowId]);

  const handleRun = useCallback(async (input: string, recursionLimit?: number) => {
    if (!workflowId) return;

    // Auto-save before execution so the backend has the latest graph_data
    await handleSave();

    resetExecutionState();
    setIsExecuting(true);

    // Get token for WebSocket auth
    const token = await useAuthStore.getState().getAccessToken();
    const ws = new WebSocket(`${WS_BASE}/ws/execute/${workflowId}?token=${encodeURIComponent(token ?? '')}`);
    wsRef.current = ws;

    ws.onopen = () => {
      ws.send(JSON.stringify({ input: { text: input }, recursion_limit: recursionLimit ?? 25 }));
    };

    ws.onmessage = (evt) => {
      const msg: WsMessage = JSON.parse(evt.data);
      switch (msg.type) {
        case 'token':
          if (msg.node_id && msg.token) appendToken(msg.node_id, msg.token);
          break;
        case 'node_start':
          if (msg.node_id) setNodeExecutionStatus(msg.node_id, 'running');
          break;
        case 'node_complete':
          if (msg.node_id) setNodeExecutionStatus(msg.node_id, 'success', msg.output);
          break;
        case 'node_error':
          if (msg.node_id) setNodeExecutionStatus(msg.node_id, 'error', { error: msg.error });
          break;
        case 'execution_complete':
          setIsExecuting(false);
          setExecutionOutput(msg.output ?? { text: 'Done' });
          break;
        case 'execution_error':
        case 'error':
          setIsExecuting(false);
          setExecutionOutput({ error: msg.error ?? 'Unknown error' });
          break;
      }
    };

    ws.onerror = () => {
      setIsExecuting(false);
      setExecutionOutput({ error: 'WebSocket connection failed' });
    };

    ws.onclose = () => {
      wsRef.current = null;
    };
  }, [workflowId, handleSave, resetExecutionState, setIsExecuting, setNodeExecutionStatus, setExecutionOutput]);

  const handleCancel = useCallback(() => {
    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }
    setIsExecuting(false);
  }, [setIsExecuting]);

  const handleValidate = useCallback(async () => {
    const { nodes: n, edges: e } = useWorkflowStore.getState();
    try {
      const result = await validateWorkflow(
        n.map((nd) => ({
          id: nd.id,
          type: nd.data.node_type,
          data: nd.data,
          position: nd.position,
        })),
        e.map((ed) => ({
          id: ed.id,
          source: ed.source,
          target: ed.target,
          sourceHandle: ed.sourceHandle,
          targetHandle: ed.targetHandle,
        })),
      );
      if (result.valid) {
        alert('Workflow is valid!');
      } else {
        alert('Validation errors:\n' + result.errors.join('\n'));
      }
    } catch (err) {
      console.error('Validation failed:', err);
    }
  }, []);

  const handleExport = useCallback(async () => {
    const { nodes: n, edges: e } = useWorkflowStore.getState();
    try {
      const result = await exportWorkflowCode({
        nodes: n.map((nd) => ({
          id: nd.id,
          type: nd.data.node_type,
          data: nd.data,
          position: nd.position,
        })),
        edges: e.map((ed) => ({
          id: ed.id,
          source: ed.source,
          target: ed.target,
          sourceHandle: ed.sourceHandle,
          targetHandle: ed.targetHandle,
        })),
      });
      // Download the file
      const blob = new Blob([result.code], { type: 'text/x-python' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = result.filename;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      console.error('Export failed:', err);
    }
  }, []);

  return (
    <div className="h-screen flex flex-col bg-[#0a0d14] overflow-hidden">
      <TopBar
        onSave={handleSave}
        onRun={handleRun}
        onCancel={handleCancel}
        onValidate={handleValidate}
        onExport={handleExport}
      />
      <div className="flex flex-1 overflow-hidden">
        <Sidebar onLoadWorkflow={handleLoadWorkflow} />
        <div className="flex-1 relative">
          <WorkflowCanvas />
          <ExecutionPanel />
        </div>
        {selectedNodeId && <NodeConfigPanel />}
      </div>
    </div>
  );
}
