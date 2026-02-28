import { create } from 'zustand';
import { fetchSettings, updateSettings } from '../api/workflowApi';

export interface UserSettings {
  openai_api_key: string;
  groq_api_key: string;
  tavily_api_key: string;
  ollama_base_url: string;
  postgres_connection_string: string;
  mysql_host: string;
  mysql_port: string;
  mysql_user: string;
  mysql_password: string;
  mysql_database: string;
  langsmith_api_key: string;
  langsmith_project: string;
}

const EMPTY_SETTINGS: UserSettings = {
  openai_api_key: '',
  groq_api_key: '',
  tavily_api_key: '',
  ollama_base_url: '',
  postgres_connection_string: '',
  mysql_host: '',
  mysql_port: '',
  mysql_user: '',
  mysql_password: '',
  mysql_database: '',
  langsmith_api_key: '',
  langsmith_project: '',
};

// Map of settings keys to node config field keys
export const SETTINGS_TO_NODE_FIELDS: Record<string, { nodeTypes: string[]; fieldKey: string }> = {
  openai_api_key: { nodeTypes: ['chat_openai', 'rag_chain', 'embeddings', 'react_agent', 'structured_output'], fieldKey: 'apiKey' },
  groq_api_key: { nodeTypes: ['chat_groq', 'guardrails', 'intent_classifier', 'agent_router'], fieldKey: 'apiKey' },
  tavily_api_key: { nodeTypes: ['tool_web_search'], fieldKey: 'apiKey' },
  ollama_base_url: { nodeTypes: ['chat_ollama'], fieldKey: 'baseUrl' },
  postgres_connection_string: { nodeTypes: ['postgres_query'], fieldKey: 'connectionString' },
  mysql_host: { nodeTypes: ['mysql_query'], fieldKey: 'host' },
  mysql_port: { nodeTypes: ['mysql_query'], fieldKey: 'port' },
  mysql_user: { nodeTypes: ['mysql_query'], fieldKey: 'user' },
  mysql_password: { nodeTypes: ['mysql_query'], fieldKey: 'password' },
  mysql_database: { nodeTypes: ['mysql_query'], fieldKey: 'database' },
};

interface SettingsState {
  settings: UserSettings;
  loaded: boolean;
  loading: boolean;
  fetchSettings: () => Promise<void>;
  updateSettings: (partial: Partial<UserSettings>) => Promise<void>;
}

export const useSettingsStore = create<SettingsState>((set, get) => ({
  settings: { ...EMPTY_SETTINGS },
  loaded: false,
  loading: false,

  fetchSettings: async () => {
    if (get().loading) return;
    set({ loading: true });
    try {
      const { settings } = await fetchSettings();
      set({
        settings: { ...EMPTY_SETTINGS, ...settings },
        loaded: true,
        loading: false,
      });
    } catch {
      set({ loading: false });
    }
  },

  updateSettings: async (partial) => {
    await updateSettings(partial as Record<string, string>);
    // Re-fetch to get masked values back
    await get().fetchSettings();
  },
}));
