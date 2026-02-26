import { useEffect, useRef } from 'react';
import { useWorkflowStore } from '../../hooks/useWorkflow';
import { CheckCircle, XCircle, Loader2, X } from 'lucide-react';

export default function ExecutionPanel() {
  const { executionOutput, isExecuting, nodes, setExecutionOutput, resetExecutionState } = useWorkflowStore();
  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  // Auto-dismiss 5s after execution completes
  useEffect(() => {
    if (!isExecuting && executionOutput) {
      timerRef.current = setTimeout(() => {
        setExecutionOutput(null);
        resetExecutionState();
      }, 5000);
    }
    return () => {
      if (timerRef.current) clearTimeout(timerRef.current);
    };
  }, [isExecuting, executionOutput, setExecutionOutput, resetExecutionState]);

  if (!isExecuting && !executionOutput) return null;

  const executingNodes = nodes.filter((n) => n.data.executionStatus && n.data.executionStatus !== 'idle');

  const handleDismiss = () => {
    if (timerRef.current) clearTimeout(timerRef.current);
    setExecutionOutput(null);
    resetExecutionState();
  };

  return (
    <div className="absolute bottom-4 right-4 w-80 bg-white border border-gray-200 rounded-xl shadow-lg overflow-hidden z-50">
      <div className="px-4 py-2 border-b border-gray-200 flex items-center gap-2">
        {isExecuting ? (
          <Loader2 size={14} className="text-yellow-500 animate-spin" />
        ) : executionOutput?.error ? (
          <XCircle size={14} className="text-red-500" />
        ) : (
          <CheckCircle size={14} className="text-green-500" />
        )}
        <span className="text-xs font-semibold text-gray-800 flex-1">
          {isExecuting ? 'Executing...' : executionOutput?.error ? 'Execution Failed' : 'Execution Complete'}
        </span>
        {!isExecuting && (
          <button onClick={handleDismiss} className="text-gray-400 hover:text-gray-600">
            <X size={14} />
          </button>
        )}
      </div>

      <div className="p-3 space-y-2 max-h-64 overflow-auto">
        {executingNodes.map((n) => (
          <div key={n.id} className="flex items-center gap-2 text-xs">
            {n.data.executionStatus === 'running' && <Loader2 size={12} className="text-yellow-500 animate-spin" />}
            {n.data.executionStatus === 'success' && <CheckCircle size={12} className="text-green-500" />}
            {n.data.executionStatus === 'error' && <XCircle size={12} className="text-red-500" />}
            <span className="text-gray-700">{n.data.label}</span>
          </div>
        ))}

        {executionOutput && (
          <div className="mt-2 border-t border-gray-200 pt-2">
            <p className="text-[10px] text-gray-500 mb-1 font-semibold">Result</p>
            <pre className="text-xs text-gray-700 bg-gray-100 rounded p-2 whitespace-pre-wrap break-words max-h-32 overflow-auto">
              {executionOutput.error ?? executionOutput.text ?? JSON.stringify(executionOutput, null, 2)}
            </pre>
          </div>
        )}
      </div>
    </div>
  );
}
