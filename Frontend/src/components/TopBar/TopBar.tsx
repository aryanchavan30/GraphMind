import { useState } from 'react';
import { Play, Square, Save, Loader2, ShieldCheck, Code } from 'lucide-react';
import { useWorkflowStore } from '../../hooks/useWorkflow';

interface Props {
  onSave: () => void;
  onRun: (input: string) => void;
  onCancel: () => void;
  onValidate: () => void;
  onExport?: () => void;
}

export default function TopBar({ onSave, onRun, onCancel, onValidate, onExport }: Props) {
  const { workflowName, setWorkflowName, isExecuting, workflowId } = useWorkflowStore();
  const [inputText, setInputText] = useState('');
  const [showInput, setShowInput] = useState(false);

  const handleRun = () => {
    if (!workflowId) return;
    if (showInput) {
      onRun(inputText);
      setShowInput(false);
    } else {
      setShowInput(true);
    }
  };

  return (
    <header className="h-14 bg-white border-b border-gray-200 flex items-center px-4 gap-3 shadow-sm">
      <input
        type="text"
        value={workflowName}
        onChange={(e) => setWorkflowName(e.target.value)}
        className="bg-transparent text-gray-800 font-semibold text-sm border-none outline-none w-48 hover:bg-gray-100 px-2 py-1 rounded"
      />

      <div className="flex-1" />

      {showInput && (
        <input
          type="text"
          value={inputText}
          onChange={(e) => setInputText(e.target.value)}
          placeholder="Enter input text..."
          className="bg-gray-50 text-gray-800 text-sm px-3 py-1.5 rounded-lg border border-gray-300 outline-none focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500 w-64"
          onKeyDown={(e) => e.key === 'Enter' && handleRun()}
          autoFocus
        />
      )}

      <button
        onClick={onValidate}
        className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-gray-300 hover:bg-gray-100 text-gray-700 text-sm"
        disabled={!workflowId}
      >
        <ShieldCheck size={14} />
        Validate
      </button>

      <button
        onClick={onExport}
        className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-gray-300 hover:bg-gray-100 text-gray-700 text-sm"
        disabled={!workflowId}
      >
        <Code size={14} />
        Export
      </button>

      <button onClick={onSave} className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-gray-300 hover:bg-gray-100 text-gray-700 text-sm" disabled={!workflowId}>
        <Save size={14} />
        Save
      </button>

      {isExecuting ? (
        <button onClick={onCancel} className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-red-600 hover:bg-red-500 text-white text-sm">
          <Square size={14} />
          Stop
        </button>
      ) : (
        <button onClick={handleRun} className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white text-sm" disabled={!workflowId}>
          {isExecuting ? <Loader2 size={14} className="animate-spin" /> : <Play size={14} />}
          Run
        </button>
      )}
    </header>
  );
}
