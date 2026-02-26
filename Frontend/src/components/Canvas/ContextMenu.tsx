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
      {/* Invisible overlay to catch clicks outside */}
      <div className="fixed inset-0 z-40" onClick={onClose} onContextMenu={(e) => { e.preventDefault(); onClose(); }} />

      <div
        className="fixed z-50 bg-white border border-gray-200 rounded-lg shadow-xl py-1 min-w-[160px]"
        style={{ left: x, top: y }}
      >
        {type === 'node' && onDisconnect && (
          <button
            onClick={() => { onDisconnect(); onClose(); }}
            className="w-full flex items-center gap-2 px-3 py-2 text-sm text-gray-700 hover:bg-gray-100 transition-colors"
          >
            <Unlink size={14} className="text-orange-500" />
            Disconnect All Edges
          </button>
        )}
        {type === 'edge' && (
          <button
            onClick={() => { onDelete(); onClose(); }}
            className="w-full flex items-center gap-2 px-3 py-2 text-sm text-gray-700 hover:bg-gray-100 transition-colors"
          >
            <Unlink size={14} className="text-orange-500" />
            Disconnect
          </button>
        )}
        <button
          onClick={() => { onDelete(); onClose(); }}
          className="w-full flex items-center gap-2 px-3 py-2 text-sm text-red-600 hover:bg-gray-100 transition-colors"
        >
          <Trash2 size={14} />
          Delete {type === 'node' ? 'Node' : 'Edge'}
        </button>
      </div>
    </>
  );
}
