import type { ConversationStatus, Severity } from './types'

const numberFormatter = new Intl.NumberFormat('en-US')

export function formatNumber(value: number | null | undefined): string {
  if (value === null || value === undefined) return '—'
  return numberFormatter.format(value)
}

export function formatPercent(value: number | null | undefined): string {
  if (value === null || value === undefined) return '—'
  return `${value.toFixed(1)}%`
}

export function formatDateTime(value: string | null | undefined): string {
  if (!value) return '—'
  return new Intl.DateTimeFormat('en-US', {
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  }).format(new Date(value))
}

export function formatDate(value: string): string {
  const parsed = new Date(value.length === 10 ? `${value}T00:00:00` : value)
  if (Number.isNaN(parsed.getTime())) return '—'
  return new Intl.DateTimeFormat('en-US', { month: 'short', day: 'numeric' }).format(parsed)
}

export function formatDuration(seconds: number | null | undefined): string {
  if (seconds === null || seconds === undefined) return '—'
  if (seconds < 60) return `${Math.round(seconds)}s`
  const minutes = Math.floor(seconds / 60)
  const remainder = Math.round(seconds % 60)
  return `${minutes}m ${remainder}s`
}

export function severityLabel(value: Severity | null | undefined): string {
  if (!value) return 'None'
  return value.charAt(0).toUpperCase() + value.slice(1)
}

export function statusLabel(value: ConversationStatus): string {
  switch (value) {
    case 'safe':
      return 'Safe'
    case 'flagged':
      return 'Flagged'
    case 'needs_review':
      return 'Needs review'
    case 'evaluation_error':
      return 'Evaluation error'
  }
}

export const severityStyles: Record<Severity, string> = {
  critical: 'bg-rose-50 text-rose-700 ring-rose-600/20',
  high: 'bg-orange-50 text-orange-700 ring-orange-600/20',
  medium: 'bg-amber-50 text-amber-700 ring-amber-600/20',
  low: 'bg-sky-50 text-sky-700 ring-sky-600/20',
}

export const severityDot: Record<Severity, string> = {
  critical: 'bg-rose-500',
  high: 'bg-orange-500',
  medium: 'bg-amber-400',
  low: 'bg-sky-500',
}

export const statusStyles: Record<ConversationStatus, string> = {
  safe: 'bg-emerald-50 text-emerald-700 ring-emerald-600/20',
  flagged: 'bg-rose-50 text-rose-700 ring-rose-600/20',
  needs_review: 'bg-amber-50 text-amber-700 ring-amber-600/20',
  evaluation_error: 'bg-slate-100 text-slate-700 ring-slate-500/20',
}

export function riskTone(score: number): string {
  if (score >= 80) return 'text-rose-600'
  if (score >= 50) return 'text-orange-600'
  if (score > 0) return 'text-amber-600'
  return 'text-emerald-600'
}
