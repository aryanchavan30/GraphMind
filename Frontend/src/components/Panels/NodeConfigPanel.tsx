import { useEffect } from 'react';
import { useWorkflowStore } from '../../hooks/useWorkflow';
import { useSettingsStore, SETTINGS_TO_NODE_FIELDS } from '../../hooks/useSettings';
import { X, Trash2, Upload, FileText } from 'lucide-react';
import type { FieldDefinition } from '../../types/nodes';
import { uploadFile } from '../../api/workflowApi';

/** Check if a node field has a saved global setting. */
function getSettingsHint(nodeType: string, fieldKey: string, settings: Record<string, string>): string | null {
  for (const [settingsKey, mapping] of Object.entries(SETTINGS_TO_NODE_FIELDS)) {
    if (mapping.fieldKey === fieldKey && mapping.nodeTypes.includes(nodeType)) {
      const val = settings[settingsKey];
      if (val && !val.startsWith('*')) return 'using saved key';
      if (val && val.startsWith('*')) return 'saved key set';
    }
  }
  return null;
}

export default function NodeConfigPanel() {
  const { nodes, selectedNodeId, setSelectedNodeId, updateNodeConfig, deleteNode } = useWorkflowStore();
  const { settings, loaded, fetchSettings } = useSettingsStore();
  const node = nodes.find((n) => n.id === selectedNodeId);

  useEffect(() => {
    if (!loaded) fetchSettings();
  }, [loaded, fetchSettings]);

  if (!node) return null;

  const { data } = node;
  const nodeType = data.node_type as string;
  const fields: FieldDefinition[] = (data.fields as FieldDefinition[]) ?? [];
  const config = data.config ?? {};
  const settingsMap = settings as unknown as Record<string, string>;

  const handleChange = (key: string, value: any) => {
    updateNodeConfig(node.id, { [key]: value });
  };

  return (
    <aside className="w-72 h-full bg-[#0c0f18] border-l border-slate-800/60 flex flex-col shrink-0">
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-3 border-b border-slate-800/60">
        <div>
          <h3 className="text-sm font-semibold text-slate-200">{data.label}</h3>
          <span className="text-[10px] text-slate-500 font-mono">{data.node_type}</span>
        </div>
        <button
          onClick={() => setSelectedNodeId(null)}
          className="text-slate-500 hover:text-slate-300 transition-colors"
        >
          <X size={15} />
        </button>
      </div>

      {/* Fields */}
      <div className="flex-1 overflow-y-auto p-3 space-y-3 dark-scroll">
        {fields.map((field) => {
          const hint = getSettingsHint(nodeType, field.key, settingsMap);
          return (
            <div key={field.key}>
              <label className="block text-[10px] text-slate-500 mb-1 font-medium uppercase tracking-wider">
                {field.label}
              </label>
              {renderField(field, config[field.key], handleChange)}
              {hint && !config[field.key] && (
                <p className="text-[10px] text-cyan-500/70 mt-0.5 flex items-center gap-1">
                  <span className="w-1 h-1 rounded-full bg-cyan-400 inline-block" />
                  {hint}
                </p>
              )}
            </div>
          );
        })}

        {fields.length === 0 && (
          <p className="text-xs text-slate-600 py-4 text-center">No configuration options.</p>
        )}
      </div>

      {/* Execution output */}
      {data.executionOutput && (
        <div className="border-t border-slate-800/60 p-3">
          <h4 className="text-[10px] font-semibold text-slate-500 mb-1.5 uppercase tracking-wider">Output</h4>
          <pre className="text-[11px] text-slate-300 bg-slate-800/50 rounded-md p-2 max-h-36 overflow-auto whitespace-pre-wrap break-words font-mono dark-scroll">
            {JSON.stringify(data.executionOutput, null, 2)}
          </pre>
        </div>
      )}

      {/* Delete */}
      <div className="border-t border-slate-800/60 p-3">
        <button
          onClick={() => deleteNode(node.id)}
          className="w-full flex items-center justify-center gap-2 px-3 py-2 rounded-md bg-red-500/8 hover:bg-red-500/15 text-red-400 text-xs font-medium transition-colors border border-red-500/20"
        >
          <Trash2 size={13} />
          Delete Node
        </button>
      </div>
    </aside>
  );
}

function renderField(field: FieldDefinition, value: any, onChange: (key: string, val: any) => void) {
  const inputClass =
    'w-full bg-slate-800/50 text-slate-200 text-xs px-3 py-1.5 rounded-md border border-slate-700/50 outline-none focus:border-indigo-500/60 focus:ring-1 focus:ring-indigo-500/20 placeholder:text-slate-600 transition-colors';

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
          rows={3}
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
            className="flex-1 accent-indigo-500"
          />
          <span className="text-[11px] text-slate-400 w-10 text-right font-mono">
            {value ?? field.default ?? 0}
          </span>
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
            <div className="flex items-center gap-2 px-2 py-1.5 bg-emerald-500/10 border border-emerald-500/20 rounded-md text-[11px] text-emerald-400">
              <FileText size={11} />
              <span className="truncate flex-1">{displayName}</span>
              <button
                type="button"
                onClick={() => {
                  onChange(field.key, null);
                  onChange('source', '');
                }}
                className="text-emerald-500/60 hover:text-red-400"
              >
                <X size={11} />
              </button>
            </div>
          )}
          <label className="flex items-center justify-center gap-2 px-3 py-2 rounded-md border border-dashed border-slate-700/60 hover:border-indigo-500/40 cursor-pointer text-[11px] text-slate-500 hover:text-indigo-400 transition-colors">
            <Upload size={13} />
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
        <div className="space-y-1">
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
                className="text-slate-600 hover:text-red-400 text-sm px-1 transition-colors"
              >
                &times;
              </button>
            </div>
          ))}
          <button
            type="button"
            onClick={() => onChange(field.key, [...items, ''])}
            className="text-[10px] text-indigo-400 hover:text-indigo-300 font-medium transition-colors"
          >
            + Add item
          </button>
        </div>
      );
    }

    case 'json': {
      const strVal = typeof value === 'string' ? value : JSON.stringify(value ?? '', null, 2);
      let isValidJson = true;
      try { if (strVal.trim()) JSON.parse(strVal); } catch { isValidJson = false; }
      return (
        <textarea
          value={strVal}
          onChange={(e) => onChange(field.key, e.target.value)}
          rows={5}
          placeholder={field.placeholder}
          className={inputClass + ' resize-y font-mono text-[11px] ' + (strVal.trim() && !isValidJson ? '!border-red-500/60' : '')}
        />
      );
    }

    case 'code':
      return (
        <textarea
          value={value ?? field.default ?? ''}
          onChange={(e) => onChange(field.key, e.target.value)}
          rows={8}
          placeholder={field.placeholder ?? 'def run(input: str) -> str:\n    return input'}
          className={inputClass + ' resize-y font-mono text-[11px] leading-relaxed'}
          spellCheck={false}
        />
      );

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
