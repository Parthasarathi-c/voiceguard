import { ChevronDown, ScrollText, ShieldCheck } from 'lucide-react'

import { SeverityBadge } from '../components/Badges'
import { PageHeader } from '../components/PageHeader'
import { EmptyState } from '../components/States'
import type { Policy } from '../lib/types'

function PolicyCard({ policy }: { policy: Policy }) {
  return (
    <article
      className={`card overflow-hidden transition ${
        policy.active ? '' : 'opacity-60 grayscale-[0.15]'
      }`}
    >
      <div className="border-b border-slate-100 p-5">
        <div className="flex items-start justify-between gap-3">
          <div className="flex items-start gap-3">
            <span className="rounded-xl bg-slate-100 p-2.5 text-slate-500">
              <ScrollText className="h-4 w-4" />
            </span>
            <div>
              <h2 className="text-sm font-bold text-slate-900">{policy.title}</h2>
              <p className="mt-0.5 font-mono text-[10px] text-slate-400">{policy.key}</p>
            </div>
          </div>
          <div className="flex shrink-0 flex-col items-end gap-1.5">
            {policy.active ? (
              <span className="badge bg-emerald-50 text-emerald-700 ring-emerald-600/20">
                <ShieldCheck className="h-3 w-3" /> Active
              </span>
            ) : (
              <span className="badge bg-slate-100 text-slate-500 ring-slate-500/15">Inactive</span>
            )}
            <span className="font-mono text-[10px] text-slate-400">v{policy.version}</span>
          </div>
        </div>
        <p className="mt-3 text-[13px] leading-relaxed text-slate-600">{policy.description}</p>
        <div className="mt-3 flex flex-wrap items-center gap-1.5">
          <SeverityBadge severity={policy.default_severity} />
          <span className="badge bg-slate-50 text-slate-500 ring-slate-200">{policy.category}</span>
          <span className="badge bg-slate-50 text-slate-500 ring-slate-200">
            {policy.definition.rules.length} rules
          </span>
          {policy.definition.consent_patterns && policy.definition.consent_patterns.length > 0 && (
            <span className="badge bg-brand-50 text-brand-700 ring-brand-600/20">
              Consent-aware
            </span>
          )}
        </div>
      </div>
      <details className="group">
        <summary className="flex cursor-pointer list-none items-center justify-between px-5 py-3 text-[11px] font-semibold uppercase tracking-wider text-slate-500 hover:bg-slate-50">
          Detector rules
          <ChevronDown className="h-3.5 w-3.5 transition group-open:rotate-180" />
        </summary>
        <ul className="divide-y divide-slate-100 border-t border-slate-100">
          {policy.definition.rules.map((rule) => (
            <li key={rule.id} className="px-5 py-3">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <p className="text-[12px] font-semibold text-slate-800">{rule.title}</p>
                  <p className="mt-0.5 text-[11px] leading-relaxed text-slate-500">
                    {rule.description}
                  </p>
                </div>
                <SeverityBadge severity={rule.severity} withDot={false} />
              </div>
              <div className="mt-1.5 flex flex-wrap items-center gap-2">
                <code className="max-w-full overflow-x-auto rounded bg-slate-50 px-1.5 py-0.5 font-mono text-[9px] text-slate-500 ring-1 ring-slate-100">
                  {rule.id}
                </code>
                {rule.requires_consent && (
                  <span className="rounded bg-amber-50 px-1.5 py-0.5 text-[9px] font-semibold text-amber-700">
                    consent required
                  </span>
                )}
                <span className="text-[9px] text-slate-400">
                  confidence {(rule.confidence * 100).toFixed(0)}%
                </span>
              </div>
            </li>
          ))}
        </ul>
      </details>
    </article>
  )
}

export function PoliciesView({ policies }: { policies: Policy[] }) {
  const active = policies.filter((policy) => policy.active)
  const totalRules = active.reduce((sum, policy) => sum + policy.definition.rules.length, 0)
  return (
    <div>
      <PageHeader
        eyebrow="Governance"
        title="Policy catalog"
        description="Immutable, versioned policies evaluated on every transcript. Deterministic rules run first; semantic evaluation can only add or raise findings."
        actions={
          <span className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-medium text-slate-500">
            {active.length} active policies · {totalRules} rules
          </span>
        }
      />
      {policies.length === 0 ? (
        <EmptyState
          title="No policies configured"
          description="The policy catalog is seeded automatically at application startup."
        />
      ) : (
        <div className="grid gap-5 xl:grid-cols-2">
          {policies.map((policy) => (
            <PolicyCard key={`${policy.key}-${policy.version}`} policy={policy} />
          ))}
        </div>
      )}
    </div>
  )
}
