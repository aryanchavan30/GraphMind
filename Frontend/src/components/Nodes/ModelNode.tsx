import { Handle, Position, type NodeProps } from '@xyflow/react';
import { Brain } from 'lucide-react';
import type { NodeData } from '../../types/nodes';

const statusBorder: Record<string, string> = {
  idle: 'border-blue-300',
  running: 'border-yellow-400 shadow-yellow-400/30 shadow-lg',
  success: 'border-green-500 shadow-green-400/20 shadow-md',
  error: 'border-red-500 shadow-red-500/20 shadow-md',
};

export default function ModelNode({ data, selected }: NodeProps) {
  const nd = data as unknown as NodeData;
  const status = nd.executionStatus ?? 'idle';
  const model = nd.config?.model_name ?? '';

  return (
    <div className={`rounded-xl border-2 ${statusBorder[status]} bg-white shadow-sm px-4 py-3 min-w-[180px] ${selected ? 'ring-2 ring-indigo-400' : ''}`}>
      <Handle type="target" position={Position.Left} className="!bg-blue-500 !w-3 !h-3" />
      <div className="flex items-center gap-2 text-blue-700 font-semibold text-sm">
        <Brain size={16} />
        {nd.label}
      </div>
      {model && <div className="text-xs text-blue-500 mt-1">{model}</div>}
      {status === 'success' && nd.executionOutput && (
        <div className="mt-2 text-xs text-blue-600 truncate max-w-[220px]">{nd.executionOutput.text?.slice(0, 80)}</div>
      )}
      <Handle type="source" position={Position.Right} className="!bg-blue-500 !w-3 !h-3" />
    </div>
  );
}
