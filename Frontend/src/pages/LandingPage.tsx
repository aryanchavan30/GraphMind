import { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  ArrowRight, Play, GitBranch, Code, Layers,
  Brain, Workflow, Shield,
} from 'lucide-react';

/* ── Data ─────────────────────────────────────────────────────────────── */

const FEATURES = [
  {
    icon: <Workflow size={20} />,
    title: 'Visual Graph Builder',
    desc: 'Drag-and-drop nodes to compose LLM workflows. No code, no YAML, no friction.',
    span: 'md:col-span-1 md:row-span-2',
  },
  {
    icon: <Brain size={20} />,
    title: 'Multi-Provider LLMs',
    desc: 'OpenAI, Groq, Ollama — switch providers with a click. One graph, any model.',
    span: 'md:col-span-1 md:row-span-1',
  },
  {
    icon: <Code size={20} />,
    title: 'Export to Python',
    desc: 'One click to export a production-ready LangGraph script. Own your code, deploy anywhere.',
    span: 'md:col-span-1 md:row-span-1',
  },
  {
    icon: <Layers size={20} />,
    title: 'RAG Pipelines',
    desc: 'Document loaders, vector stores, retrievers — full RAG in minutes, not weeks.',
    span: 'md:col-span-1 md:row-span-1',
  },
  {
    icon: <GitBranch size={20} />,
    title: 'Intent Routing',
    desc: 'Classify intents and route to different branches. Build complex logic visually.',
    span: 'md:col-span-1 md:row-span-1',
  },
  {
    icon: <Shield size={20} />,
    title: 'Version History',
    desc: 'Every save is versioned. Revert anytime. Never lose your work.',
    span: 'md:col-span-2 md:row-span-1',
  },
];

const STEPS = [
  {
    num: '01',
    title: 'Design',
    desc: 'Drag nodes onto the canvas — models, RAG pipelines, classifiers, tools. Connect them with edges to define the flow.',
  },
  {
    num: '02',
    title: 'Execute',
    desc: 'Hit Run. Watch your workflow execute in real-time with live status on every node. Debug visually.',
  },
  {
    num: '03',
    title: 'Export',
    desc: 'Generate a production-ready Python script powered by LangGraph. Deploy anywhere — your code, your infrastructure.',
  },
];

/* ── Counter hook ─────────────────────────────────────────────────────── */

function useCountUp(end: number, duration = 1800) {
  const [count, setCount] = useState(0);
  const ref = useRef<HTMLDivElement>(null);
  const counted = useRef(false);

  useEffect(() => {
    const el = ref.current;
    if (!el) return;

    const observer = new IntersectionObserver(
      ([entry]) => {
        if (entry.isIntersecting && !counted.current) {
          counted.current = true;
          const start = performance.now();
          const tick = (now: number) => {
            const elapsed = now - start;
            const progress = Math.min(elapsed / duration, 1);
            const eased = 1 - Math.pow(1 - progress, 3);
            setCount(Math.round(eased * end));
            if (progress < 1) requestAnimationFrame(tick);
          };
          requestAnimationFrame(tick);
        }
      },
      { threshold: 0.4 },
    );
    observer.observe(el);
    return () => observer.disconnect();
  }, [end, duration]);

  return { count, ref };
}

/* ── Main component ───────────────────────────────────────────────────── */

export default function LandingPage() {
  const navigate = useNavigate();

  const stat1 = useCountUp(19);
  const stat2 = useCountUp(5);
  const stat3 = useCountUp(100);

  return (
    <div className="min-h-screen bg-[#030712] text-[#f1f5f9] overflow-hidden noise-overlay">
      {/* ── Ambient background ────────────────────────────────────── */}
      <div className="fixed inset-0 pointer-events-none">
        <div className="absolute top-0 left-1/3 w-[800px] h-[800px] bg-cyan-600/[0.04] rounded-full blur-[160px]" />
        <div className="absolute bottom-0 right-1/4 w-[600px] h-[600px] bg-blue-600/[0.03] rounded-full blur-[140px]" />
        {/* Subtle grid */}
        <div
          className="absolute inset-0 opacity-[0.025]"
          style={{
            backgroundImage:
              'linear-gradient(rgba(6,182,212,0.15) 1px, transparent 1px), linear-gradient(90deg, rgba(6,182,212,0.15) 1px, transparent 1px)',
            backgroundSize: '72px 72px',
          }}
        />
      </div>

      {/* ── Navbar ─────────────────────────────────────────────────── */}
      <nav className="relative z-20 flex items-center justify-between px-6 md:px-10 py-5 max-w-7xl mx-auto animate-fade-in">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-md bg-gradient-to-br from-cyan-400 to-blue-500 flex items-center justify-center shadow-lg shadow-cyan-500/20">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
              <path d="M4 14h4l3-8 4 16 3-8h4" />
            </svg>
          </div>
          <span className="font-display text-lg font-bold tracking-tight text-white">GraphMind</span>
        </div>

        <div className="hidden md:flex items-center gap-8 text-[13px] text-slate-400 font-medium">
          <a href="#features" className="hover:text-cyan-400 transition-colors duration-200">Features</a>
          <a href="#how" className="hover:text-cyan-400 transition-colors duration-200">How it Works</a>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={() => navigate('/auth')}
            className="px-4 py-2 text-[13px] text-slate-400 hover:text-white font-medium transition-colors duration-200"
          >
            Sign In
          </button>
          <button
            onClick={() => navigate('/auth?mode=signup')}
            className="px-5 py-2.5 text-[13px] font-semibold bg-gradient-to-r from-cyan-500 to-blue-500 text-white rounded-lg hover:from-cyan-400 hover:to-blue-400 transition-all duration-300 shadow-lg shadow-cyan-500/20 hover:shadow-cyan-500/30"
          >
            Get Started
          </button>
        </div>
      </nav>

      {/* ── Hero ───────────────────────────────────────────────────── */}
      <section className="relative z-10 pt-16 md:pt-24 pb-20 px-6 md:px-10">
        <div className="max-w-7xl mx-auto grid md:grid-cols-[1.1fr_1fr] gap-12 md:gap-16 items-center">
          {/* Left — text */}
          <div>
            {/* Badge */}
            <div className="animate-fade-up inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full border border-cyan-500/20 bg-cyan-500/[0.06] text-[11px] text-cyan-400 font-medium tracking-wide uppercase mb-8 backdrop-blur-sm">
              <span className="w-1.5 h-1.5 rounded-full bg-cyan-400 animate-glow-pulse" />
              Powered by LangGraph
            </div>

            <h1 className="font-display animate-fade-up delay-100">
              <span className="block text-5xl sm:text-6xl md:text-7xl lg:text-8xl font-black tracking-[-0.035em] leading-[0.95] text-white">
                Build AI
              </span>
              <span className="block text-5xl sm:text-6xl md:text-7xl lg:text-8xl font-black tracking-[-0.035em] leading-[0.95] text-white mt-1">
                Workflows
              </span>
              <span className="block text-5xl sm:text-6xl md:text-7xl lg:text-8xl font-black tracking-[-0.035em] leading-[0.95] mt-1 bg-gradient-to-r from-cyan-400 via-cyan-300 to-blue-400 bg-clip-text text-transparent">
                Visually.
              </span>
            </h1>

            <p className="animate-fade-up delay-300 text-base md:text-lg text-slate-400 max-w-md mt-7 leading-relaxed">
              Turn complex LLM pipelines into a visual canvas. Drag nodes, connect edges, execute in real-time.
              Export production-ready Python.
            </p>

            <div className="animate-fade-up delay-500 flex items-center gap-4 mt-10">
              <button
                onClick={() => navigate('/auth?mode=signup')}
                className="group flex items-center gap-2.5 px-7 py-3.5 bg-gradient-to-r from-cyan-500 to-blue-500 hover:from-cyan-400 hover:to-blue-400 rounded-xl text-sm font-semibold text-white transition-all duration-300 shadow-xl shadow-cyan-500/20 hover:shadow-cyan-500/35"
              >
                Start Building
                <ArrowRight size={15} className="group-hover:translate-x-0.5 transition-transform" />
              </button>
              <button
                onClick={() => document.getElementById('how')?.scrollIntoView({ behavior: 'smooth' })}
                className="group flex items-center gap-2 px-5 py-3.5 rounded-xl border border-slate-700/60 text-sm text-slate-400 hover:border-slate-600 hover:text-white transition-all duration-300"
              >
                <Play size={13} className="text-cyan-400" />
                How It Works
              </button>
            </div>
          </div>

          {/* Right — animated workflow canvas */}
          <div className="animate-slide-right delay-400">
            <HeroCanvas />
          </div>
        </div>
      </section>

      {/* ── Stats strip ────────────────────────────────────────────── */}
      <section className="relative z-10 py-14 px-6 md:px-10 border-t border-b border-white/[0.04]">
        <div className="max-w-5xl mx-auto grid grid-cols-3 gap-8">
          <div ref={stat1.ref} className="text-center">
            <div className="font-display text-4xl md:text-5xl font-black bg-gradient-to-b from-white to-slate-400 bg-clip-text text-transparent">
              {stat1.count}
            </div>
            <div className="text-xs text-slate-500 mt-1 font-medium tracking-wide uppercase">Node Types</div>
          </div>
          <div ref={stat2.ref} className="text-center">
            <div className="font-display text-4xl md:text-5xl font-black bg-gradient-to-b from-white to-slate-400 bg-clip-text text-transparent">
              {'<'}{stat2.count}<span className="text-2xl md:text-3xl ml-0.5">min</span>
            </div>
            <div className="text-xs text-slate-500 mt-1 font-medium tracking-wide uppercase">Time to First Workflow</div>
          </div>
          <div ref={stat3.ref} className="text-center">
            <div className="font-display text-4xl md:text-5xl font-black bg-gradient-to-b from-white to-slate-400 bg-clip-text text-transparent">
              {stat3.count}<span className="text-2xl md:text-3xl">%</span>
            </div>
            <div className="text-xs text-slate-500 mt-1 font-medium tracking-wide uppercase">Open Source</div>
          </div>
        </div>
      </section>

      {/* ── Features — bento grid ──────────────────────────────────── */}
      <section id="features" className="relative z-10 py-24 px-6 md:px-10">
        <div className="max-w-6xl mx-auto">
          <div className="mb-14">
            <p className="text-[11px] font-semibold tracking-[0.25em] uppercase text-cyan-400 mb-3">Capabilities</p>
            <h2 className="font-display text-3xl md:text-4xl font-bold tracking-tight text-white">
              Everything you need to<br className="hidden md:block" /> build AI agents
            </h2>
          </div>

          <div className="grid md:grid-cols-2 gap-4 auto-rows-fr" style={{ gridAutoRows: 'minmax(160px, auto)' }}>
            {FEATURES.map((f, i) => (
              <div
                key={f.title}
                className={`group relative p-6 md:p-7 rounded-2xl border border-white/[0.04] bg-[#0a0f1a]/80 hover:bg-[#0d1320] hover:border-cyan-500/10 transition-all duration-500 overflow-hidden ${f.span}`}
                style={{ animationDelay: `${i * 100}ms` }}
              >
                {/* Subtle gradient on hover */}
                <div className="absolute inset-0 opacity-0 group-hover:opacity-100 transition-opacity duration-500 bg-gradient-to-br from-cyan-500/[0.03] to-transparent rounded-2xl" />

                <div className="relative z-10">
                  <div className="w-10 h-10 rounded-xl bg-cyan-500/[0.08] border border-cyan-500/[0.12] flex items-center justify-center text-cyan-400 mb-4 group-hover:bg-cyan-500/[0.12] group-hover:border-cyan-500/20 transition-all duration-300">
                    {f.icon}
                  </div>
                  <h3 className="font-display text-base font-semibold text-white mb-2">{f.title}</h3>
                  <p className="text-sm text-slate-400 leading-relaxed max-w-sm">{f.desc}</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ── How it works — vertical timeline ───────────────────────── */}
      <section id="how" className="relative z-10 py-24 px-6 md:px-10">
        <div className="max-w-4xl mx-auto">
          <div className="mb-16">
            <p className="text-[11px] font-semibold tracking-[0.25em] uppercase text-cyan-400 mb-3">Workflow</p>
            <h2 className="font-display text-3xl md:text-4xl font-bold tracking-tight text-white">
              Three steps. Zero friction.
            </h2>
          </div>

          <div className="relative">
            {/* Connecting line */}
            <div className="absolute left-6 md:left-7 top-8 bottom-8 w-px bg-gradient-to-b from-cyan-500/30 via-cyan-500/10 to-transparent" />

            <div className="space-y-12">
              {STEPS.map((step, i) => (
                <div key={step.num} className="relative flex gap-8 md:gap-10 items-start">
                  {/* Step number + dot */}
                  <div className="relative z-10 shrink-0">
                    <div className="w-12 h-12 md:w-14 md:h-14 rounded-full bg-[#0a0f1a] border border-cyan-500/20 flex items-center justify-center animate-timeline-pulse" style={{ animationDelay: `${i * 600}ms` }}>
                      <span className="font-display text-sm md:text-base font-bold text-cyan-400">{step.num}</span>
                    </div>
                  </div>

                  {/* Content */}
                  <div className="pt-2.5 md:pt-3">
                    <h3 className="font-display text-xl md:text-2xl font-bold text-white mb-2">{step.title}</h3>
                    <p className="text-slate-400 leading-relaxed max-w-lg">{step.desc}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* ── CTA ────────────────────────────────────────────────────── */}
      <section className="relative z-10 py-28 px-6 md:px-10">
        <div className="max-w-3xl mx-auto text-center">
          {/* Ambient glow */}
          <div className="absolute inset-0 flex items-center justify-center pointer-events-none">
            <div className="w-[500px] h-[300px] bg-cyan-600/[0.06] rounded-full blur-[100px]" />
          </div>

          <div className="relative">
            <h2 className="font-display text-4xl md:text-6xl font-black tracking-tight text-white mb-6">
              Ready to build?
            </h2>
            <p className="text-lg text-slate-400 mb-10 max-w-md mx-auto leading-relaxed">
              Join developers building the next generation of AI applications with visual workflows.
            </p>
            <button
              onClick={() => navigate('/auth?mode=signup')}
              className="group inline-flex items-center gap-3 px-9 py-4 bg-gradient-to-r from-cyan-500 to-blue-500 hover:from-cyan-400 hover:to-blue-400 rounded-xl text-sm font-bold text-white transition-all duration-300 shadow-2xl shadow-cyan-500/20 hover:shadow-cyan-500/35"
            >
              Get Started — Free
              <ArrowRight size={16} className="group-hover:translate-x-0.5 transition-transform" />
            </button>
          </div>
        </div>
      </section>

      {/* ── Footer ─────────────────────────────────────────────────── */}
      <footer className="relative z-10 border-t border-white/[0.04] py-8 px-6 md:px-10">
        <div className="max-w-7xl mx-auto flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="w-6 h-6 rounded bg-gradient-to-br from-cyan-400 to-blue-500 flex items-center justify-center">
              <svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round">
                <path d="M4 14h4l3-8 4 16 3-8h4" />
              </svg>
            </div>
            <span className="text-sm font-semibold text-slate-500 font-display">GraphMind</span>
          </div>
          <p className="text-xs text-slate-600">Built with LangGraph + React</p>
        </div>
      </footer>
    </div>
  );
}

/* ── Hero Canvas — animated workflow preview ──────────────────────────── */

function HeroCanvas() {
  const nodes = [
    { id: 'input', x: 20, y: 55, label: 'Input', sub: 'User query', color: '#10b981' },
    { id: 'classify', x: 170, y: 20, label: 'Classify', sub: 'Intent', color: '#8b5cf6' },
    { id: 'model', x: 170, y: 90, label: 'GPT-4o', sub: 'Generate', color: '#06b6d4' },
    { id: 'rag', x: 320, y: 35, label: 'RAG', sub: 'Retrieve', color: '#f59e0b' },
    { id: 'output', x: 320, y: 100, label: 'Output', sub: 'Response', color: '#10b981' },
  ];

  const edges = [
    { from: 'input', to: 'classify' },
    { from: 'input', to: 'model' },
    { from: 'classify', to: 'rag' },
    { from: 'model', to: 'output' },
    { from: 'rag', to: 'output' },
  ];

  const getCenter = (id: string) => {
    const n = nodes.find((n) => n.id === id)!;
    return { x: n.x + 55, y: n.y + 22 };
  };

  return (
    <div className="relative rounded-2xl border border-white/[0.06] bg-[#070b14]/90 backdrop-blur-sm p-1 shadow-2xl shadow-black/50">
      <div className="rounded-xl bg-[#080d18] p-5 md:p-8 overflow-hidden">
        {/* Window chrome */}
        <div className="flex items-center gap-3 mb-6">
          <div className="flex gap-1.5">
            <div className="w-2.5 h-2.5 rounded-full bg-[#ff5f57]" />
            <div className="w-2.5 h-2.5 rounded-full bg-[#febc2e]" />
            <div className="w-2.5 h-2.5 rounded-full bg-[#28c840]" />
          </div>
          <div className="flex-1 h-6 rounded-md bg-white/[0.03] flex items-center px-3">
            <span className="text-[10px] text-slate-600 font-mono">workflow / customer-support-agent</span>
          </div>
        </div>

        {/* Canvas */}
        <div className="relative" style={{ height: 160 }}>
          {/* SVG edges */}
          <svg className="absolute inset-0 w-full h-full" viewBox="0 0 430 160" fill="none">
            {edges.map((e) => {
              const from = getCenter(e.from);
              const to = getCenter(e.to);
              const mx = (from.x + to.x) / 2;
              return (
                <g key={`${e.from}-${e.to}`}>
                  <path
                    d={`M${from.x},${from.y} C${mx},${from.y} ${mx},${to.y} ${to.x},${to.y}`}
                    stroke="rgba(6,182,212,0.15)"
                    strokeWidth="1.5"
                  />
                  <path
                    d={`M${from.x},${from.y} C${mx},${from.y} ${mx},${to.y} ${to.x},${to.y}`}
                    stroke="rgba(6,182,212,0.5)"
                    strokeWidth="1.5"
                    strokeDasharray="6 6"
                    className="animate-edge-flow"
                  />
                </g>
              );
            })}
          </svg>

          {/* Nodes */}
          {nodes.map((n, i) => (
            <div
              key={n.id}
              className="absolute animate-node-breathe"
              style={{
                left: n.x,
                top: n.y,
                width: 110,
                animationDelay: `${i * 500}ms`,
              }}
            >
              <div
                className="rounded-lg border px-3 py-2.5 backdrop-blur-sm"
                style={{
                  borderColor: `${n.color}30`,
                  background: `${n.color}08`,
                }}
              >
                <div className="flex items-center gap-1.5 mb-0.5">
                  <div
                    className="w-1.5 h-1.5 rounded-full"
                    style={{ background: n.color }}
                  />
                  <span className="text-[11px] font-semibold text-white/90">{n.label}</span>
                </div>
                <span className="text-[9px] text-slate-500">{n.sub}</span>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Glow under canvas */}
      <div className="absolute -bottom-6 left-1/2 -translate-x-1/2 w-3/4 h-12 bg-cyan-500/[0.06] blur-3xl rounded-full" />
    </div>
  );
}
