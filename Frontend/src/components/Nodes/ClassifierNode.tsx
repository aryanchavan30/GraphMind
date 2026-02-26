import { Handle, Position, type NodeProps } from '@xyflow/react';
import { GitBranch } from 'lucide-react';
import type { NodeData } from '../../types/nodes';

const statusBorder: Record<string, string> = {
  idle: 'border-violet-300',
  running: 'border-yellow-400 shadow-yellow-400/30 shadow-lg',
  success: 'border-green-500 shadow-green-400/20 shadow-md',
  error: 'border-red-500 shadow-red-500/20 shadow-md',
};

export default function ClassifierNode({ data, selected }: NodeProps) {
  const nd = data as unknown as NodeData;
  const status = nd.executionStatus ?? 'idle';
  const intents: string[] = (nd.config?.intents as string[]) ?? ['greeting', 'question', 'complaint'];

  return (
    <div className={`rounded-xl border-2 ${statusBorder[status]} bg-white shadow-sm px-4 py-3 min-w-[180px] ${selected ? 'ring-2 ring-violet-400' : ''}`}>
      <Handle
        type="target"
        position={Position.Left}
        id="in"
        className="!bg-violet-500 !w-3 !h-3"
      />
      <div className="flex items-center gap-2 text-violet-700 font-semibold text-sm">
        <GitBranch size={16} />
        {nd.label}
      </div>
      {status === 'success' && nd.executionOutput && (
        <div className="mt-1 text-xs text-violet-600 truncate max-w-[220px]">{nd.executionOutput.text?.slice(0, 80)}</div>
      )}
      <div className="mt-2 space-y-1">
        {intents.map((intent, idx) => (
          <div key={intent || idx} className="flex items-center justify-end gap-1 relative">
            <span className="text-[10px] text-violet-500 font-medium">{intent}</span>
            <Handle
              type="source"
              position={Position.Right}
              id={intent}
              className="!bg-violet-500 !w-2.5 !h-2.5"
              style={{ top: 'auto', position: 'relative', transform: 'none' }}
            />
          </div>
        ))}
      </div>
    </div>
  );
}
