import { useWorkflowStore } from '../../hooks/useWorkflow';
import { X, Trash2, Upload, FileText } from 'lucide-react';
import type { FieldDefinition } from '../../types/nodes';
import { uploadFile } from '../../api/workflowApi';

export default function NodeConfigPanel() {
  const { nodes, selectedNodeId, setSelectedNodeId, updateNodeConfig, deleteNode } = useWorkflowStore();
  const node = nodes.find((n) => n.id === selectedNodeId);

  if (!node) return null;

  const { data } = node;
  const fields: FieldDefinition[] = (data.fields as FieldDefinition[]) ?? [];
  const config = data.config ?? {};

  const handleChange = (key: string, value: any) => {
    updateNodeConfig(node.id, { [key]: value });
  };

  return (
    <aside className="w-80 h-full bg-white border-l border-gray-200 flex flex-col">
      <div className="flex items-center justify-between px-4 py-3 border-b border-gray-200">
        <div>
          <h3 className="text-sm font-semibold text-gray-800">{data.label}</h3>
          <span className="text-xs text-gray-500">{data.node_type}</span>
        </div>
        <button onClick={() => setSelectedNodeId(null)} className="text-gray-400 hover:text-gray-700">
          <X size={16} />
        </button>
      </div>

      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {fields.map((field) => (
          <div key={field.key}>
            <label className="block text-xs text-gray-500 mb-1">{field.label}</label>
            {renderField(field, config[field.key], handleChange)}
          </div>
        ))}

        {fields.length === 0 && (
          <p className="text-sm text-gray-400">No configuration options for this node.</p>
        )}
      </div>

      {data.executionOutput && (
        <div className="border-t border-gray-200 p-4">
          <h4 className="text-xs font-semibold text-gray-500 mb-2">Output</h4>
          <pre className="text-xs text-gray-700 bg-gray-100 rounded-lg p-2 max-h-40 overflow-auto whitespace-pre-wrap break-words">
            {JSON.stringify(data.executionOutput, null, 2)}
          </pre>
        </div>
      )}

      <div className="border-t border-gray-200 p-4">
        <button
          onClick={() => deleteNode(node.id)}
          className="w-full flex items-center justify-center gap-2 px-3 py-2 rounded-lg bg-red-50 hover:bg-red-100 text-red-600 text-sm font-medium transition-colors border border-red-200"
        >
          <Trash2 size={14} />
          Delete Node
        </button>
      </div>
    </aside>
  );
}

function renderField(field: FieldDefinition, value: any, onChange: (key: string, val: any) => void) {
  const inputClass = 'w-full bg-gray-50 text-gray-800 text-sm px-3 py-1.5 rounded-lg border border-gray-300 outline-none focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500';

  switch (field.type) {
    case 'select':
      return (
        <select
          value={value ?? field.default ?? ''}
          onChange={(e) => onChange(field.key, e.target.value)}
          className={inputClass}
        >
          {(field.options ?? []).map((opt) => (
            <option key={opt} value={opt}>{opt}</option>
          ))}
        </select>
      );

    case 'textarea':
      return (
        <textarea
          value={value ?? field.default ?? ''}
          onChange={(e) => onChange(field.key, e.target.value)}
          rows={4}
          className={inputClass + ' resize-y'}
        />
      );

    case 'range':
      return (
        <div className="flex items-center gap-2">
          <input
            type="range"
            min={field.min ?? 0}
            max={field.max ?? 100}
            step={field.step ?? 0.1}
            value={value ?? field.default ?? 0}
            onChange={(e) => onChange(field.key, parseFloat(e.target.value))}
            className="flex-1 accent-indigo-600"
          />
          <span className="text-xs text-gray-600 w-10 text-right">{value ?? field.default ?? 0}</span>
        </div>
      );

    case 'number':
      return (
        <input
          type="number"
          value={value ?? field.default ?? 0}
          min={field.min}
          max={field.max}
          step={field.step ?? 1}
          onChange={(e) => onChange(field.key, parseFloat(e.target.value) || 0)}
          placeholder={field.placeholder}
          className={inputClass}
        />
      );

    case 'file': {
      const fileInfo = value as { filename?: string; path?: string } | string | undefined;
      const displayName = typeof fileInfo === 'object' ? fileInfo?.filename : (typeof fileInfo === 'string' && fileInfo ? fileInfo : null);

      return (
        <div className="space-y-1.5">
          {displayName && (
            <div className="flex items-center gap-2 px-2 py-1.5 bg-emerald-50 border border-emerald-200 rounded-lg text-xs text-emerald-700">
              <FileText size={12} />
              <span className="truncate flex-1">{displayName}</span>
              <button
                type="button"
                onClick={() => {
                  onChange(field.key, null);
                  onChange('source', '');
                }}
                className="text-emerald-400 hover:text-red-500"
              >
                <X size={12} />
              </button>
            </div>
          )}
          <label className={`flex items-center justify-center gap-2 px-3 py-2 rounded-lg border-2 border-dashed border-gray-300 hover:border-indigo-400 cursor-pointer text-xs text-gray-500 hover:text-indigo-600 transition-colors`}>
            <Upload size={14} />
            {displayName ? 'Replace file' : 'Choose file'}
            <input
              type="file"
              accept={field.accept ?? '.pdf,.csv,.txt'}
              className="hidden"
              onChange={async (e) => {
                const file = e.target.files?.[0];
                if (!file) return;
                try {
                  const result = await uploadFile(file);
                  onChange(field.key, { filename: result.filename, path: result.path });
                  // Also set 'source' to the server path so the executor can find it
                  onChange('source', result.path);
                } catch (err) {
                  console.error('Upload failed:', err);
                }
              }}
            />
          </label>
        </div>
      );
    }

    case 'dynamic_list': {
      const items: string[] = Array.isArray(value) ? value : (field.default ?? []);
      return (
        <div className="space-y-1.5">
          {items.map((item, idx) => (
            <div key={idx} className="flex items-center gap-1">
              <input
                type="text"
                value={item}
                onChange={(e) => {
                  const next = [...items];
                  next[idx] = e.target.value;
                  onChange(field.key, next);
                }}
                placeholder={field.placeholder}
                className={inputClass + ' flex-1'}
              />
              <button
                type="button"
                onClick={() => onChange(field.key, items.filter((_, i) => i !== idx))}
                className="text-red-400 hover:text-red-600 text-sm px-1"
              >
                &times;
              </button>
            </div>
          ))}
          <button
            type="button"
            onClick={() => onChange(field.key, [...items, ''])}
            className="text-xs text-indigo-600 hover:text-indigo-800 font-medium"
          >
            + Add item
          </button>
        </div>
      );
    }

    case 'text':
    default:
      return (
        <input
          type="text"
          value={value ?? field.default ?? ''}
          onChange={(e) => onChange(field.key, e.target.value)}
          placeholder={field.placeholder}
          className={inputClass}
        />
      );
  }
}
