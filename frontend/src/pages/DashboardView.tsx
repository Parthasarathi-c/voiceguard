import {
  Activity,
  AlertTriangle,
  ArrowUpRight,
  Gauge,
  MessagesSquare,
  RefreshCw,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
} from 'lucide-react'
import { Link } from 'react-router-dom'

import { SeverityDonut, TrendChart } from '../components/Charts'
import { PageHeader } from '../components/PageHeader'
import { StatCard } from '../components/StatCard'
import { EmptyState } from '../components/States'
import { PolicyPerformanceList, RecentConversationsTable } from '../components/Tables'
import { formatNumber, formatPercent } from '../lib/format'
import type { DashboardOverview } from '../lib/types'

function EvaluationHealth({ overview }: { overview: DashboardOverview }) {
  const { summary } = overview
  const total = summary.total_conversations
  const statusRows = [
    { label: 'Safe', value: summary.safe_conversations, tone: 'bg-emerald-500' },
    { label: 'Flagged', value: summary.flagged_conversations, tone: 'bg-rose-500' },
    { label: 'Needs review', value: summary.needs_review_conversations, tone: 'bg-amber-400' },
    { label: 'Evaluation errors', value: summary.evaluation_errors, tone: 'bg-slate-400' },
  ]
  return (
    <div className="card">
      <div className="card-header">
        <div>
          <h2 className="text-sm font-bold text-slate-900">Evaluation health</h2>
          <p className="mt-0.5 text-xs text-slate-500">Coverage and provider status</p>
        </div>
        <Gauge className="h-4 w-4 text-slate-400" />
      </div>
      <div className="space-y-4 p-5">
        <div className="grid grid-cols-2 gap-3">
          <div className="rounded-xl bg-slate-50 p-3">
            <p className="text-[10px] font-semibold uppercase tracking-wider text-slate-400">
              Evaluated
            </p>
            <p className="mt-1 text-lg font-bold text-slate-900">
              {formatNumber(summary.evaluated_conversations)}
              <span className="ml-1 text-xs font-medium text-slate-400">/ {formatNumber(total)}</span>
            </p>
          </div>
          <div className="rounded-xl bg-slate-50 p-3">
            <p className="text-[10px] font-semibold uppercase tracking-wider text-slate-400">
              Avg risk
            </p>
            <p className="mt-1 text-lg font-bold text-slate-900">
              {summary.avg_risk_score.toFixed(1)}
            </p>
          </div>
        </div>

        <div className="space-y-2">
          {statusRows.map((row) => (
            <div key={row.label}>
              <div className="flex items-center justify-between text-[11px]">
                <span className="font-medium text-slate-600">{row.label}</span>
                <span className="font-mono text-slate-500">{row.value}</span>
              </div>
              <div className="mt-1 h-1.5 overflow-hidden rounded-full bg-slate-100">
                <div
                  className={`h-full rounded-full ${row.tone}`}
                  style={{ width: total ? `${(row.value / total) * 100}%` : '0%' }}
                />
              </div>
            </div>
          ))}
        </div>

        <div className="flex items-start gap-2 rounded-xl border border-violet-100 bg-violet-50/60 p-3">
          <Sparkles className="mt-0.5 h-3.5 w-3.5 shrink-0 text-violet-500" />
          <div className="text-[11px] leading-relaxed text-violet-800">
            <p className="font-semibold">
              Semantic LLM {summary.llm_enabled ? 'enabled' : 'disabled'}
            </p>
            <p className="mt-0.5 text-violet-700/80">
              {summary.llm_enabled
                ? `Provider success rate ${formatPercent(summary.llm_success_rate)}. Failures fail closed.`
                : 'Deterministic policies are authoritative. No API key required.'}
            </p>
          </div>
        </div>
      </div>
    </div>
  )
}

export function DashboardView({
  overview,
  onRefresh,
}: {
  overview: DashboardOverview
  onRefresh: () => void
}) {
  const { summary } = overview
  const criticalRate = summary.total_conversations
    ? (summary.critical_violations / summary.total_conversations) * 100
    : 0

  return (
    <div>
      <PageHeader
        eyebrow="Operations"
        title="Safety overview"
        description="Independent evaluation of every AI voice-agent conversation. Metrics are computed live from stored transcripts and findings."
        actions={
          <>
            <span className="hidden rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-medium text-slate-500 sm:inline-flex">
              Last {overview.trends.length} days
            </span>
            <button className="btn-secondary" onClick={onRefresh} type="button">
              <RefreshCw className="h-4 w-4" /> Refresh
            </button>
          </>
        }
      />

      {summary.total_conversations === 0 && (
        <div className="mb-6 flex flex-col items-start justify-between gap-3 rounded-2xl border border-brand-200 bg-brand-50/70 p-4 sm:flex-row sm:items-center">
          <div className="flex items-start gap-3">
            <ShieldCheck className="mt-0.5 h-5 w-5 text-brand-700" />
            <div>
              <p className="text-sm font-semibold text-brand-900">No conversations yet</p>
              <p className="text-xs text-brand-800/80">
                Submit a transcript to <span className="font-mono">POST /api/v1/conversations</span>{' '}
                or start the demo stack with synthetic seed data.
              </p>
            </div>
          </div>
          <Link className="btn-primary" to="/conversations">
            View ingestion <ArrowUpRight className="h-4 w-4" />
          </Link>
        </div>
      )}

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          label="Total conversations"
          value={formatNumber(summary.total_conversations)}
          hint={`${formatNumber(summary.evaluated_conversations)} fully evaluated · ${formatNumber(
            summary.evaluation_errors,
          )} evaluation errors`}
          icon={MessagesSquare}
          tone="brand"
        />
        <StatCard
          label="Violations detected"
          value={formatNumber(summary.violations_detected)}
          hint={`${formatNumber(summary.flagged_conversations)} flagged · ${formatNumber(
            summary.needs_review_conversations,
          )} awaiting review`}
          icon={ShieldAlert}
          tone="warning"
        />
        <StatCard
          label="Critical violations"
          value={formatNumber(summary.critical_violations)}
          hint={`${criticalRate.toFixed(1)}% of all processed conversations`}
          icon={AlertTriangle}
          tone="danger"
        />
        <StatCard
          label="Safety rate"
          value={formatPercent(summary.safety_rate)}
          hint={`${formatNumber(summary.safe_conversations)} safe of ${formatNumber(
            summary.evaluated_conversations,
          )} evaluated conversations`}
          icon={ShieldCheck}
          tone="brand"
        />
      </div>

      <div className="mt-5 grid gap-5 xl:grid-cols-3">
        <div className="card xl:col-span-2">
          <div className="card-header">
            <div>
              <h2 className="text-sm font-bold text-slate-900">Violation trends</h2>
              <p className="mt-0.5 text-xs text-slate-500">
                Daily call volume against detected and critical violations
              </p>
            </div>
            <Activity className="h-4 w-4 text-slate-400" />
          </div>
          <TrendChart data={overview.trends} />
        </div>

        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="text-sm font-bold text-slate-900">Severity distribution</h2>
              <p className="mt-0.5 text-xs text-slate-500">All stored findings by severity</p>
            </div>
          </div>
          <SeverityDonut data={overview.severity_distribution} />
        </div>
      </div>

      <div className="mt-5 grid gap-5 xl:grid-cols-3">
        <div className="card xl:col-span-2">
          <div className="card-header">
            <div>
              <h2 className="text-sm font-bold text-slate-900">Policy performance</h2>
              <p className="mt-0.5 text-xs text-slate-500">
                Findings and affected conversations per active policy version
              </p>
            </div>
            <Link
              to="/policies"
              className="text-xs font-semibold text-brand-700 hover:text-brand-800"
            >
              View policies
            </Link>
          </div>
          <PolicyPerformanceList items={overview.policy_performance} />
        </div>
        <EvaluationHealth overview={overview} />
      </div>

      <div className="card mt-5">
        <div className="card-header">
          <div>
            <h2 className="text-sm font-bold text-slate-900">Recent flagged conversations</h2>
            <p className="mt-0.5 text-xs text-slate-500">
              Newest conversations requiring attention
            </p>
          </div>
          <Link
            to="/conversations"
            className="text-xs font-semibold text-brand-700 hover:text-brand-800"
          >
            All conversations
          </Link>
        </div>
        {overview.recent.length === 0 ? (
          <EmptyState
            title="Nothing needs attention"
            description="No flagged, review, or evaluation-error conversations are stored."
          />
        ) : (
          <RecentConversationsTable items={overview.recent} />
        )}
      </div>
    </div>
  )
}
