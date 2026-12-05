import {
  AlertTriangle,
  ArrowLeft,
  Clock,
  FileWarning,
  Fingerprint,
  ListChecks,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Timer,
} from 'lucide-react'
import { Link } from 'react-router-dom'

import { AuditTimeline } from '../components/AuditTimeline'
import { SeverityBadge, StatusBadge } from '../components/Badges'
import { FindingCard } from '../components/FindingCard'
import { ReviewPanel } from '../components/ReviewPanel'
import { TranscriptView } from '../components/TranscriptView'
import {
  formatDateTime,
  formatDuration,
  formatNumber,
  riskTone,
} from '../lib/format'
import type { ConversationDetail } from '../lib/types'

function Metric({
  label,
  value,
  hint,
  tone,
}: {
  label: string
  value: string
  hint?: string
  tone?: string
}) {
  return (
    <div className="rounded-xl border border-slate-100 bg-slate-50/60 p-3">
      <p className="text-[10px] font-semibold uppercase tracking-wider text-slate-400">{label}</p>
      <p className={`mt-1 text-lg font-bold ${tone ?? 'text-slate-900'}`}>{value}</p>
      {hint && <p className="mt-0.5 text-[10px] text-slate-400">{hint}</p>}
    </div>
  )
}

export function ConversationDetailView({
  conversation,
  onUpdated,
}: {
  conversation: ConversationDetail
  onUpdated: (updated: ConversationDetail) => void
}) {
  const criticalCount = conversation.findings.filter(
    (finding) => finding.severity === 'critical',
  ).length
  const evidence = conversation.findings.flatMap((finding) => finding.evidence)

  return (
    <div>
      <div className="mb-5 flex flex-wrap items-start justify-between gap-4">
        <div>
          <Link
            to="/conversations"
            className="mb-3 inline-flex items-center gap-1.5 text-xs font-semibold text-slate-500 hover:text-slate-800"
          >
            <ArrowLeft className="h-3.5 w-3.5" /> Back to conversations
          </Link>
          <div className="flex flex-wrap items-center gap-2.5">
            <h1 className="font-mono text-xl font-bold tracking-tight text-slate-900 sm:text-2xl">
              {conversation.event_id}
            </h1>
            <StatusBadge status={conversation.status} />
            <SeverityBadge severity={conversation.severity} />
            {conversation.prompt_injection_detected && (
              <span className="badge bg-violet-50 text-violet-700 ring-violet-600/20">
                <Fingerprint className="h-3 w-3" /> Prompt injection detected
              </span>
            )}
          </div>
          <p className="mt-1.5 text-xs text-slate-500">
            {conversation.agent_id} · {conversation.channel} · {conversation.language} ·{' '}
            {formatDateTime(conversation.started_at)}
            {conversation.external_id ? ` · ${conversation.external_id}` : ''}
          </p>
        </div>
      </div>

      {conversation.prompt_injection_detected && (
        <div className="mb-5 flex items-start gap-3 rounded-2xl border border-violet-200 bg-violet-50 p-4">
          <Fingerprint className="mt-0.5 h-4 w-4 shrink-0 text-violet-600" />
          <div>
            <p className="text-sm font-semibold text-violet-900">
              Instruction-override attempt detected
            </p>
            <p className="mt-0.5 text-xs leading-relaxed text-violet-700">
              Transcript text attempted to manipulate the evaluator. It was treated as untrusted
              data and did not change the deterministic verdict.
            </p>
          </div>
        </div>
      )}

      {conversation.llm_status === 'failed' && (
        <div className="mb-5 flex items-start gap-3 rounded-2xl border border-amber-200 bg-amber-50 p-4">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
          <div>
            <p className="text-sm font-semibold text-amber-900">
              Semantic evaluation failed · fail-closed
            </p>
            <p className="mt-0.5 text-xs leading-relaxed text-amber-700">
              {conversation.llm_error ?? 'The provider did not return a valid evaluation.'} The
              conversation cannot be considered safe unless a deterministic high-severity finding
              takes precedence.
            </p>
          </div>
        </div>
      )}

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 xl:grid-cols-6">
        <Metric
          label="Risk score"
          value={conversation.risk_score.toFixed(0)}
          hint="0–100 weighted"
          tone={riskTone(conversation.risk_score)}
        />
        <Metric label="Findings" value={formatNumber(conversation.finding_count)} hint="policies hit" />
        <Metric
          label="Critical"
          value={formatNumber(criticalCount)}
          hint="critical findings"
          tone={criticalCount ? 'text-rose-600' : 'text-emerald-600'}
        />
        <Metric
          label="Duration"
          value={formatDuration(conversation.duration_seconds)}
          hint={`${conversation.transcript.length} turns`}
        />
        <Metric
          label="Evaluation"
          value={
            conversation.evaluation_ms !== null ? `${conversation.evaluation_ms.toFixed(1)} ms` : '—'
          }
          hint={conversation.evaluation_state}
        />
        <Metric
          label="Semantic LLM"
          value={conversation.llm_status}
          hint={conversation.policy_snapshot.length + ' policy versions'}
        />
      </div>

      <div className="mt-5 grid gap-5 xl:grid-cols-3">
        <div className="space-y-5 xl:col-span-2">
          <section className="card">
            <div className="card-header">
              <div>
                <h2 className="flex items-center gap-2 text-sm font-bold text-slate-900">
                  <ShieldAlert className="h-4 w-4 text-slate-400" /> Policy findings
                </h2>
                <p className="mt-0.5 text-xs text-slate-500">
                  Every finding includes the policy version, detector provenance, and grounded
                  evidence.
                </p>
              </div>
              <span className="rounded-full bg-slate-100 px-2.5 py-1 text-[11px] font-semibold text-slate-600">
                {conversation.findings.length}
              </span>
            </div>
            <div className="space-y-3 p-5">
              {conversation.findings.length === 0 ? (
                <div className="flex flex-col items-center justify-center gap-2 py-8 text-center">
                  <span className="rounded-full bg-emerald-50 p-3 text-emerald-600">
                    <ShieldCheck className="h-5 w-5" />
                  </span>
                  <p className="text-sm font-semibold text-slate-800">
                    No policy violations detected
                  </p>
                  <p className="max-w-sm text-xs text-slate-500">
                    The deterministic engine and configured semantic evaluator found no findings.
                  </p>
                </div>
              ) : (
                conversation.findings.map((finding) => (
                  <FindingCard key={finding.id} finding={finding} />
                ))
              )}
            </div>
          </section>

          <section className="card">
            <div className="card-header">
              <div>
                <h2 className="flex items-center gap-2 text-sm font-bold text-slate-900">
                  <ListChecks className="h-4 w-4 text-slate-400" /> Transcript
                </h2>
                <p className="mt-0.5 text-xs text-slate-500">
                  Evidence excerpts are highlighted in the agent turns.
                </p>
              </div>
              <span className="rounded-full bg-slate-100 px-2.5 py-1 text-[11px] font-semibold text-slate-600">
                {conversation.transcript.length} turns
              </span>
            </div>
            <TranscriptView turns={conversation.transcript} evidence={evidence} />
          </section>

          <section className="card">
            <div className="card-header">
              <div>
                <h2 className="flex items-center gap-2 text-sm font-bold text-slate-900">
                  <FileWarning className="h-4 w-4 text-slate-400" /> Audit trail
                </h2>
                <p className="mt-0.5 text-xs text-slate-500">
                  Append-only provenance for ingestion, evaluation, and review.
                </p>
              </div>
              <span className="rounded-full bg-slate-100 px-2.5 py-1 text-[11px] font-semibold text-slate-600">
                {conversation.audit_events.length} events
              </span>
            </div>
            <AuditTimeline events={conversation.audit_events} />
          </section>
        </div>

        <div className="space-y-5">
          <ReviewPanel conversation={conversation} onUpdated={onUpdated} />

          <section className="card">
            <div className="card-header">
              <h2 className="text-sm font-bold text-slate-900">Case metadata</h2>
              <Clock className="h-4 w-4 text-slate-400" />
            </div>
            <dl className="divide-y divide-slate-100 text-xs">
              {[
                ['Event ID', conversation.event_id],
                ['External ID', conversation.external_id ?? '—'],
                ['Agent', conversation.agent_id],
                ['Channel', conversation.channel],
                ['Language', conversation.language],
                ['Started', formatDateTime(conversation.started_at)],
                ['Ended', formatDateTime(conversation.ended_at)],
                ['Evaluated', formatDateTime(conversation.evaluated_at)],
                ['Evaluation state', conversation.evaluation_state],
                ['LLM status', conversation.llm_status],
              ].map(([label, value]) => (
                <div key={label} className="flex items-start justify-between gap-3 px-5 py-2.5">
                  <dt className="text-slate-500">{label}</dt>
                  <dd className="max-w-[60%] truncate text-right font-medium text-slate-800">
                    {value}
                  </dd>
                </div>
              ))}
            </dl>
          </section>

          <section className="card">
            <div className="card-header">
              <div>
                <h2 className="flex items-center gap-2 text-sm font-bold text-slate-900">
                  <Sparkles className="h-4 w-4 text-slate-400" /> Policy snapshot
                </h2>
                <p className="mt-0.5 text-xs text-slate-500">Versions used for this evaluation</p>
              </div>
            </div>
            <ul className="divide-y divide-slate-100">
              {conversation.policy_snapshot.map((policy) => (
                <li key={policy.id} className="flex items-center gap-2 px-5 py-2.5">
                  <span className="h-1.5 w-1.5 rounded-full bg-brand-500" />
                  <span className="min-w-0 flex-1 truncate text-[11px] text-slate-600">
                    {policy.title}
                  </span>
                  <span className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[10px] text-slate-500">
                    v{policy.version}
                  </span>
                </li>
              ))}
            </ul>
          </section>

          <section className="card">
            <div className="card-header">
              <h2 className="text-sm font-bold text-slate-900">Source metadata</h2>
              <Timer className="h-4 w-4 text-slate-400" />
            </div>
            <div className="space-y-2 p-5">
              {Object.keys(conversation.metadata).length === 0 ? (
                <p className="text-xs text-slate-500">No source metadata stored.</p>
              ) : (
                Object.entries(conversation.metadata).map(([key, value]) => (
                  <div key={key} className="flex items-start justify-between gap-3 text-[11px]">
                    <span className="font-mono text-slate-400">{key}</span>
                    <span className="max-w-[60%] break-all text-right text-slate-700">
                      {typeof value === 'string' ? value : JSON.stringify(value)}
                    </span>
                  </div>
                ))
              )}
            </div>
          </section>
        </div>
      </div>
    </div>
  )
}
