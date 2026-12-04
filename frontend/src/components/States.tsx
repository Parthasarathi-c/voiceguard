import { AlertTriangle, Inbox, Loader2, RefreshCw } from 'lucide-react'

export function LoadingState({ label = 'Loading data…' }: { label?: string }) {
  return (
    <div className="flex min-h-[220px] flex-col items-center justify-center gap-3 text-slate-500">
      <Loader2 className="h-6 w-6 animate-spin text-brand-600" />
      <p className="text-sm">{label}</p>
    </div>
  )
}

export function ErrorState({
  error,
  onRetry,
}: {
  error: Error
  onRetry?: () => void
}) {
  return (
    <div className="flex min-h-[220px] flex-col items-center justify-center gap-3 rounded-2xl border border-rose-200 bg-rose-50/60 p-6 text-center">
      <span className="rounded-full bg-rose-100 p-3 text-rose-600">
        <AlertTriangle className="h-5 w-5" />
      </span>
      <div>
        <p className="font-semibold text-rose-900">Unable to load data</p>
        <p className="mt-1 max-w-md text-sm text-rose-700">{error.message}</p>
      </div>
      {onRetry && (
        <button className="btn-secondary" onClick={onRetry} type="button">
          <RefreshCw className="h-4 w-4" /> Retry
        </button>
      )}
    </div>
  )
}

export function EmptyState({
  title,
  description,
  action,
}: {
  title: string
  description: string
  action?: React.ReactNode
}) {
  return (
    <div className="flex min-h-[180px] flex-col items-center justify-center gap-3 p-6 text-center">
      <span className="rounded-full bg-slate-100 p-3 text-slate-400">
        <Inbox className="h-5 w-5" />
      </span>
      <div>
        <p className="font-semibold text-slate-800">{title}</p>
        <p className="mt-1 max-w-sm text-sm text-slate-500">{description}</p>
      </div>
      {action}
    </div>
  )
}
