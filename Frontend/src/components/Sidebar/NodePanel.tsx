import { useState } from 'react';
import { ChevronDown, ChevronRight, FileInput, Brain, Bot, HardDrive, Wrench, Database, Library, GitBranch } from 'lucide-react';
import type { NodeTypeDefinition } from '../../types/nodes';
import { CATEGORY_COLORS } from '../../types/nodes';

const CATEGORY_ICONS: Record<string, React.ReactNode> = {
  io: <FileInput size={12} />,
  models: <Brain size={12} />,
  agents: <Bot size={12} />,
  memory: <HardDrive size={12} />,
  tools: <Wrench size={12} />,
  custom: <Database size={12} />,
  rag: <Library size={12} />,
  classifiers: <GitBranch size={12} />,
};

const CATEGORY_LABELS: Record<string, string> = {
  io: 'Input / Output',
  models: 'Models',
  agents: 'Agents',
  memory: 'Memory',
  tools: 'Tools',
  rag: 'RAG Pipeline',
  classifiers: 'Classifiers',
  custom: 'Custom',
};

const CATEGORY_ORDER = ['io', 'models', 'agents', 'rag', 'classifiers', 'tools', 'memory', 'custom'];

interface Props {
  nodeTypes: NodeTypeDefinition[];
}

export default function NodePanel({ nodeTypes }: Props) {
  const [collapsed, setCollapsed] = useState<Record<string, boolean>>({});

  const grouped = nodeTypes.reduce<Record<string, NodeTypeDefinition[]>>((acc, nt) => {
    (acc[nt.category] ??= []).push(nt);
    return acc;
  }, {});

  const onDragStart = (e: React.DragEvent, nodeType: NodeTypeDefinition) => {
    e.dataTransfer.setData('application/reactflow-node', JSON.stringify(nodeType));
    e.dataTransfer.effectAllowed = 'move';
  };

  const sortedCategories = CATEGORY_ORDER.filter((c) => grouped[c]).concat(
    Object.keys(grouped).filter((c) => !CATEGORY_ORDER.includes(c))
  );

  return (
    <div className="space-y-0.5">
      {sortedCategories.map((cat) => {
        const items = grouped[cat];
        if (!items) return null;
        return (
        <div key={cat}>
          <button
            onClick={() => setCollapsed((p) => ({ ...p, [cat]: !p[cat] }))}
            className="flex items-center gap-1.5 w-full text-left px-2 py-1.5 rounded-md hover:bg-slate-800/40 text-[10px] font-semibold uppercase tracking-wider transition-colors"
            style={{ color: CATEGORY_COLORS[cat] ?? '#64748b' }}
          >
            {collapsed[cat] ? <ChevronRight size={12} /> : <ChevronDown size={12} />}
            {CATEGORY_ICONS[cat]}
            {CATEGORY_LABELS[cat] ?? cat}
          </button>
          {!collapsed[cat] && (
            <div className="ml-1 space-y-px">
              {items.map((nt) => (
                <div
                  key={nt.node_type}
                  draggable
                  onDragStart={(e) => onDragStart(e, nt)}
                  className="flex items-center gap-2 px-3 py-1.5 rounded-md cursor-grab hover:bg-slate-800/50 text-xs text-slate-400 hover:text-slate-200 transition-colors active:cursor-grabbing"
                >
                  <span
                    className="w-1.5 h-1.5 rounded-full shrink-0"
                    style={{ backgroundColor: CATEGORY_COLORS[nt.category] }}
                  />
                  {nt.display_name}
                </div>
              ))}
            </div>
          )}
        </div>
        );
      })}
    </div>
  );
}
