import { Trash2, Unlink } from 'lucide-react';

interface ContextMenuProps {
  x: number;
  y: number;
  type: 'node' | 'edge';
  onDelete: () => void;
  onDisconnect?: () => void;
  onClose: () => void;
}

export default function ContextMenu({ x, y, type, onDelete, onDisconnect, onClose }: ContextMenuProps) {
  return (
    <>
      <div className="fixed inset-0 z-40" onClick={onClose} onContextMenu={(e) => { e.preventDefault(); onClose(); }} />

      <div
        className="fixed z-50 bg-[#141825] border border-slate-700/50 rounded-lg shadow-2xl shadow-black/50 py-1 min-w-[150px]"
        style={{ left: x, top: y }}
      >
        {type === 'node' && onDisconnect && (
          <button
            onClick={() => { onDisconnect(); onClose(); }}
            className="w-full flex items-center gap-2 px-3 py-1.5 text-xs text-slate-300 hover:bg-slate-800/60 transition-colors"
          >
            <Unlink size={13} className="text-amber-400" />
            Disconnect All
          </button>
        )}
        {type === 'edge' && (
          <button
            onClick={() => { onDelete(); onClose(); }}
            className="w-full flex items-center gap-2 px-3 py-1.5 text-xs text-slate-300 hover:bg-slate-800/60 transition-colors"
          >
            <Unlink size={13} className="text-amber-400" />
            Disconnect
          </button>
        )}
        <button
          onClick={() => { onDelete(); onClose(); }}
          className="w-full flex items-center gap-2 px-3 py-1.5 text-xs text-red-400 hover:bg-slate-800/60 transition-colors"
        >
          <Trash2 size={13} />
          Delete {type === 'node' ? 'Node' : 'Edge'}
        </button>
      </div>
    </>
  );
}
