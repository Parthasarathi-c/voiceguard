import type { LucideIcon } from 'lucide-react'

export function StatCard({
  label,
  value,
  hint,
  icon: Icon,
  tone = 'brand',
}: {
  label: string
  value: string
  hint: string
  icon: LucideIcon
  tone?: 'brand' | 'danger' | 'warning' | 'neutral'
}) {
  const tones = {
    brand: 'bg-brand-50 text-brand-700 ring-brand-600/15',
    danger: 'bg-rose-50 text-rose-600 ring-rose-600/15',
    warning: 'bg-amber-50 text-amber-600 ring-amber-600/15',
    neutral: 'bg-slate-100 text-slate-600 ring-slate-500/15',
  }
  return (
    <div className="card relative overflow-hidden p-5">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">{label}</p>
          <p className="mt-2 text-3xl font-bold tracking-tight text-slate-900">{value}</p>
        </div>
        <span className={`rounded-xl p-2.5 ring-1 ${tones[tone]}`}>
          <Icon className="h-5 w-5" />
        </span>
      </div>
      <p className="mt-3 text-xs leading-relaxed text-slate-500">{hint}</p>
    </div>
  )
}
