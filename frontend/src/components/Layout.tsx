import {
  Activity,
  CircleDot,
  LayoutDashboard,
  MessagesSquare,
  ScrollText,
  ShieldCheck,
  Sparkles,
} from 'lucide-react'
import { NavLink, Outlet } from 'react-router-dom'

import { api } from '../lib/api'
import { useApi } from '../lib/useApi'

const navigation = [
  { to: '/', label: 'Overview', icon: LayoutDashboard, end: true },
  { to: '/conversations', label: 'Conversations', icon: MessagesSquare, end: false },
  { to: '/policies', label: 'Policies', icon: ScrollText, end: false },
]

function Brand() {
  return (
    <div className="flex items-center gap-3">
      <div className="relative flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-brand-400 to-brand-600 text-white shadow-lg shadow-brand-900/30">
        <ShieldCheck className="h-5 w-5" />
        <span className="absolute -right-0.5 -top-0.5 h-2.5 w-2.5 rounded-full border-2 border-ink-900 bg-emerald-400" />
      </div>
      <div>
        <p className="text-[15px] font-bold tracking-tight text-white">VoiceGuard</p>
        <p className="text-[10px] font-medium uppercase tracking-[0.2em] text-slate-400">
          Safety Intelligence
        </p>
      </div>
    </div>
  )
}

function NavItems({ compact = false }: { compact?: boolean }) {
  return (
    <>
      {navigation.map((item) => {
        const Icon = item.icon
        return (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.end}
            className={({ isActive }) =>
              [
                'group flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition',
                compact ? 'whitespace-nowrap' : '',
                isActive
                  ? 'bg-white/10 text-white shadow-inner ring-1 ring-white/10'
                  : 'text-slate-400 hover:bg-white/5 hover:text-slate-100',
              ].join(' ')
            }
          >
            <Icon className="h-[18px] w-[18px] shrink-0" />
            {item.label}
          </NavLink>
        )
      })}
    </>
  )
}

function SystemStatus() {
  const { data, error, loading } = useApi('layout-meta', api.meta)
  const online = !error && !loading
  return (
    <div className="rounded-xl border border-white/10 bg-white/[0.04] p-3">
      <div className="flex items-center gap-2 text-xs font-semibold text-slate-300">
        <Activity className="h-3.5 w-3.5 text-brand-400" />
        System status
      </div>
      <div className="mt-2 space-y-1.5 text-[11px] text-slate-400">
        <div className="flex items-center justify-between">
          <span>API</span>
          <span className="flex items-center gap-1.5 text-slate-200">
            <CircleDot
              className={`h-3 w-3 ${online ? 'text-emerald-400' : 'text-rose-400'}`}
            />
            {loading ? 'Checking' : online ? 'Connected' : 'Unavailable'}
          </span>
        </div>
        <div className="flex items-center justify-between">
          <span>Semantic LLM</span>
          <span className="flex items-center gap-1.5 text-slate-200">
            <Sparkles className="h-3 w-3 text-violet-400" />
            {data?.llm_enabled ? data.llm_model ?? 'Enabled' : 'Disabled'}
          </span>
        </div>
        <div className="flex items-center justify-between">
          <span>Version</span>
          <span className="font-mono text-slate-300">v{data?.version ?? '0.1.0'}</span>
        </div>
      </div>
    </div>
  )
}

export function Layout() {
  return (
    <div className="min-h-screen bg-slate-50 lg:flex">
      <aside className="hidden w-64 shrink-0 flex-col justify-between bg-gradient-to-b from-ink-900 via-ink-900 to-ink-950 px-4 py-5 lg:flex">
        <div>
          <Brand />
          <p className="mt-6 px-3 text-[10px] font-semibold uppercase tracking-[0.18em] text-slate-500">
            Monitoring
          </p>
          <nav className="mt-2 space-y-1">
            <NavItems />
          </nav>
        </div>
        <div className="space-y-3">
          <SystemStatus />
          <p className="px-1 text-[10px] leading-relaxed text-slate-500">
            Independent verification layer. Deterministic policies always run first.
          </p>
        </div>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <div className="flex items-center justify-between gap-4 bg-ink-900 px-4 py-3 lg:hidden">
          <Brand />
          <span className="flex items-center gap-1.5 rounded-full bg-emerald-400/10 px-2.5 py-1 text-[10px] font-semibold text-emerald-300 ring-1 ring-emerald-400/20">
            <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" /> Live
          </span>
        </div>
        <div className="flex gap-1 overflow-x-auto bg-ink-900 px-3 pb-3 lg:hidden">
          <NavItems compact />
        </div>

        <header className="sticky top-0 z-20 border-b border-slate-200/80 bg-white/85 backdrop-blur">
          <div className="flex items-center justify-between px-4 py-3 sm:px-6 lg:px-8">
            <div className="flex items-center gap-2 text-xs text-slate-500">
              <span className="hidden items-center gap-1.5 rounded-full bg-emerald-50 px-2.5 py-1 font-semibold text-emerald-700 ring-1 ring-emerald-600/20 sm:inline-flex">
                <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" /> Monitoring active
              </span>
              <span className="hidden sm:inline">Independent evaluation pipeline</span>
            </div>
            <div className="flex items-center gap-3 text-xs text-slate-500">
              <span className="font-mono text-[11px] text-slate-400">
                {new Date().toLocaleDateString('en-US', {
                  weekday: 'short',
                  month: 'short',
                  day: 'numeric',
                })}
              </span>
              <span className="h-7 w-7 rounded-full bg-gradient-to-br from-slate-200 to-slate-300 ring-1 ring-slate-300" />
            </div>
          </div>
        </header>

        <main className="mx-auto w-full max-w-[1440px] flex-1 px-4 py-6 sm:px-6 lg:px-8">
          <Outlet />
        </main>
        <footer className="border-t border-slate-200/70 px-4 py-4 text-center text-[11px] text-slate-400 sm:px-6 lg:px-8">
          VoiceGuard · Yubi Engineering Campus Challenge · All metrics are computed from stored
          evaluation data.
        </footer>
      </div>
    </div>
  )
}
