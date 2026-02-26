import { Handle, Position, type NodeProps } from '@xyflow/react';
import { Bot } from 'lucide-react';
import type { NodeData } from '../../types/nodes';

const statusBorder: Record<string, string> = {
  idle: 'border-purple-300',
  running: 'border-yellow-400 shadow-yellow-400/30 shadow-lg',
  success: 'border-green-500 shadow-green-400/20 shadow-md',
  error: 'border-red-500 shadow-red-500/20 shadow-md',
};

export default function AgentNode({ data, selected }: NodeProps) {
  const nd = data as unknown as NodeData;
  const status = nd.executionStatus ?? 'idle';

  return (
    <div className={`rounded-xl border-2 ${statusBorder[status]} bg-white shadow-sm px-4 py-3 min-w-[180px] ${selected ? 'ring-2 ring-indigo-400' : ''}`}>
      <Handle type="target" position={Position.Left} id="input" className="!bg-purple-500 !w-3 !h-3" style={{ top: '30%' }} />
      <Handle type="target" position={Position.Left} id="tools" className="!bg-orange-500 !w-3 !h-3" style={{ top: '70%' }} />
      <div className="flex items-center gap-2 text-purple-700 font-semibold text-sm">
        <Bot size={16} />
        {nd.label}
      </div>
      <div className="flex gap-1 mt-1">
        <span className="text-[10px] text-purple-400">input</span>
        <span className="text-[10px] text-orange-400 ml-auto">tools</span>
      </div>
      {status === 'success' && nd.executionOutput && (
        <div className="mt-2 text-xs text-purple-600 truncate max-w-[220px]">{nd.executionOutput.text?.slice(0, 80)}</div>
      )}
      <Handle type="source" position={Position.Right} className="!bg-purple-500 !w-3 !h-3" />
    </div>
  );
}
