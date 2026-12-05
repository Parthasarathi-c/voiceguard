import { ChevronDown } from 'lucide-react'

import { formatDateTime } from '../lib/format'
import type { AuditEvent } from '../lib/types'

const eventTone: Record<string, string> = {
  ingested: 'bg-slate-400',
  deterministic_evaluation: 'bg-brand-500',
  llm_evaluation: 'bg-violet-500',
  prompt_injection_detected: 'bg-rose-500',
  status_assigned: 'bg-sky-500',
  status_changed: 'bg-amber-500',
}

function humanize(value: string): string {
  return value.replace(/_/g, ' ').replace(/\b\w/g, (char) => char.toUpperCase())
}

export function AuditTimeline({ events }: { events: AuditEvent[] }) {
  if (events.length === 0) {
    return <p className="p-5 text-sm text-slate-500">No audit events recorded.</p>
  }
  return (
    <ol className="relative space-y-4 p-5 pl-9">
      <span className="absolute bottom-6 left-[26px] top-6 w-px bg-slate-200" aria-hidden />
      {events.map((event) => (
        <li key={event.id} className="relative">
          <span
            className={`absolute -left-[23px] top-1.5 h-2.5 w-2.5 rounded-full ring-4 ring-white ${
              eventTone[event.event_type] ?? 'bg-slate-400'
            }`}
          />
          <div className="rounded-xl border border-slate-100 bg-slate-50/50 px-3 py-2.5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <p className="text-[12px] font-semibold text-slate-800">
                {humanize(event.event_type)}
              </p>
              <time className="font-mono text-[10px] text-slate-400">
                {formatDateTime(event.created_at)}
              </time>
            </div>
            <p className="mt-0.5 text-[11px] text-slate-500">{event.message}</p>
            <p className="mt-1 font-mono text-[10px] text-slate-400">{event.actor}</p>
            {Object.keys(event.details).length > 0 && (
              <details className="group mt-2">
                <summary className="flex cursor-pointer list-none items-center gap-1 text-[10px] font-semibold uppercase tracking-wider text-slate-400 hover:text-slate-600">
                  <ChevronDown className="h-3 w-3 transition group-open:rotate-180" />
                  Details
                </summary>
                <pre className="mt-2 max-h-48 overflow-auto rounded-lg bg-ink-900 p-2.5 font-mono text-[10px] leading-relaxed text-slate-300">
                  {JSON.stringify(event.details, null, 2)}
                </pre>
              </details>
            )}
          </div>
        </li>
      ))}
    </ol>
  )
}
