import type { ConversationStatus, Severity } from '../lib/types'
import { severityLabel, severityStyles, statusLabel, statusStyles } from '../lib/format'

export function SeverityBadge({
  severity,
  withDot = true,
}: {
  severity: Severity | null
  withDot?: boolean
}) {
  if (!severity) {
    return (
      <span className="badge bg-slate-50 text-slate-500 ring-slate-200">
        <span className="h-1.5 w-1.5 rounded-full bg-slate-300" />
        None
      </span>
    )
  }
  const dot: Record<Severity, string> = {
    critical: 'bg-rose-500',
    high: 'bg-orange-500',
    medium: 'bg-amber-400',
    low: 'bg-sky-500',
  }
  return (
    <span className={`badge ${severityStyles[severity]}`}>
      {withDot && <span className={`h-1.5 w-1.5 rounded-full ${dot[severity]}`} />}
      {severityLabel(severity)}
    </span>
  )
}

export function StatusBadge({ status }: { status: ConversationStatus }) {
  const dot: Record<ConversationStatus, string> = {
    safe: 'bg-emerald-500',
    flagged: 'bg-rose-500',
    needs_review: 'bg-amber-400',
    evaluation_error: 'bg-slate-400',
  }
  return (
    <span className={`badge ${statusStyles[status]}`}>
      <span className={`h-1.5 w-1.5 rounded-full ${dot[status]}`} />
      {statusLabel(status)}
    </span>
  )
}

export function DetectorBadge({ detector }: { detector: string }) {
  const isLLM = detector === 'llm'
  return (
    <span
      className={`badge ${
        isLLM
          ? 'bg-violet-50 text-violet-700 ring-violet-600/20'
          : 'bg-slate-100 text-slate-600 ring-slate-500/15'
      }`}
    >
      {isLLM ? 'LLM' : 'Rules'}
    </span>
  )
}
