import { useCallback, useState } from 'react';
import { ReactFlowProvider } from '@xyflow/react';
import Sidebar from './components/Sidebar/Sidebar';
import TopBar from './components/TopBar/TopBar';
import WorkflowCanvas from './components/Canvas/WorkflowCanvas';
import NodeConfigPanel from './components/Panels/NodeConfigPanel';
import ExecutionPanel from './components/Panels/ExecutionPanel';
import { useWorkflowStore } from './hooks/useWorkflow';
import { useWebSocket } from './hooks/useWebSocket';
import { updateWorkflow, validateWorkflow, exportWorkflowCode } from './api/workflowApi';
import type { Workflow } from './types/workflow';
import { CheckCircle, XCircle, X } from 'lucide-react';

interface ValidationResult {
  valid: boolean;
  errors: string[];
}

export default function App() {
  const store = useWorkflowStore();
  const { execute, cancel } = useWebSocket();
  const [validation, setValidation] = useState<ValidationResult | null>(null);

  const handleLoadWorkflow = useCallback(
    (wf: Workflow) => {
      const nodes = wf.graph_data?.nodes ?? [];
      const edges = wf.graph_data?.edges ?? [];
      store.setWorkflow(wf.id, wf.name, nodes, edges);
    },
    [store],
  );

  const handleSave = useCallback(async () => {
    if (!store.workflowId) return;
    await updateWorkflow(store.workflowId, {
      name: store.workflowName,
      graph_data: { nodes: store.nodes, edges: store.edges },
    });
  }, [store]);

  const handleRun = useCallback(
    (inputText: string) => {
      if (!store.workflowId) return;
      updateWorkflow(store.workflowId, {
        name: store.workflowName,
        graph_data: { nodes: store.nodes, edges: store.edges },
      }).then(() => {
        execute(store.workflowId!, { text: inputText });
      });
    },
    [store, execute],
  );

  const handleValidate = useCallback(async () => {
    if (!store.workflowId) return;
    try {
      const result = await validateWorkflow(store.nodes, store.edges);
      setValidation(result);
      setTimeout(() => setValidation(null), 5000);
    } catch {
      setValidation({ valid: false, errors: ['Validation request failed'] });
      setTimeout(() => setValidation(null), 5000);
    }
  }, [store]);

  const handleExport = useCallback(async () => {
    if (!store.workflowId) return;
    try {
      const result = await exportWorkflowCode({ nodes: store.nodes, edges: store.edges });
      const blob = new Blob([result.code], { type: 'text/x-python' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = result.filename || 'workflow.py';
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    } catch (e) {
      console.error('Export failed:', e);
    }
  }, [store]);

  return (
    <ReactFlowProvider>
      <div className="h-screen flex flex-col bg-gray-50">
        <TopBar onSave={handleSave} onRun={handleRun} onCancel={cancel} onValidate={handleValidate} onExport={handleExport} />
        <div className="flex flex-1 overflow-hidden relative">
          <Sidebar onLoadWorkflow={handleLoadWorkflow} />
          <WorkflowCanvas />
          <NodeConfigPanel />
          <ExecutionPanel />

          {validation && (
            <div className={`absolute top-4 left-1/2 -translate-x-1/2 z-50 flex items-start gap-3 px-4 py-3 rounded-lg shadow-lg border ${
              validation.valid
                ? 'bg-green-50 border-green-200 text-green-800'
                : 'bg-red-50 border-red-200 text-red-800'
            }`}>
              {validation.valid ? (
                <CheckCircle size={18} className="text-green-500 mt-0.5 shrink-0" />
              ) : (
                <XCircle size={18} className="text-red-500 mt-0.5 shrink-0" />
              )}
              <div className="text-sm">
                {validation.valid ? (
                  <p className="font-medium">Workflow is valid!</p>
                ) : (
                  <div>
                    <p className="font-medium mb-1">Validation errors:</p>
                    <ul className="list-disc list-inside space-y-0.5">
                      {validation.errors.map((err, i) => (
                        <li key={i}>{err}</li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
              <button onClick={() => setValidation(null)} className="text-gray-400 hover:text-gray-600 shrink-0">
                <X size={14} />
              </button>
            </div>
          )}
        </div>
      </div>
    </ReactFlowProvider>
  );
}
