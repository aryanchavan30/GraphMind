import { useEffect, useState } from 'react';
import { Plus, FolderOpen, LayoutGrid, Trash2, FileCode } from 'lucide-react';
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

  return (
    <aside className="w-64 h-full bg-white border-r border-gray-200 flex flex-col">
      <div className="px-4 py-3 border-b border-gray-200 flex items-center gap-2">
        <LayoutGrid size={20} className="text-indigo-600" />
        <span className="font-bold text-sm text-gray-800">Workflow Builder</span>
      </div>

      <div className="flex border-b border-gray-200">
        <button
          onClick={() => setTab('nodes')}
          className={`flex-1 text-xs py-2 font-medium ${tab === 'nodes' ? 'text-indigo-600 border-b-2 border-indigo-600' : 'text-gray-500 hover:text-gray-700'}`}
        >
          Nodes
        </button>
        <button
          onClick={() => setTab('workflows')}
          className={`flex-1 text-xs py-2 font-medium ${tab === 'workflows' ? 'text-indigo-600 border-b-2 border-indigo-600' : 'text-gray-500 hover:text-gray-700'}`}
        >
          Workflows
        </button>
        <button
          onClick={() => setTab('templates')}
          className={`flex-1 text-xs py-2 font-medium ${tab === 'templates' ? 'text-indigo-600 border-b-2 border-indigo-600' : 'text-gray-500 hover:text-gray-700'}`}
        >
          Templates
        </button>
      </div>

      <div className="flex-1 overflow-y-auto p-2">
        {tab === 'nodes' ? (
          <NodePanel nodeTypes={nodeTypes} />
        ) : tab === 'templates' ? (
          <div className="space-y-2">
            {templates.map((tpl) => (
              <div
                key={tpl.id}
                className="flex items-start gap-2 px-3 py-2 rounded-lg hover:bg-gray-100 text-sm text-gray-700 cursor-pointer border border-gray-200"
                onClick={() => handleLoadTemplate(tpl.id)}
              >
                <FileCode size={16} className="text-indigo-500 shrink-0 mt-0.5" />
                <div>
                  <div className="font-medium">{tpl.name}</div>
                  <div className="text-xs text-gray-500">{tpl.description}</div>
                </div>
              </div>
            ))}
            {templates.length === 0 && (
              <p className="text-sm text-gray-400 text-center py-4">No templates available</p>
            )}
          </div>
        ) : (
          <div className="space-y-2">
            <button onClick={handleNew} className="w-full flex items-center gap-2 px-3 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-medium">
              <Plus size={16} />
              New Workflow
            </button>
            {workflows.map((wf) => (
              <div
                key={wf.id}
                className={`flex items-center gap-2 px-3 py-2 rounded-lg hover:bg-gray-100 text-sm text-gray-700 group cursor-pointer ${workflowId === wf.id ? 'bg-indigo-50 text-indigo-700' : ''}`}
                onClick={() => onLoadWorkflow(wf)}
              >
                <FolderOpen size={14} className="text-gray-400 shrink-0" />
                <span className="truncate flex-1">{wf.name}</span>
                <button
                  onClick={(e) => handleDelete(e, wf.id)}
                  className="opacity-0 group-hover:opacity-100 text-red-400 hover:text-red-600 shrink-0 transition-opacity"
                >
                  <Trash2 size={14} />
                </button>
              </div>
            ))}
          </div>
        )}
      </div>
    </aside>
  );
}
