import { useState } from 'react';
import { ChevronDown, ChevronRight, FileInput, Brain, Bot, HardDrive, Wrench, Database, Library, GitBranch } from 'lucide-react';
import type { NodeTypeDefinition } from '../../types/nodes';
import { CATEGORY_COLORS } from '../../types/nodes';

const CATEGORY_ICONS: Record<string, React.ReactNode> = {
  io: <FileInput size={14} />,
  models: <Brain size={14} />,
  agents: <Bot size={14} />,
  memory: <HardDrive size={14} />,
  tools: <Wrench size={14} />,
  custom: <Database size={14} />,
  rag: <Library size={14} />,
  classifiers: <GitBranch size={14} />,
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
    <div className="space-y-1">
      {sortedCategories.map((cat) => {
        const items = grouped[cat];
        if (!items) return null;
        return (
        <div key={cat}>
          <button
            onClick={() => setCollapsed((p) => ({ ...p, [cat]: !p[cat] }))}
            className="flex items-center gap-2 w-full text-left px-2 py-1.5 rounded-lg hover:bg-gray-100 text-xs font-semibold uppercase tracking-wider"
            style={{ color: CATEGORY_COLORS[cat] ?? '#666' }}
          >
            {collapsed[cat] ? <ChevronRight size={14} /> : <ChevronDown size={14} />}
            {CATEGORY_ICONS[cat]}
            {CATEGORY_LABELS[cat] ?? cat}
          </button>
          {!collapsed[cat] && (
            <div className="ml-2 space-y-0.5">
              {items.map((nt) => (
                <div
                  key={nt.node_type}
                  draggable
                  onDragStart={(e) => onDragStart(e, nt)}
                  className="flex items-center gap-2 px-3 py-2 rounded-lg cursor-grab hover:bg-gray-100 text-sm text-gray-700 transition-colors active:cursor-grabbing"
                >
                  <span className="w-2 h-2 rounded-full" style={{ backgroundColor: CATEGORY_COLORS[nt.category] }} />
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
