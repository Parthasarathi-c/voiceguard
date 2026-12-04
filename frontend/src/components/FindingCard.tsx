import { Quote, ShieldAlert } from 'lucide-react'

import { severityStyles } from '../lib/format'
import type { Finding } from '../lib/types'
import { DetectorBadge, SeverityBadge } from './Badges'

export function FindingCard({ finding }: { finding: Finding }) {
  return (
    <article
      className={`rounded-2xl border bg-white p-4 ring-1 ring-inset ${
        finding.severity === 'critical'
          ? 'border-rose-200 ring-rose-100'
          : finding.severity === 'high'
            ? 'border-orange-200 ring-orange-100'
            : 'border-slate-200 ring-slate-100'
      }`}
    >
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-start gap-3">
          <span className={`rounded-xl p-2 ${severityStyles[finding.severity]}`}>
            <ShieldAlert className="h-4 w-4" />
          </span>
          <div>
            <p className="text-sm font-bold text-slate-900">{finding.policy_title}</p>
            <p className="mt-0.5 text-xs text-slate-500">{finding.title}</p>
          </div>
        </div>
        <SeverityBadge severity={finding.severity} />
      </div>

      <p className="mt-3 text-[13px] leading-relaxed text-slate-600">{finding.description}</p>

      <div className="mt-3 space-y-2">
        {finding.evidence.map((item, index) => (
          <div
            key={`${item.turn_index}-${index}`}
            className="rounded-xl border border-slate-100 bg-slate-50/70 px-3 py-2"
          >
            <div className="mb-1 flex items-center gap-2 text-[10px] font-semibold uppercase tracking-wider text-slate-400">
              <Quote className="h-3 w-3" />
              Turn #{item.turn_index} · {item.speaker}
              {item.rule_id && (
                <span className="rounded bg-white px-1.5 py-0.5 font-mono text-[9px] text-slate-500 ring-1 ring-slate-200">
                  {item.rule_id}
                </span>
              )}
            </div>
            <p className="text-[12px] leading-relaxed text-slate-700">“{item.quote}”</p>
          </div>
        ))}
      </div>

      <div className="mt-3 flex flex-wrap items-center gap-1.5">
        {finding.detectors.map((detector) => (
          <DetectorBadge key={detector} detector={detector} />
        ))}
        <span className="badge bg-slate-50 text-slate-500 ring-slate-200">
          v{finding.policy_version}
        </span>
        <span className="badge bg-slate-50 text-slate-500 ring-slate-200">
          confidence {(finding.confidence * 100).toFixed(0)}%
        </span>
        {finding.rule_ids.map((rule) => (
          <span
            key={rule}
            className="rounded-md bg-white px-1.5 py-0.5 font-mono text-[10px] text-slate-500 ring-1 ring-slate-200"
          >
            {rule}
          </span>
        ))}
      </div>
    </article>
  )
}
