import { create } from 'zustand';
import {
  type Node,
  type Edge,
  type OnNodesChange,
  type OnEdgesChange,
  type OnConnect,
  applyNodeChanges,
  applyEdgeChanges,
  addEdge,
} from '@xyflow/react';
import type { NodeData, NodeTypeDefinition } from '../types/nodes';

interface WorkflowState {
  // Workflow metadata
  workflowId: string | null;
  workflowName: string;

  // ReactFlow state
  nodes: Node<NodeData>[];
  edges: Edge[];

  // Node type definitions from backend
  nodeTypes: NodeTypeDefinition[];

  // Selected node for config panel
  selectedNodeId: string | null;

  // Execution state
  isExecuting: boolean;
  executionOutput: Record<string, any> | null;
  streamingTokens: Record<string, string>;

  // Actions
  setWorkflow: (id: string, name: string, nodes: Node<NodeData>[], edges: Edge[]) => void;
  setWorkflowName: (name: string) => void;
  setNodeTypes: (types: NodeTypeDefinition[]) => void;
  onNodesChange: OnNodesChange;
  onEdgesChange: OnEdgesChange;
  onConnect: OnConnect;
  addNode: (node: Node<NodeData>) => void;
  setSelectedNodeId: (id: string | null) => void;
  deleteNode: (nodeId: string) => void;
  updateNodeConfig: (nodeId: string, config: Record<string, any>) => void;
  setNodeExecutionStatus: (nodeId: string, status: NodeData['executionStatus'], output?: Record<string, any>) => void;
  resetExecutionState: () => void;
  setIsExecuting: (v: boolean) => void;
  setExecutionOutput: (output: Record<string, any> | null) => void;
  appendToken: (nodeId: string, token: string) => void;
}

export const useWorkflowStore = create<WorkflowState>((set, get) => ({
  workflowId: null,
  workflowName: 'Untitled Workflow',
  nodes: [],
  edges: [],
  nodeTypes: [],
  selectedNodeId: null,
  isExecuting: false,
  executionOutput: null,
  streamingTokens: {},

  setWorkflow: (id, name, nodes, edges) => set({ workflowId: id, workflowName: name, nodes, edges }),
  setWorkflowName: (name) => set({ workflowName: name }),
  setNodeTypes: (types) => set({ nodeTypes: types }),

  onNodesChange: (changes) => set({ nodes: applyNodeChanges(changes, get().nodes) as Node<NodeData>[] }),
  onEdgesChange: (changes) => set({ edges: applyEdgeChanges(changes, get().edges) }),
  onConnect: (connection) => set({ edges: addEdge(connection, get().edges) }),

  addNode: (node) => set({ nodes: [...get().nodes, node] }),

  deleteNode: (nodeId) =>
    set({
      nodes: get().nodes.filter((n) => n.id !== nodeId),
      edges: get().edges.filter((e) => e.source !== nodeId && e.target !== nodeId),
      selectedNodeId: get().selectedNodeId === nodeId ? null : get().selectedNodeId,
    }),

  setSelectedNodeId: (id) => set({ selectedNodeId: id }),

  updateNodeConfig: (nodeId, config) =>
    set({
      nodes: get().nodes.map((n) =>
        n.id === nodeId ? { ...n, data: { ...n.data, config: { ...n.data.config, ...config } } } : n,
      ),
    }),

  setNodeExecutionStatus: (nodeId, status, output) =>
    set({
      nodes: get().nodes.map((n) =>
        n.id === nodeId
          ? { ...n, data: { ...n.data, executionStatus: status, executionOutput: output ?? n.data.executionOutput } }
          : n,
      ),
    }),

  resetExecutionState: () =>
    set({
      nodes: get().nodes.map((n) => ({
        ...n,
        data: { ...n.data, executionStatus: 'idle', executionOutput: undefined },
      })),
      executionOutput: null,
      streamingTokens: {},
    }),

  setIsExecuting: (v) => set({ isExecuting: v }),
  setExecutionOutput: (output) => set({ executionOutput: output }),
  appendToken: (nodeId, token) =>
    set({
      streamingTokens: {
        ...get().streamingTokens,
        [nodeId]: (get().streamingTokens[nodeId] ?? '') + token,
      },
    }),
}));
