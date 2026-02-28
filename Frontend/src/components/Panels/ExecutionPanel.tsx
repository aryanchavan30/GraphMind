import { useEffect, useRef } from 'react';
import { useWorkflowStore } from '../../hooks/useWorkflow';
import { CheckCircle, XCircle, Loader2, X } from 'lucide-react';

export default function ExecutionPanel() {
  const { executionOutput, isExecuting, nodes, streamingTokens, setExecutionOutput, resetExecutionState } = useWorkflowStore();
  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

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
    <div className="absolute bottom-4 right-4 w-72 bg-[#0f1320]/95 border border-slate-800/60 rounded-xl shadow-2xl shadow-black/40 overflow-hidden z-50 backdrop-blur-sm">
      {/* Header */}
      <div className="px-3 py-2 border-b border-slate-800/60 flex items-center gap-2">
        {isExecuting ? (
          <Loader2 size={13} className="text-amber-400 animate-spin" />
        ) : executionOutput?.error ? (
          <XCircle size={13} className="text-red-400" />
        ) : (
          <CheckCircle size={13} className="text-emerald-400" />
        )}
        <span className="text-[11px] font-semibold text-slate-300 flex-1">
          {isExecuting ? 'Executing...' : executionOutput?.error ? 'Failed' : 'Complete'}
        </span>
        {!isExecuting && (
          <button onClick={handleDismiss} className="text-slate-600 hover:text-slate-400 transition-colors">
            <X size={13} />
          </button>
        )}
      </div>

      {/* Node statuses */}
      <div className="p-2.5 space-y-1.5 max-h-52 overflow-auto dark-scroll">
        {executingNodes.map((n) => (
          <div key={n.id} className="flex items-center gap-2 text-[11px]">
            {n.data.executionStatus === 'running' && <Loader2 size={11} className="text-amber-400 animate-spin shrink-0" />}
            {n.data.executionStatus === 'success' && <CheckCircle size={11} className="text-emerald-400 shrink-0" />}
            {n.data.executionStatus === 'error' && <XCircle size={11} className="text-red-400 shrink-0" />}
            <span className="text-slate-400 truncate">{n.data.label}</span>
          </div>
        ))}

        {/* Streaming tokens */}
        {isExecuting && Object.keys(streamingTokens).length > 0 && (
          <div className="mt-2 border-t border-slate-800/60 pt-2">
            <p className="text-[9px] text-slate-500 mb-1 font-semibold uppercase tracking-wider">Streaming</p>
            <pre className="text-[11px] text-slate-300 bg-slate-800/40 rounded-md p-2 whitespace-pre-wrap break-words max-h-28 overflow-auto font-mono dark-scroll">
              {Object.values(streamingTokens).join('')}
              <span className="inline-block w-1.5 h-3.5 bg-cyan-400 animate-pulse ml-0.5 align-middle" />
            </pre>
          </div>
        )}

        {executionOutput && (
          <div className="mt-2 border-t border-slate-800/60 pt-2">
            <p className="text-[9px] text-slate-500 mb-1 font-semibold uppercase tracking-wider">Result</p>
            <pre className="text-[11px] text-slate-300 bg-slate-800/40 rounded-md p-2 whitespace-pre-wrap break-words max-h-28 overflow-auto font-mono dark-scroll">
              {executionOutput.error ?? executionOutput.text ?? JSON.stringify(executionOutput, null, 2)}
            </pre>
          </div>
        )}
      </div>
    </div>
  );
}
