import { useEffect, useState } from 'react';
import { Plus, FolderOpen, Trash2, FileCode, Search } from 'lucide-react';
import NodePanel from './NodePanel';
import { useWorkflowStore } from '../../hooks/useWorkflow';
import { fetchNodes, fetchWorkflows, createWorkflow, deleteWorkflow, fetchTemplates, loadTemplate } from '../../api/workflowApi';
import type { Workflow } from '../../types/workflow';

interface Props {
  onLoadWorkflow: (wf: Workflow) => void;
}

export default function Sidebar({ onLoadWorkflow }: Props) {
  const { nodeTypes, setNodeTypes } = useWorkflowStore();
  const [workflows, setWorkflows] = useState<Workflow[]>([]);
  const [templates, setTemplates] = useState<{ id: string; name: string; description: string }[]>([]);
  const [tab, setTab] = useState<'nodes' | 'workflows' | 'templates'>('nodes');
  const [search, setSearch] = useState('');

  useEffect(() => {
    fetchNodes().then(setNodeTypes).catch(console.error);
    fetchWorkflows().then(setWorkflows).catch(console.error);
    fetchTemplates().then(setTemplates).catch(console.error);
  }, [setNodeTypes]);

  const { workflowId, setWorkflow } = useWorkflowStore();

  const handleNew = async () => {
    const wf = await createWorkflow('Untitled Workflow');
    setWorkflows((prev) => [wf, ...prev]);
    onLoadWorkflow(wf);
  };

  const handleLoadTemplate = async (templateId: string) => {
    try {
      const tpl = await loadTemplate(templateId);
      const wf = await createWorkflow(tpl.name);
      wf.graph_data = tpl.graph_data;
      setWorkflows((prev) => [wf, ...prev]);
      onLoadWorkflow(wf);
    } catch (e) {
      console.error('Failed to load template:', e);
    }
  };

  const handleDelete = async (e: React.MouseEvent, wfId: string) => {
    e.stopPropagation();
    if (!confirm('Delete this workflow?')) return;
    await deleteWorkflow(wfId);
    setWorkflows((prev) => prev.filter((w) => w.id !== wfId));
    if (workflowId === wfId) {
      setWorkflow('', 'Untitled Workflow', [], []);
    }
  };

  const filteredNodes = search
    ? nodeTypes.filter((nt) => nt.display_name.toLowerCase().includes(search.toLowerCase()))
    : nodeTypes;

  return (
    <aside className="w-60 h-full bg-[#0c0f18] border-r border-slate-800/60 flex flex-col shrink-0">
      {/* Search */}
      <div className="px-3 pt-3 pb-2">
        <div className="relative">
          <Search size={13} className="absolute left-2.5 top-1/2 -translate-y-1/2 text-slate-600" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search nodes..."
            className="w-full pl-8 pr-3 py-1.5 bg-slate-800/40 border border-slate-700/40 rounded-md text-xs text-slate-300 placeholder:text-slate-600 outline-none focus:border-indigo-500/50 transition-colors"
          />
        </div>
      </div>

      {/* Tabs */}
      <div className="flex border-b border-slate-800/60 px-2">
        {(['nodes', 'workflows', 'templates'] as const).map((t) => (
          <button
            key={t}
            onClick={() => setTab(t)}
            className={`flex-1 text-[10px] py-2 font-medium uppercase tracking-wider transition-colors ${
              tab === t
                ? 'text-indigo-400 border-b-2 border-indigo-500'
                : 'text-slate-500 hover:text-slate-300'
            }`}
          >
            {t}
          </button>
        ))}
      </div>

      {/* Content */}
      <div className="flex-1 overflow-y-auto p-2 dark-scroll">
        {tab === 'nodes' ? (
          <NodePanel nodeTypes={search ? filteredNodes : nodeTypes} />
        ) : tab === 'templates' ? (
          <div className="space-y-1.5">
            {templates.map((tpl) => (
              <div
                key={tpl.id}
                className="flex items-start gap-2 px-2.5 py-2 rounded-lg hover:bg-slate-800/50 text-xs text-slate-300 cursor-pointer border border-slate-800/40 hover:border-slate-700/60 transition-colors"
                onClick={() => handleLoadTemplate(tpl.id)}
              >
                <FileCode size={14} className="text-indigo-400 shrink-0 mt-0.5" />
                <div>
                  <div className="font-medium text-slate-200">{tpl.name}</div>
                  <div className="text-[10px] text-slate-500 mt-0.5">{tpl.description}</div>
                </div>
              </div>
            ))}
            {templates.length === 0 && (
              <p className="text-[11px] text-slate-600 text-center py-6">No templates available</p>
            )}
          </div>
        ) : (
          <div className="space-y-1.5">
            <button
              onClick={handleNew}
              className="w-full flex items-center gap-2 px-2.5 py-2 rounded-lg bg-indigo-500/10 border border-indigo-500/20 hover:bg-indigo-500/20 text-indigo-400 text-xs font-medium transition-colors"
            >
              <Plus size={14} />
              New Workflow
            </button>
            {workflows.map((wf) => (
              <div
                key={wf.id}
                className={`flex items-center gap-2 px-2.5 py-2 rounded-lg hover:bg-slate-800/50 text-xs group cursor-pointer transition-colors ${
                  workflowId === wf.id
                    ? 'bg-indigo-500/10 text-indigo-300 border border-indigo-500/20'
                    : 'text-slate-400 border border-transparent'
                }`}
                onClick={() => onLoadWorkflow(wf)}
              >
                <FolderOpen size={13} className="text-slate-500 shrink-0" />
                <span className="truncate flex-1">{wf.name}</span>
                <button
                  onClick={(e) => handleDelete(e, wf.id)}
                  className="opacity-0 group-hover:opacity-100 text-slate-600 hover:text-red-400 shrink-0 transition-all"
                >
                  <Trash2 size={12} />
                </button>
              </div>
            ))}
          </div>
        )}
      </div>
    </aside>
  );
}
