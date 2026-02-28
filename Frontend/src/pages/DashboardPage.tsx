import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuthStore } from '../hooks/useAuth';
import {
  fetchWorkflows, createWorkflow, deleteWorkflow,
  fetchTemplates, loadTemplate,
} from '../api/workflowApi';
import type { Workflow } from '../types/workflow';
import {
  Plus, Trash2, Clock, FileCode, LogOut,
  Search, LayoutGrid, List, Workflow as WorkflowIcon,
  ChevronRight, Settings, Layers,
} from 'lucide-react';

/* ── Color accent for workflow cards based on node count ────────────── */
const ACCENT_COLORS = [
  'from-cyan-500/60 to-cyan-500/0',
  'from-blue-500/60 to-blue-500/0',
  'from-violet-500/60 to-violet-500/0',
  'from-emerald-500/60 to-emerald-500/0',
  'from-amber-500/60 to-amber-500/0',
  'from-rose-500/60 to-rose-500/0',
];

function getAccent(nodeCount: number) {
  return ACCENT_COLORS[nodeCount % ACCENT_COLORS.length];
}

export default function DashboardPage() {
  const navigate = useNavigate();
  const { user, signOut } = useAuthStore();
  const [workflows, setWorkflows] = useState<Workflow[]>([]);
  const [templates, setTemplates] = useState<{ id: string; name: string; description: string }[]>([]);
  const [search, setSearch] = useState('');
  const [view, setView] = useState<'grid' | 'list'>('grid');
  const [tab, setTab] = useState<'workflows' | 'templates'>('workflows');

  useEffect(() => {
    fetchWorkflows().then(setWorkflows).catch(console.error);
    fetchTemplates().then(setTemplates).catch(console.error);
  }, []);

  const handleNew = async () => {
    const wf = await createWorkflow('Untitled Workflow');
    navigate(`/editor/${wf.id}`);
  };

  const handleDelete = async (e: React.MouseEvent, wfId: string) => {
    e.stopPropagation();
    if (!confirm('Delete this workflow?')) return;
    await deleteWorkflow(wfId);
    setWorkflows((prev) => prev.filter((w) => w.id !== wfId));
  };

  const handleLoadTemplate = async (templateId: string) => {
    try {
      const tpl = await loadTemplate(templateId);
      const wf = await createWorkflow(tpl.name);
      const { updateWorkflow } = await import('../api/workflowApi');
      await updateWorkflow(wf.id, { graph_data: tpl.graph_data });
      navigate(`/editor/${wf.id}`);
    } catch (e) {
      console.error('Failed to load template:', e);
    }
  };

  const handleSignOut = () => {
    signOut();
    navigate('/');
  };

  const filtered = workflows.filter((w) =>
    w.name.toLowerCase().includes(search.toLowerCase())
  );

  const formatDate = (dateStr: string) => {
    const d = new Date(dateStr);
    const now = new Date();
    const diff = now.getTime() - d.getTime();
    const mins = Math.floor(diff / 60000);
    if (mins < 1) return 'Just now';
    if (mins < 60) return `${mins}m ago`;
    const hours = Math.floor(mins / 60);
    if (hours < 24) return `${hours}h ago`;
    const days = Math.floor(hours / 24);
    if (days < 7) return `${days}d ago`;
    return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
  };

  const recentActivity = workflows.length > 0
    ? formatDate(workflows.sort((a, b) => new Date(b.updated_at).getTime() - new Date(a.updated_at).getTime())[0]?.updated_at)
    : 'No activity';

  return (
    <div className="min-h-screen bg-[#030712]">
      {/* ── Top Bar ──────────────────────────────────────────────── */}
      <nav className="border-b border-white/[0.04] bg-[#030712]/80 backdrop-blur-md sticky top-0 z-30">
        <div className="max-w-7xl mx-auto px-6 py-3 flex items-center justify-between">
          {/* Left: Logo */}
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 rounded-md bg-gradient-to-br from-cyan-400 to-blue-500 flex items-center justify-center shadow-lg shadow-cyan-500/15">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                <path d="M4 14h4l3-8 4 16 3-8h4" />
              </svg>
            </div>
            <span className="font-display text-base font-bold text-white tracking-tight">GraphMind</span>
          </div>

          {/* Center: Search */}
          <div className="hidden md:flex relative max-w-sm w-full mx-8">
            <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-500" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search workflows..."
              className="w-full pl-9 pr-14 py-2 bg-white/[0.03] border border-white/[0.06] rounded-lg text-sm text-white placeholder:text-slate-600 outline-none focus:border-cyan-500/30 focus:bg-white/[0.04] transition-all"
            />
            <kbd className="absolute right-2.5 top-1/2 -translate-y-1/2 px-1.5 py-0.5 text-[10px] text-slate-600 bg-white/[0.04] border border-white/[0.06] rounded font-mono">
              Ctrl+K
            </kbd>
          </div>

          {/* Right: User menu */}
          <div className="flex items-center gap-2">
            <button
              onClick={() => navigate('/settings')}
              className="p-2 text-slate-500 hover:text-cyan-400 rounded-lg hover:bg-white/[0.04] transition-all"
              title="Settings"
            >
              <Settings size={16} />
            </button>
            <div className="w-px h-5 bg-white/[0.06] mx-1" />
            <div className="flex items-center gap-2 px-2.5 py-1.5 rounded-lg hover:bg-white/[0.04] transition-colors cursor-default">
              <div className="w-6 h-6 rounded-full bg-gradient-to-br from-cyan-400 to-blue-500 flex items-center justify-center text-[10px] font-bold text-white shadow-sm shadow-cyan-500/20">
                {user?.name?.[0]?.toUpperCase() ?? 'U'}
              </div>
              <span className="text-sm text-slate-300 hidden sm:block">{user?.name ?? 'User'}</span>
            </div>
            <button
              onClick={handleSignOut}
              className="p-2 text-slate-500 hover:text-slate-300 rounded-lg hover:bg-white/[0.04] transition-all"
              title="Sign out"
            >
              <LogOut size={15} />
            </button>
          </div>
        </div>
      </nav>

      <div className="max-w-7xl mx-auto px-6 py-10">
        {/* ── Welcome + Stats ────────────────────────────────────── */}
        <div className="mb-10">
          <h1 className="font-display text-2xl md:text-3xl font-bold text-white mb-1 tracking-tight">
            Welcome back, {user?.name?.split(' ')[0] ?? 'there'}
          </h1>
          <div className="flex items-center gap-6 mt-3">
            <div className="flex items-center gap-2 text-sm text-slate-500">
              <Layers size={14} className="text-cyan-500/60" />
              <span><span className="text-slate-300 font-medium">{workflows.length}</span> workflows</span>
            </div>
            <div className="flex items-center gap-2 text-sm text-slate-500">
              <Clock size={14} className="text-cyan-500/60" />
              <span>Last active <span className="text-slate-300 font-medium">{recentActivity}</span></span>
            </div>
          </div>
        </div>

        {/* ── Quick Actions ──────────────────────────────────────── */}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 mb-10">
          <button
            onClick={handleNew}
            className="group flex items-center gap-4 p-4 rounded-xl border border-white/[0.04] bg-[#0a0f1a]/60 hover:bg-[#0d1320] hover:border-cyan-500/10 transition-all duration-300"
          >
            <div className="w-10 h-10 rounded-lg bg-cyan-500/[0.08] border border-cyan-500/[0.12] flex items-center justify-center text-cyan-400 group-hover:bg-cyan-500/[0.15] transition-colors">
              <Plus size={18} />
            </div>
            <div className="text-left">
              <div className="text-sm font-semibold text-white">New Blank Workflow</div>
              <div className="text-xs text-slate-500">Start from scratch</div>
            </div>
          </button>
          <button
            onClick={() => setTab('templates')}
            className="group flex items-center gap-4 p-4 rounded-xl border border-white/[0.04] bg-[#0a0f1a]/60 hover:bg-[#0d1320] hover:border-cyan-500/10 transition-all duration-300"
          >
            <div className="w-10 h-10 rounded-lg bg-violet-500/[0.08] border border-violet-500/[0.12] flex items-center justify-center text-violet-400 group-hover:bg-violet-500/[0.15] transition-colors">
              <FileCode size={18} />
            </div>
            <div className="text-left">
              <div className="text-sm font-semibold text-white">Start from Template</div>
              <div className="text-xs text-slate-500">Pre-built workflows</div>
            </div>
          </button>
          <button
            onClick={() => navigate('/settings')}
            className="group flex items-center gap-4 p-4 rounded-xl border border-white/[0.04] bg-[#0a0f1a]/60 hover:bg-[#0d1320] hover:border-cyan-500/10 transition-all duration-300"
          >
            <div className="w-10 h-10 rounded-lg bg-emerald-500/[0.08] border border-emerald-500/[0.12] flex items-center justify-center text-emerald-400 group-hover:bg-emerald-500/[0.15] transition-colors">
              <Settings size={18} />
            </div>
            <div className="text-left">
              <div className="text-sm font-semibold text-white">Configure API Keys</div>
              <div className="text-xs text-slate-500">Global settings</div>
            </div>
          </button>
        </div>

        {/* ── Tab + View Toggle ───────────────────────────────────── */}
        <div className="flex items-center justify-between mb-6 gap-4">
          <div className="flex gap-1 p-1 rounded-lg bg-white/[0.03] border border-white/[0.04]">
            <button
              onClick={() => setTab('workflows')}
              className={`px-4 py-1.5 rounded-md text-xs font-medium transition-all duration-200 ${
                tab === 'workflows'
                  ? 'bg-white/[0.08] text-white'
                  : 'text-slate-500 hover:text-slate-300'
              }`}
            >
              <span className="flex items-center gap-1.5">
                <WorkflowIcon size={13} />
                Workflows
              </span>
            </button>
            <button
              onClick={() => setTab('templates')}
              className={`px-4 py-1.5 rounded-md text-xs font-medium transition-all duration-200 ${
                tab === 'templates'
                  ? 'bg-white/[0.08] text-white'
                  : 'text-slate-500 hover:text-slate-300'
              }`}
            >
              <span className="flex items-center gap-1.5">
                <FileCode size={13} />
                Templates
              </span>
            </button>
          </div>

          {tab === 'workflows' && (
            <div className="flex items-center gap-2">
              {/* Mobile search */}
              <div className="relative md:hidden">
                <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-500" />
                <input
                  type="text"
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  placeholder="Search..."
                  className="pl-9 pr-4 py-2 w-44 bg-white/[0.03] border border-white/[0.06] rounded-lg text-sm text-white placeholder:text-slate-600 outline-none focus:border-cyan-500/30 transition-colors"
                />
              </div>
              <div className="flex gap-0.5 p-0.5 rounded-md bg-white/[0.03] border border-white/[0.04]">
                <button
                  onClick={() => setView('grid')}
                  className={`p-1.5 rounded transition-colors ${view === 'grid' ? 'bg-white/[0.08] text-white' : 'text-slate-500 hover:text-slate-300'}`}
                >
                  <LayoutGrid size={14} />
                </button>
                <button
                  onClick={() => setView('list')}
                  className={`p-1.5 rounded transition-colors ${view === 'list' ? 'bg-white/[0.08] text-white' : 'text-slate-500 hover:text-slate-300'}`}
                >
                  <List size={14} />
                </button>
              </div>
            </div>
          )}
        </div>

        {/* ── Content ─────────────────────────────────────────────── */}
        {tab === 'templates' ? (
          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
            {templates.map((tpl) => (
              <div
                key={tpl.id}
                onClick={() => handleLoadTemplate(tpl.id)}
                className="group p-5 rounded-xl border border-white/[0.04] bg-[#0a0f1a]/60 hover:bg-[#0d1320] hover:border-cyan-500/10 cursor-pointer transition-all duration-300"
              >
                <div className="flex items-center gap-3 mb-3">
                  <div className="w-9 h-9 rounded-lg bg-violet-500/[0.08] border border-violet-500/[0.15] flex items-center justify-center text-violet-400">
                    <FileCode size={17} />
                  </div>
                  <div className="flex-1">
                    <h3 className="text-sm font-semibold text-white">{tpl.name}</h3>
                  </div>
                  <ChevronRight size={14} className="text-slate-700 group-hover:text-slate-400 transition-colors" />
                </div>
                <p className="text-xs text-slate-400 leading-relaxed">{tpl.description}</p>
              </div>
            ))}
            {templates.length === 0 && (
              <div className="col-span-full flex flex-col items-center justify-center py-20 text-slate-500">
                <FileCode size={32} className="mb-3 opacity-30" />
                <p className="text-sm">No templates available yet</p>
              </div>
            )}
          </div>
        ) : view === 'grid' ? (
          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
            {filtered.map((wf) => {
              const nodeCount = wf.graph_data?.nodes?.length ?? 0;
              const edgeCount = wf.graph_data?.edges?.length ?? 0;
              return (
                <div
                  key={wf.id}
                  onClick={() => navigate(`/editor/${wf.id}`)}
                  className="group relative p-5 rounded-xl border border-white/[0.04] bg-[#0a0f1a]/60 hover:bg-[#0d1320] hover:border-white/[0.08] cursor-pointer transition-all duration-300 overflow-hidden"
                >
                  {/* Left accent bar */}
                  <div className={`absolute left-0 top-0 bottom-0 w-[3px] bg-gradient-to-b ${getAccent(nodeCount)} rounded-l-xl`} />

                  {/* Delete button */}
                  <button
                    onClick={(e) => handleDelete(e, wf.id)}
                    className="absolute top-3 right-3 opacity-0 group-hover:opacity-100 p-1.5 rounded-md text-slate-600 hover:text-red-400 hover:bg-red-500/10 transition-all z-10"
                  >
                    <Trash2 size={13} />
                  </button>

                  {/* Content */}
                  <h3 className="font-display text-sm font-semibold text-white mb-1.5 truncate pr-6">{wf.name}</h3>

                  <div className="flex items-center gap-1.5 text-[11px] text-slate-500 mb-3">
                    <Clock size={10} />
                    {formatDate(wf.updated_at)}
                  </div>

                  {/* Mini node preview dots */}
                  {nodeCount > 0 && (
                    <div className="flex items-center gap-3 mt-1">
                      <div className="flex items-center gap-1">
                        {Array.from({ length: Math.min(nodeCount, 6) }).map((_, i) => (
                          <div
                            key={i}
                            className="w-2 h-2 rounded-full"
                            style={{
                              background: ['#06b6d4', '#8b5cf6', '#10b981', '#f59e0b', '#3b82f6', '#ec4899'][i % 6],
                              opacity: 0.6,
                            }}
                          />
                        ))}
                        {nodeCount > 6 && (
                          <span className="text-[10px] text-slate-600 ml-0.5">+{nodeCount - 6}</span>
                        )}
                      </div>
                      <div className="flex items-center gap-2">
                        <span className="px-1.5 py-0.5 rounded bg-white/[0.04] text-[10px] text-slate-500">
                          {nodeCount} nodes
                        </span>
                        <span className="px-1.5 py-0.5 rounded bg-white/[0.04] text-[10px] text-slate-500">
                          {edgeCount} edges
                        </span>
                      </div>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        ) : (
          /* List view */
          <div className="space-y-1">
            {filtered.map((wf) => {
              const nodeCount = wf.graph_data?.nodes?.length ?? 0;
              return (
                <div
                  key={wf.id}
                  onClick={() => navigate(`/editor/${wf.id}`)}
                  className="group flex items-center gap-4 px-4 py-3 rounded-lg hover:bg-white/[0.03] cursor-pointer transition-colors"
                >
                  {/* Color dot */}
                  <div
                    className="w-2 h-2 rounded-full shrink-0"
                    style={{
                      background: ['#06b6d4', '#8b5cf6', '#10b981', '#f59e0b', '#3b82f6', '#ec4899'][nodeCount % 6],
                    }}
                  />
                  <div className="flex-1 min-w-0">
                    <h3 className="text-sm font-medium text-white truncate">{wf.name}</h3>
                  </div>
                  <div className="flex items-center gap-4 shrink-0">
                    {nodeCount > 0 && (
                      <span className="text-[11px] text-slate-500">{nodeCount} nodes</span>
                    )}
                    <span className="text-[11px] text-slate-500 flex items-center gap-1">
                      <Clock size={10} />
                      {formatDate(wf.updated_at)}
                    </span>
                    <button
                      onClick={(e) => handleDelete(e, wf.id)}
                      className="opacity-0 group-hover:opacity-100 p-1 text-slate-600 hover:text-red-400 transition-all"
                    >
                      <Trash2 size={13} />
                    </button>
                    <ChevronRight size={14} className="text-slate-700" />
                  </div>
                </div>
              );
            })}
          </div>
        )}

        {/* Search empty state */}
        {tab === 'workflows' && filtered.length === 0 && workflows.length > 0 && (
          <div className="flex flex-col items-center justify-center py-20 text-slate-500">
            <Search size={28} className="mb-3 opacity-30" />
            <p className="text-sm">No workflows match "{search}"</p>
          </div>
        )}

        {/* No workflows empty state */}
        {tab === 'workflows' && workflows.length === 0 && (
          <div className="flex flex-col items-center justify-center py-24">
            <h3 className="font-display text-2xl font-bold text-white mb-2">No workflows yet</h3>
            <p className="text-sm text-slate-500 mb-8 max-w-sm text-center">
              Create your first workflow or start from a template to get going.
            </p>
            <div className="flex gap-3">
              <button
                onClick={handleNew}
                className="flex items-center gap-2 px-5 py-2.5 bg-gradient-to-r from-cyan-500 to-blue-500 hover:from-cyan-400 hover:to-blue-400 text-white text-sm font-semibold rounded-lg transition-all shadow-lg shadow-cyan-500/15"
              >
                <Plus size={15} />
                New Workflow
              </button>
              <button
                onClick={() => setTab('templates')}
                className="flex items-center gap-2 px-5 py-2.5 border border-white/[0.08] text-slate-300 hover:border-white/[0.15] text-sm rounded-lg transition-colors"
              >
                <FileCode size={15} />
                Browse Templates
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
