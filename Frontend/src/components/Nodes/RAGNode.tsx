import { Handle, Position, type NodeProps } from '@xyflow/react';
import { Library } from 'lucide-react';
import type { NodeData } from '../../types/nodes';

const statusBorder: Record<string, string> = {
  idle: 'border-emerald-300',
  running: 'border-yellow-400 shadow-yellow-400/30 shadow-lg',
  success: 'border-green-500 shadow-green-400/20 shadow-md',
  error: 'border-red-500 shadow-red-500/20 shadow-md',
};

export default function RAGNode({ data, selected }: NodeProps) {
  const nd = data as unknown as NodeData;
  const status = nd.executionStatus ?? 'idle';
  const inputPorts = nd.input_ports ?? [{ id: 'in', label: 'Input' }];
  const outputPorts = nd.output_ports ?? [{ id: 'out', label: 'Output' }];

  return (
    <div className={`rounded-xl border-2 ${statusBorder[status]} bg-white shadow-sm px-4 py-3 min-w-[180px] ${selected ? 'ring-2 ring-emerald-400' : ''}`}>
      {inputPorts.map((port, idx) => (
        <Handle
          key={port.id}
          type="target"
          position={Position.Left}
          id={port.id}
          className="!bg-emerald-500 !w-3 !h-3"
          style={{ top: `${((idx + 1) / (inputPorts.length + 1)) * 100}%` }}
        />
      ))}
      <div className="flex items-center gap-2 text-emerald-700 font-semibold text-sm">
        <Library size={16} />
        {nd.label}
      </div>
      {status === 'success' && nd.executionOutput && (
        <div className="mt-2 text-xs text-emerald-600 truncate max-w-[220px]">{nd.executionOutput.text?.slice(0, 80)}</div>
      )}
      {outputPorts.map((port, idx) => (
        <Handle
          key={port.id}
          type="source"
          position={Position.Right}
          id={port.id}
          className="!bg-emerald-500 !w-3 !h-3"
          style={{ top: `${((idx + 1) / (outputPorts.length + 1)) * 100}%` }}
        />
      ))}
    </div>
  );
}
