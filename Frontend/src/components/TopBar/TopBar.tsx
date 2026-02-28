import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Play, Square, Save, Loader2, ShieldCheck, Code,
  Zap, ChevronLeft, Terminal, Settings,
} from 'lucide-react';
import { useWorkflowStore } from '../../hooks/useWorkflow';

interface Props {
  onSave: () => void;
  onRun: (input: string, recursionLimit?: number) => void;
  onCancel: () => void;
  onValidate: () => void;
  onExport?: () => void;
}

export default function TopBar({ onSave, onRun, onCancel, onValidate, onExport }: Props) {
  const navigate = useNavigate();
  const { workflowName, setWorkflowName, isExecuting, workflowId } = useWorkflowStore();
  const [inputText, setInputText] = useState('');
  const [showInput, setShowInput] = useState(false);
  const [showSettings, setShowSettings] = useState(false);
  const [recursionLimit, setRecursionLimit] = useState(25);

  const handleRun = () => {
    if (!workflowId) return;
    if (showInput) {
      onRun(inputText, recursionLimit);
      setShowInput(false);
    } else {
      setShowInput(true);
    }
  };

  return (
    <header className="h-12 bg-[#0c0f18]/90 border-b border-slate-800/60 flex items-center px-3 gap-2 backdrop-blur-sm z-20 shrink-0">
      {/* Logo + Back */}
      <button
        onClick={() => navigate('/dashboard')}
        className="flex items-center gap-1.5 text-slate-400 hover:text-white transition-colors mr-1 shrink-0"
      >
        <ChevronLeft size={16} />
        <div className="w-6 h-6 rounded-md bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center">
          <Zap size={11} className="text-white" />
        </div>
      </button>

      {/* Divider */}
      <div className="w-px h-5 bg-slate-800 mx-1" />

      {/* Workflow name */}
      <input
        type="text"
        value={workflowName}
        onChange={(e) => setWorkflowName(e.target.value)}
        className="bg-transparent text-slate-200 font-medium text-sm border-none outline-none w-44 hover:bg-slate-800/50 px-2 py-1 rounded transition-colors truncate"
      />

      <div className="flex-1" />

      {/* Run input */}
      {showInput && (
        <div className="flex items-center gap-1.5 bg-slate-800/60 border border-slate-700/50 rounded-lg px-2 py-0.5">
          <Terminal size={13} className="text-slate-500 shrink-0" />
          <input
            type="text"
            value={inputText}
            onChange={(e) => setInputText(e.target.value)}
            placeholder="Enter input text..."
            className="bg-transparent text-slate-200 text-sm px-1 py-1 outline-none w-56 placeholder:text-slate-600"
            onKeyDown={(e) => e.key === 'Enter' && handleRun()}
            autoFocus
          />
        </div>
      )}

      {/* Action buttons */}
      <button
        onClick={onValidate}
        className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-md text-slate-400 hover:text-slate-200 hover:bg-slate-800/50 text-xs transition-colors"
        disabled={!workflowId}
        title="Validate"
      >
        <ShieldCheck size={14} />
        <span className="hidden lg:inline">Validate</span>
      </button>

      <button
        onClick={onExport}
        className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-md text-slate-400 hover:text-slate-200 hover:bg-slate-800/50 text-xs transition-colors"
        disabled={!workflowId}
        title="Export"
      >
        <Code size={14} />
        <span className="hidden lg:inline">Export</span>
      </button>

      <button
        onClick={onSave}
        className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-md text-slate-400 hover:text-slate-200 hover:bg-slate-800/50 text-xs transition-colors"
        disabled={!workflowId}
        title="Save"
      >
        <Save size={14} />
        <span className="hidden lg:inline">Save</span>
      </button>

      {/* Workflow Settings */}
      <div className="relative">
        <button
          onClick={() => setShowSettings(!showSettings)}
          className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-md text-slate-400 hover:text-slate-200 hover:bg-slate-800/50 text-xs transition-colors"
          title="Workflow Settings"
        >
          <Settings size={14} />
          <span className="hidden lg:inline">Settings</span>
        </button>
        {showSettings && (
          <div className="absolute right-0 top-full mt-1 w-64 bg-[#0f1320] border border-slate-800/60 rounded-lg shadow-xl z-50 p-3 space-y-3">
            <div>
              <label className="block text-[10px] text-slate-500 mb-1 font-medium uppercase tracking-wider">
                Recursion Limit
              </label>
              <div className="flex items-center gap-2">
                <input
                  type="range"
                  min={1}
                  max={100}
                  value={recursionLimit}
                  onChange={(e) => setRecursionLimit(parseInt(e.target.value))}
                  className="flex-1 accent-indigo-500"
                />
                <span className="text-[11px] text-slate-400 w-8 text-right font-mono">{recursionLimit}</span>
              </div>
              <p className="text-[9px] text-slate-600 mt-1">Max iterations for cyclic workflows</p>
            </div>
          </div>
        )}
      </div>

      {/* Divider */}
      <div className="w-px h-5 bg-slate-800 mx-0.5" />

      {/* Run / Stop */}
      {isExecuting ? (
        <button
          onClick={onCancel}
          className="flex items-center gap-1.5 px-3.5 py-1.5 rounded-md bg-red-500/15 border border-red-500/30 hover:bg-red-500/25 text-red-400 text-xs font-medium transition-colors"
        >
          <Square size={13} />
          Stop
        </button>
      ) : (
        <button
          onClick={handleRun}
          className="flex items-center gap-1.5 px-3.5 py-1.5 rounded-md bg-emerald-500/15 border border-emerald-500/30 hover:bg-emerald-500/25 text-emerald-400 text-xs font-medium transition-colors"
          disabled={!workflowId}
        >
          {isExecuting ? <Loader2 size={13} className="animate-spin" /> : <Play size={13} />}
          Run
        </button>
      )}
    </header>
  );
}
