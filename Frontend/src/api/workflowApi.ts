import axios from 'axios';
import type { Workflow } from '../types/workflow';
import type { NodeTypeDefinition } from '../types/nodes';
import { useAuthStore } from '../hooks/useAuth';

const api = axios.create({ baseURL: '/api' });

// ── Auth interceptor: attach access token + auto-refresh on 401 ──

api.interceptors.request.use(async (config) => {
  const token = await useAuthStore.getState().getAccessToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config;
    // If 401 and we haven't already retried, try refreshing the token
    if (error.response?.status === 401 && !original._retry) {
      original._retry = true;
      const newToken = await useAuthStore.getState().getAccessToken();
      if (newToken) {
        original.headers.Authorization = `Bearer ${newToken}`;
        return api(original);
      }
      // Token refresh failed — sign out
      useAuthStore.getState().signOut();
    }
    return Promise.reject(error);
  },
);

// ── API functions ──

export async function fetchNodes(): Promise<NodeTypeDefinition[]> {
  const { data } = await api.get('/nodes');
  return data;
}

export async function fetchWorkflows(): Promise<Workflow[]> {
  const { data } = await api.get('/workflows');
  return data;
}

export async function fetchWorkflow(id: string): Promise<Workflow> {
  const { data } = await api.get(`/workflows/${id}`);
  return data;
}

export async function createWorkflow(name: string, description?: string): Promise<Workflow> {
  const { data } = await api.post('/workflows', { name, description, graph_data: { nodes: [], edges: [] } });
  return data;
}

export async function updateWorkflow(id: string, payload: { name?: string; description?: string; graph_data?: any }): Promise<Workflow> {
  const { data } = await api.put(`/workflows/${id}`, payload);
  return data;
}

export async function deleteWorkflow(id: string): Promise<void> {
  await api.delete(`/workflows/${id}`);
}

export async function validateWorkflow(nodes: any[], edges: any[]): Promise<{ valid: boolean; errors: string[] }> {
  const { data } = await api.post('/validate', { nodes, edges });
  return data;
}

export async function exportWorkflowCode(graphData: any): Promise<{ code: string; filename: string }> {
  const { data } = await api.post('/export', { graph_data: graphData });
  return data;
}

export async function fetchTemplates(): Promise<{ id: string; name: string; description: string }[]> {
  const { data } = await api.get('/templates');
  return data;
}

export async function loadTemplate(templateId: string): Promise<any> {
  const { data } = await api.get(`/templates/${templateId}`);
  return data;
}

export async function fetchSettings(): Promise<{ settings: Record<string, string> }> {
  const { data } = await api.get('/settings');
  return data;
}

export async function updateSettings(settings: Record<string, string>): Promise<void> {
  await api.put('/settings', { settings });
}

export async function uploadFile(file: File): Promise<{ file_id: string; filename: string; path: string }> {
  const formData = new FormData();
  formData.append('file', file);
  const { data } = await api.post('/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return data;
}
