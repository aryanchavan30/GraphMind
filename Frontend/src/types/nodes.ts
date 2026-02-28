export interface PortDefinition {
  id: string;
  label: string;
}

export interface FieldDefinition {
  key: string;
  label: string;
  type: 'text' | 'textarea' | 'select' | 'range' | 'number' | 'file' | 'dynamic_list' | 'json' | 'code';
  default?: any;
  options?: string[];
  min?: number;
  max?: number;
  step?: number;
  accept?: string;
  placeholder?: string;
}

export interface NodeTypeDefinition {
  node_type: string;
  category: string;
  display_name: string;
  description: string;
  fields: FieldDefinition[];
  input_ports: PortDefinition[];
  output_ports: PortDefinition[];
}

export interface NodeData extends Record<string, unknown> {
  node_type: string;
  label: string;
  category: string;
  config: Record<string, any>;
  fields: FieldDefinition[];
  input_ports: PortDefinition[];
  output_ports: PortDefinition[];
  executionStatus?: 'idle' | 'running' | 'success' | 'error';
  executionOutput?: Record<string, any>;
}

export const CATEGORY_COLORS: Record<string, string> = {
  models: '#3b82f6',
  agents: '#8b5cf6',
  io: '#22c55e',
  tools: '#f97316',
  memory: '#ec4899',
  custom: '#6b7280',
  rag: '#10b981',
  classifiers: '#a855f7',
};

export const CATEGORY_BG: Record<string, string> = {
  models: 'bg-blue-500/20 border-blue-500/50',
  agents: 'bg-purple-500/20 border-purple-500/50',
  io: 'bg-green-500/20 border-green-500/50',
  tools: 'bg-orange-500/20 border-orange-500/50',
  memory: 'bg-pink-500/20 border-pink-500/50',
  custom: 'bg-gray-500/20 border-gray-500/50',
  rag: 'bg-emerald-500/20 border-emerald-500/50',
  classifiers: 'bg-violet-500/20 border-violet-500/50',
};
