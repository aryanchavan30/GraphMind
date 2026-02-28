import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useSettingsStore } from '../hooks/useSettings';
import { useAuthStore } from '../hooks/useAuth';
import {
  ArrowLeft, Eye, EyeOff, Save, Key, Server, Database,
  Search as SearchIcon, Zap, Loader2, Check, Activity,
} from 'lucide-react';

interface FieldConfig {
  key: string;
  label: string;
  placeholder: string;
  secret?: boolean;
}

const LLM_FIELDS: FieldConfig[] = [
  { key: 'openai_api_key', label: 'OpenAI API Key', placeholder: 'sk-...', secret: true },
  { key: 'groq_api_key', label: 'Groq API Key', placeholder: 'gsk_...', secret: true },
  { key: 'ollama_base_url', label: 'Ollama Base URL', placeholder: 'http://localhost:11434' },
];

const TOOL_FIELDS: FieldConfig[] = [
  { key: 'tavily_api_key', label: 'Tavily API Key', placeholder: 'tvly-...', secret: true },
];

const PG_FIELDS: FieldConfig[] = [
  { key: 'postgres_connection_string', label: 'Connection String', placeholder: 'postgresql://user:pass@host:5432/db', secret: true },
];

const MYSQL_FIELDS: FieldConfig[] = [
  { key: 'mysql_host', label: 'Host', placeholder: 'localhost' },
  { key: 'mysql_port', label: 'Port', placeholder: '3306' },
  { key: 'mysql_user', label: 'User', placeholder: 'root' },
  { key: 'mysql_password', label: 'Password', placeholder: '', secret: true },
  { key: 'mysql_database', label: 'Database', placeholder: 'my_database' },
];

const OBSERVABILITY_FIELDS: FieldConfig[] = [
  { key: 'langsmith_api_key', label: 'LangSmith API Key', placeholder: 'lsv2_...', secret: true },
  { key: 'langsmith_project', label: 'Project Name', placeholder: 'graphmind' },
];

export default function SettingsPage() {
  const navigate = useNavigate();
  const { user } = useAuthStore();
  const { settings, loaded, loading, fetchSettings, updateSettings } = useSettingsStore();
  const [form, setForm] = useState<Record<string, string>>({});
  const [visibleKeys, setVisibleKeys] = useState<Set<string>>(new Set());
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    fetchSettings();
  }, [fetchSettings]);

  useEffect(() => {
    if (loaded) {
      setForm({ ...(settings as unknown as Record<string, string>) });
    }
  }, [loaded, settings]);

  const toggleVisible = (key: string) => {
    setVisibleKeys((prev) => {
      const next = new Set(prev);
      if (next.has(key)) next.delete(key);
      else next.add(key);
      return next;
    });
  };

  const handleChange = (key: string, value: string) => {
    setForm((prev) => ({ ...prev, [key]: value }));
    setSaved(false);
  };

  const handleSave = async () => {
    setSaving(true);
    try {
      await updateSettings(form);
      setSaved(true);
      setTimeout(() => setSaved(false), 2500);
    } catch (err) {
      console.error('Failed to save settings:', err);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#06080f]">
      {/* Top Nav */}
      <nav className="border-b border-slate-800/60 bg-[#06080f]/80 backdrop-blur-sm sticky top-0 z-30">
        <div className="max-w-4xl mx-auto px-6 py-3.5 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <button
              onClick={() => navigate('/dashboard')}
              className="flex items-center gap-1.5 text-sm text-slate-400 hover:text-white transition-colors"
            >
              <ArrowLeft size={16} />
              Back
            </button>
            <div className="w-px h-5 bg-slate-800" />
            <div className="flex items-center gap-2">
              <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-cyan-500 to-blue-600 flex items-center justify-center">
                <Zap size={16} className="text-white" />
              </div>
              <span className="text-base font-bold text-white tracking-tight">Settings</span>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <span className="text-xs text-slate-500">{user?.email}</span>
            <button
              onClick={handleSave}
              disabled={saving}
              className="flex items-center gap-2 px-4 py-2 bg-cyan-600 hover:bg-cyan-500 disabled:opacity-50 text-white text-sm font-medium rounded-lg transition-colors"
            >
              {saving ? (
                <Loader2 size={14} className="animate-spin" />
              ) : saved ? (
                <Check size={14} />
              ) : (
                <Save size={14} />
              )}
              {saved ? 'Saved' : 'Save All'}
            </button>
          </div>
        </div>
      </nav>

      <div className="max-w-4xl mx-auto px-6 py-10 space-y-8">
        {loading && !loaded ? (
          <div className="flex items-center justify-center py-20">
            <Loader2 size={24} className="animate-spin text-slate-500" />
          </div>
        ) : (
          <>
            {/* LLM Providers */}
            <SettingsSection
              icon={<Key size={18} />}
              title="LLM Providers"
              description="API keys for language model providers. These will auto-fill when you add model nodes."
              fields={LLM_FIELDS}
              form={form}
              visibleKeys={visibleKeys}
              onChange={handleChange}
              onToggleVisible={toggleVisible}
            />

            {/* Tools */}
            <SettingsSection
              icon={<SearchIcon size={18} />}
              title="Tools"
              description="API keys for tool integrations like web search."
              fields={TOOL_FIELDS}
              form={form}
              visibleKeys={visibleKeys}
              onChange={handleChange}
              onToggleVisible={toggleVisible}
            />

            {/* PostgreSQL */}
            <SettingsSection
              icon={<Database size={18} />}
              title="PostgreSQL"
              description="Default connection for PostgreSQL query nodes."
              fields={PG_FIELDS}
              form={form}
              visibleKeys={visibleKeys}
              onChange={handleChange}
              onToggleVisible={toggleVisible}
            />

            {/* MySQL */}
            <SettingsSection
              icon={<Server size={18} />}
              title="MySQL"
              description="Default connection for MySQL query nodes."
              fields={MYSQL_FIELDS}
              form={form}
              visibleKeys={visibleKeys}
              onChange={handleChange}
              onToggleVisible={toggleVisible}
            />

            {/* Observability */}
            <SettingsSection
              icon={<Activity size={18} />}
              title="Observability"
              description="Auto-trace all workflow executions to LangSmith when configured."
              fields={OBSERVABILITY_FIELDS}
              form={form}
              visibleKeys={visibleKeys}
              onChange={handleChange}
              onToggleVisible={toggleVisible}
            />
          </>
        )}
      </div>
    </div>
  );
}

function SettingsSection({
  icon,
  title,
  description,
  fields,
  form,
  visibleKeys,
  onChange,
  onToggleVisible,
}: {
  icon: React.ReactNode;
  title: string;
  description: string;
  fields: FieldConfig[];
  form: Record<string, string>;
  visibleKeys: Set<string>;
  onChange: (key: string, value: string) => void;
  onToggleVisible: (key: string) => void;
}) {
  return (
    <div className="rounded-xl border border-slate-800/60 bg-[#0a0f1a]/80">
      <div className="px-6 py-4 border-b border-slate-800/40 flex items-center gap-3">
        <div className="w-9 h-9 rounded-lg bg-cyan-500/10 border border-cyan-500/20 flex items-center justify-center text-cyan-400">
          {icon}
        </div>
        <div>
          <h3 className="text-sm font-semibold text-white">{title}</h3>
          <p className="text-xs text-slate-500">{description}</p>
        </div>
      </div>
      <div className="p-6 space-y-4">
        {fields.map((field) => (
          <div key={field.key}>
            <label className="block text-xs text-slate-400 mb-1.5 font-medium">
              {field.label}
            </label>
            <div className="relative">
              <input
                type={field.secret && !visibleKeys.has(field.key) ? 'password' : 'text'}
                value={form[field.key] ?? ''}
                onChange={(e) => onChange(field.key, e.target.value)}
                placeholder={field.placeholder}
                className="w-full bg-slate-800/50 text-slate-200 text-sm px-3 py-2 rounded-lg border border-slate-700/50 outline-none focus:border-cyan-500/60 focus:ring-1 focus:ring-cyan-500/20 placeholder:text-slate-600 transition-colors pr-10"
              />
              {field.secret && (
                <button
                  type="button"
                  onClick={() => onToggleVisible(field.key)}
                  className="absolute right-2.5 top-1/2 -translate-y-1/2 text-slate-500 hover:text-slate-300 transition-colors"
                >
                  {visibleKeys.has(field.key) ? <EyeOff size={14} /> : <Eye size={14} />}
                </button>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
