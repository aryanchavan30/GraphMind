export interface Workflow {
  id: string;
  name: string;
  description: string | null;
  graph_data: {
    nodes: any[];
    edges: any[];
    viewport?: { x: number; y: number; zoom: number };
  };
  created_at: string;
  updated_at: string;
}

export interface WorkflowExecution {
  id: string;
  workflow_id: string;
  status: 'pending' | 'running' | 'success' | 'error';
  input_data: Record<string, any> | null;
  output_data: Record<string, any> | null;
  error_message: string | null;
  started_at: string | null;
  completed_at: string | null;
}

export interface WsMessage {
  type: 'node_start' | 'node_complete' | 'node_error' | 'execution_complete' | 'execution_error' | 'error' | 'token';
  node_id?: string;
  output?: Record<string, any>;
  error?: string;
  token?: string;
}
