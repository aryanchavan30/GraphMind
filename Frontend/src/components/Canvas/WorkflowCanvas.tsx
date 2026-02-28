import { useCallback, useRef, useMemo, useState } from 'react';
import {
  ReactFlow,
  Background,
  Controls,
  MiniMap,
  BackgroundVariant,
  MarkerType,
} from '@xyflow/react';
import '@xyflow/react/dist/style.css';
import { useWorkflowStore } from '../../hooks/useWorkflow';
import type { NodeData, NodeTypeDefinition } from '../../types/nodes';
import InputNode from '../Nodes/InputNode';
import OutputNode from '../Nodes/OutputNode';
import ModelNode from '../Nodes/ModelNode';
import AgentNode from '../Nodes/AgentNode';
import MemoryNode from '../Nodes/MemoryNode';
import ToolNode from '../Nodes/ToolNode';
import CustomNode from '../Nodes/CustomNode';
import RAGNode from '../Nodes/RAGNode';
import ClassifierNode from '../Nodes/ClassifierNode';
import ContextMenu from './ContextMenu';

const NODE_TYPE_TO_COMPONENT: Record<string, string> = {
  input: 'inputNode',
  output: 'outputNode',
  chat_openai: 'modelNode',
  chat_groq: 'modelNode',
  chat_ollama: 'modelNode',
  structured_output: 'modelNode',
  react_agent: 'agentNode',
  agent_router: 'classifierNode',
  memory_short_term: 'memoryNode',
  memory_long_term: 'memoryNode',
  tool_web_search: 'toolNode',
  tool_custom: 'toolNode',
  tool_mcp: 'toolNode',
  postgres_query: 'customNode',
  mysql_query: 'customNode',
  guardrails: 'classifierNode',
  doc_loader: 'ragNode',
  text_splitter: 'ragNode',
  embeddings: 'ragNode',
  vector_store: 'ragNode',
  retriever: 'ragNode',
  rag_chain: 'ragNode',
  intent_classifier: 'classifierNode',
  custom_recipe: 'customNode',
};

interface ContextMenuState {
  x: number;
  y: number;
  type: 'node' | 'edge';
  id: string;
}

let nodeIdCounter = 0;

export default function WorkflowCanvas() {
  const rfInstance = useRef<any>(null);
  const [contextMenu, setContextMenu] = useState<ContextMenuState | null>(null);

  const nodeComponentTypes = useMemo(
    () => ({
      inputNode: InputNode,
      outputNode: OutputNode,
      modelNode: ModelNode,
      agentNode: AgentNode,
      memoryNode: MemoryNode,
      toolNode: ToolNode,
      customNode: CustomNode,
      ragNode: RAGNode,
      classifierNode: ClassifierNode,
    }),
    [],
  );
  const { nodes, edges, onNodesChange, onEdgesChange, onConnect, addNode, setSelectedNodeId, deleteNode } = useWorkflowStore();

  const onDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.dataTransfer.dropEffect = 'move';
  }, []);

  const onDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      const raw = e.dataTransfer.getData('application/reactflow-node');
      if (!raw) return;

      const ntDef: NodeTypeDefinition = JSON.parse(raw);
      const position = rfInstance.current?.screenToFlowPosition({ x: e.clientX, y: e.clientY }) ?? { x: 100, y: 100 };

      const newNode = {
        id: `${ntDef.node_type}_${++nodeIdCounter}`,
        type: NODE_TYPE_TO_COMPONENT[ntDef.node_type] ?? 'customNode',
        position,
        data: {
          node_type: ntDef.node_type,
          label: ntDef.display_name,
          category: ntDef.category,
          config: getDefaultConfig(ntDef.fields),
          fields: ntDef.fields,
          input_ports: ntDef.input_ports,
          output_ports: ntDef.output_ports,
          executionStatus: 'idle',
        } satisfies NodeData,
      };

      addNode(newNode as any);
    },
    [addNode],
  );

  const onNodeClick = useCallback((_: React.MouseEvent, node: any) => {
    setSelectedNodeId(node.id);
  }, [setSelectedNodeId]);

  const onPaneClick = useCallback(() => {
    setSelectedNodeId(null);
    setContextMenu(null);
  }, [setSelectedNodeId]);

  const onNodeContextMenu = useCallback((e: React.MouseEvent, node: any) => {
    e.preventDefault();
    setContextMenu({ x: e.clientX, y: e.clientY, type: 'node', id: node.id });
  }, []);

  const onEdgeContextMenu = useCallback((e: React.MouseEvent, edge: any) => {
    e.preventDefault();
    setContextMenu({ x: e.clientX, y: e.clientY, type: 'edge', id: edge.id });
  }, []);

  const handleContextDelete = useCallback(() => {
    if (!contextMenu) return;
    if (contextMenu.type === 'node') {
      deleteNode(contextMenu.id);
    } else {
      const store = useWorkflowStore.getState();
      useWorkflowStore.setState({
        edges: store.edges.filter((e) => e.id !== contextMenu.id),
      });
    }
    setContextMenu(null);
  }, [contextMenu, deleteNode]);

  const handleContextDisconnect = useCallback(() => {
    if (!contextMenu || contextMenu.type !== 'node') return;
    const store = useWorkflowStore.getState();
    useWorkflowStore.setState({
      edges: store.edges.filter((e) => e.source !== contextMenu.id && e.target !== contextMenu.id),
    });
    setContextMenu(null);
  }, [contextMenu]);

  return (
    <div className="flex-1 h-full">
      <ReactFlow
        nodes={nodes}
        edges={edges}
        onNodesChange={onNodesChange}
        onEdgesChange={onEdgesChange}
        onConnect={onConnect}
        onInit={(instance) => { rfInstance.current = instance; }}
        onDrop={onDrop}
        onDragOver={onDragOver}
        onNodeClick={onNodeClick}
        onPaneClick={onPaneClick}
        onNodeContextMenu={onNodeContextMenu}
        onEdgeContextMenu={onEdgeContextMenu}
        nodeTypes={nodeComponentTypes}
        deleteKeyCode={['Backspace', 'Delete']}
        fitView
        className="!bg-[#0a0d14]"
        defaultEdgeOptions={{
          animated: true,
          style: { stroke: '#6366f1', strokeWidth: 2 },
          markerEnd: { type: MarkerType.ArrowClosed, color: '#6366f1', width: 20, height: 20 },
        }}
      >
        <Background variant={BackgroundVariant.Dots} gap={24} size={1} color="#1e293b" />
        <Controls
          className="!bg-slate-900/90 !border-slate-700/50 !rounded-lg !shadow-xl"
          style={{
            button: { backgroundColor: '#0f172a', borderColor: '#334155', color: '#94a3b8' },
          } as any}
        />
        <MiniMap
          className="!bg-slate-900/80 !border-slate-700/50 !rounded-lg"
          nodeColor="#6366f1"
          maskColor="rgba(0,0,0,0.4)"
        />
      </ReactFlow>

      {contextMenu && (
        <ContextMenu
          x={contextMenu.x}
          y={contextMenu.y}
          type={contextMenu.type}
          onDelete={handleContextDelete}
          onDisconnect={contextMenu.type === 'node' ? handleContextDisconnect : undefined}
          onClose={() => setContextMenu(null)}
        />
      )}
    </div>
  );
}

function getDefaultConfig(fields: any[]): Record<string, any> {
  const config: Record<string, any> = {};
  for (const f of fields ?? []) {
    if (f.default !== undefined) {
      config[f.key] = f.default;
    }
  }
  return config;
}
