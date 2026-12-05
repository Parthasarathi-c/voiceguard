import { ChevronLeft, ChevronRight, ExternalLink } from 'lucide-react'
import { Link } from 'react-router-dom'

import { formatDateTime, formatNumber, riskTone, severityDot } from '../lib/format'
import type {
  ConversationSummary,
  PolicyPerformance,
  RecentConversation,
} from '../lib/types'
import { SeverityBadge, StatusBadge } from './Badges'
import { EmptyState } from './States'

function RiskScore({ score }: { score: number }) {
  const width = Math.min(100, Math.max(0, score))
  return (
    <div className="flex items-center gap-2">
      <div className="h-1.5 w-16 overflow-hidden rounded-full bg-slate-100">
        <div
          className={`h-full rounded-full ${
            width >= 80 ? 'bg-rose-500' : width >= 50 ? 'bg-orange-500' : 'bg-amber-400'
          }`}
          style={{ width: `${width}%` }}
        />
      </div>
      <span className={`font-mono text-xs font-semibold ${riskTone(score)}`}>
        {score.toFixed(0)}
      </span>
    </div>
  )
}

export function RecentConversationsTable({ items }: { items: RecentConversation[] }) {
  if (items.length === 0) {
    return (
      <EmptyState
        title="No flagged conversations"
        description="Conversations that need attention will appear here."
      />
    )
  }
  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[760px] border-collapse">
        <thead className="table-head">
          <tr>
            <th className="px-5 py-3">Conversation</th>
            <th className="px-4 py-3">Agent</th>
            <th className="px-4 py-3">Status</th>
            <th className="px-4 py-3">Severity</th>
            <th className="px-4 py-3">Risk</th>
            <th className="px-4 py-3">Started</th>
            <th className="px-5 py-3 text-right">Investigate</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-100">
          {items.map((item) => (
            <tr key={item.id} className="group transition hover:bg-slate-50/70">
              <td className="px-5 py-3.5">
                <Link
                  to={`/conversations/${item.id}`}
                  className="font-mono text-[12px] font-semibold text-slate-800 hover:text-brand-700"
                >
                  {item.event_id}
                </Link>
                <p className="mt-0.5 text-[11px] text-slate-400">
                  {item.finding_count} finding{item.finding_count === 1 ? '' : 's'}
                </p>
              </td>
              <td className="table-cell text-xs">{item.agent_id}</td>
              <td className="table-cell">
                <StatusBadge status={item.status} />
              </td>
              <td className="table-cell">
                <SeverityBadge severity={item.severity} />
              </td>
              <td className="table-cell">
                <RiskScore score={item.risk_score} />
              </td>
              <td className="table-cell text-xs text-slate-500">
                {formatDateTime(item.started_at)}
              </td>
              <td className="px-5 py-3.5 text-right">
                <Link
                  to={`/conversations/${item.id}`}
                  className="inline-flex items-center gap-1 text-xs font-semibold text-brand-700 hover:text-brand-800"
                >
                  Open <ExternalLink className="h-3 w-3" />
                </Link>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

export function ConversationTable({ items }: { items: ConversationSummary[] }) {
  if (items.length === 0) {
    return (
      <EmptyState
        title="No conversations match these filters"
        description="Try a broader search, a different status, or submit a transcript through the API."
      />
    )
  }
  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[900px] border-collapse">
        <thead className="table-head">
          <tr>
            <th className="px-5 py-3">Event</th>
            <th className="px-4 py-3">Agent</th>
            <th className="px-4 py-3">Status</th>
            <th className="px-4 py-3">Severity</th>
            <th className="px-4 py-3">Findings</th>
            <th className="px-4 py-3">Risk</th>
            <th className="px-4 py-3">LLM</th>
            <th className="px-4 py-3">Started</th>
            <th className="px-5 py-3" />
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-100">
          {items.map((item) => (
            <tr key={item.id} className="transition hover:bg-slate-50/70">
              <td className="px-5 py-3.5">
                <Link
                  to={`/conversations/${item.id}`}
                  className="font-mono text-[12px] font-semibold text-slate-800 hover:text-brand-700"
                >
                  {item.event_id}
                </Link>
                <p className="mt-0.5 text-[11px] text-slate-400">
                  {item.external_id ?? 'No external ID'}
                </p>
              </td>
              <td className="table-cell text-xs">{item.agent_id}</td>
              <td className="table-cell">
                <StatusBadge status={item.status} />
              </td>
              <td className="table-cell">
                <SeverityBadge severity={item.severity} />
              </td>
              <td className="table-cell">
                <span className="font-semibold text-slate-800">{item.finding_count}</span>
                {item.prompt_injection_detected && (
                  <span className="ml-2 rounded bg-violet-50 px-1.5 py-0.5 text-[10px] font-semibold text-violet-700">
                    Injection
                  </span>
                )}
              </td>
              <td className="table-cell">
                <RiskScore score={item.risk_score} />
              </td>
              <td className="table-cell">
                <span
                  className={`text-[11px] font-semibold ${
                    item.llm_status === 'failed'
                      ? 'text-rose-600'
                      : item.llm_status === 'succeeded'
                        ? 'text-violet-600'
                        : 'text-slate-400'
                  }`}
                >
                  {item.llm_status}
                </span>
              </td>
              <td className="table-cell text-xs text-slate-500">
                {formatDateTime(item.started_at)}
              </td>
              <td className="px-5 py-3.5 text-right">
                <Link
                  to={`/conversations/${item.id}`}
                  className="text-xs font-semibold text-brand-700 hover:text-brand-800"
                >
                  Investigate
                </Link>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

export function Pagination({
  page,
  pages,
  total,
  onPageChange,
}: {
  page: number
  pages: number
  total: number
  onPageChange: (page: number) => void
}) {
  return (
    <div className="flex flex-col items-center justify-between gap-3 border-t border-slate-100 px-5 py-4 sm:flex-row">
      <p className="text-xs text-slate-500">
        Showing page <span className="font-semibold text-slate-700">{page}</span> of{' '}
        <span className="font-semibold text-slate-700">{pages}</span> ·{' '}
        {formatNumber(total)} conversation{total === 1 ? '' : 's'}
      </p>
      <div className="flex items-center gap-2">
        <button
          className="btn-secondary !px-2.5 !py-1.5"
          disabled={page <= 1}
          onClick={() => onPageChange(page - 1)}
          type="button"
          aria-label="Previous page"
        >
          <ChevronLeft className="h-4 w-4" />
        </button>
        <button
          className="btn-secondary !px-2.5 !py-1.5"
          disabled={page >= pages}
          onClick={() => onPageChange(page + 1)}
          type="button"
          aria-label="Next page"
        >
          <ChevronRight className="h-4 w-4" />
        </button>
      </div>
    </div>
  )
}

export function PolicyPerformanceList({ items }: { items: PolicyPerformance[] }) {
  if (items.length === 0) {
    return (
      <EmptyState
        title="No active policies"
        description="Policy performance appears after the catalog is seeded."
      />
    )
  }
  const maxFindings = Math.max(1, ...items.map((item) => item.findings_count))
  return (
    <div className="divide-y divide-slate-100">
      {items.map((item) => (
        <div key={item.policy_key} className="px-5 py-3.5">
          <div className="flex items-start justify-between gap-3">
            <div className="min-w-0">
              <div className="flex items-center gap-2">
                <span
                  className={`h-1.5 w-1.5 shrink-0 rounded-full ${severityDot[item.default_severity]}`}
                />
                <p className="truncate text-[13px] font-semibold text-slate-800">{item.title}</p>
                <span className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[10px] text-slate-500">
                  v{item.version}
                </span>
              </div>
              <p className="mt-0.5 truncate font-mono text-[10px] text-slate-400">
                {item.policy_key}
              </p>
            </div>
            <div className="shrink-0 text-right">
              <p className="text-sm font-bold text-slate-800">{item.findings_count}</p>
              <p className="text-[10px] uppercase tracking-wider text-slate-400">hits</p>
            </div>
          </div>
          <div className="mt-2 flex items-center gap-3">
            <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-slate-100">
              <div
                className="h-full rounded-full bg-gradient-to-r from-brand-400 to-brand-600"
                style={{ width: `${(item.findings_count / maxFindings) * 100}%` }}
              />
            </div>
            <span className="w-12 text-right text-[10px] text-slate-500">
              {item.share_of_findings.toFixed(1)}%
            </span>
          </div>
          <div className="mt-1.5 flex items-center gap-3 text-[10px] text-slate-400">
            <span>{item.conversations_affected} conversations</span>
            <span>·</span>
            <span>{item.critical_findings} critical</span>
            <span>·</span>
            <span>avg confidence {(item.avg_confidence * 100).toFixed(0)}%</span>
          </div>
        </div>
      ))}
    </div>
  )
}
