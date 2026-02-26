import { Handle, Position, type NodeProps } from '@xyflow/react';
import { FileOutput } from 'lucide-react';
import type { NodeData } from '../../types/nodes';

const statusBorder: Record<string, string> = {
  idle: 'border-green-300',
  running: 'border-yellow-400 shadow-yellow-400/30 shadow-lg',
  success: 'border-green-500 shadow-green-400/20 shadow-md',
  error: 'border-red-500 shadow-red-500/20 shadow-md',
};

export default function OutputNode({ data, selected }: NodeProps) {
  const nd = data as unknown as NodeData;
  const status = nd.executionStatus ?? 'idle';

  return (
    <div className={`rounded-xl border-2 ${statusBorder[status]} bg-white shadow-sm px-4 py-3 min-w-[160px] ${selected ? 'ring-2 ring-indigo-400' : ''}`}>
      <Handle type="target" position={Position.Left} className="!bg-green-500 !w-3 !h-3" />
      <div className="flex items-center gap-2 text-green-700 font-semibold text-sm">
        <FileOutput size={16} />
        {nd.label}
      </div>
      {status === 'success' && nd.executionOutput && (
        <div className="mt-2 text-xs text-green-600 max-w-[250px] whitespace-pre-wrap break-words max-h-[100px] overflow-auto">{nd.executionOutput.text}</div>
      )}
    </div>
  );
}
