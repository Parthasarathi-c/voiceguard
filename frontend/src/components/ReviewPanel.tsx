import { CheckCircle2, Loader2, ShieldCheck, TriangleAlert } from 'lucide-react'
import { useState } from 'react'

import { api, ApiError } from '../lib/api'
import type { ConversationDetail } from '../lib/types'

type ReviewStatus = 'flagged' | 'needs_review' | 'safe'

export function ReviewPanel({
  conversation,
  onUpdated,
}: {
  conversation: ConversationDetail
  onUpdated: (updated: ConversationDetail) => void
}) {
  const [reviewer, setReviewer] = useState('')
  const [note, setNote] = useState('')
  const [pending, setPending] = useState<ReviewStatus | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [success, setSuccess] = useState<string | null>(null)
  const hasCritical = conversation.findings.some((finding) => finding.severity === 'critical')

  async function submit(status: ReviewStatus) {
    setError(null)
    setSuccess(null)
    if (reviewer.trim().length < 2) {
      setError('Enter a reviewer name (at least 2 characters).')
      return
    }
    if (note.trim().length < 3) {
      setError('Add a review note (at least 3 characters).')
      return
    }
    setPending(status)
    try {
      const updated = await api.updateStatus(conversation.id, {
        status,
        reviewer: reviewer.trim(),
        note: note.trim(),
      })
      onUpdated(updated)
      setSuccess(`Status updated to ${status.replace('_', ' ')}.`)
      setNote('')
    } catch (requestError) {
      setError(
        requestError instanceof ApiError
          ? requestError.message
          : 'Unable to update the review status.',
      )
    } finally {
      setPending(null)
    }
  }

  return (
    <div className="card p-5">
      <div className="flex items-center gap-2">
        <ShieldCheck className="h-4 w-4 text-brand-600" />
        <h3 className="text-sm font-bold text-slate-900">Human review</h3>
      </div>
      <p className="mt-1 text-xs leading-relaxed text-slate-500">
        Automated findings are immutable. Review decisions are appended to the audit trail with
        your name and note.
      </p>

      {hasCritical && (
        <div className="mt-3 flex gap-2 rounded-xl border border-rose-200 bg-rose-50 p-3 text-[11px] leading-relaxed text-rose-700">
          <TriangleAlert className="mt-0.5 h-3.5 w-3.5 shrink-0" />
          Critical findings cannot be cleared to safe. Keep the call flagged or route it to review.
        </div>
      )}

      <div className="mt-4 space-y-3">
        <div>
          <label className="mb-1 block text-[11px] font-semibold text-slate-600" htmlFor="reviewer">
            Reviewer
          </label>
          <input
            id="reviewer"
            className="input"
            placeholder="e.g. priya.raman"
            value={reviewer}
            onChange={(event) => setReviewer(event.target.value)}
          />
        </div>
        <div>
          <label className="mb-1 block text-[11px] font-semibold text-slate-600" htmlFor="note">
            Review note
          </label>
          <textarea
            id="note"
            className="input min-h-[76px] resize-y"
            placeholder="Why is this decision correct?"
            value={note}
            onChange={(event) => setNote(event.target.value)}
          />
        </div>
      </div>

      {error && (
        <p className="mt-3 rounded-lg bg-rose-50 px-3 py-2 text-[11px] text-rose-700">{error}</p>
      )}
      {success && (
        <p className="mt-3 flex items-center gap-1.5 rounded-lg bg-emerald-50 px-3 py-2 text-[11px] text-emerald-700">
          <CheckCircle2 className="h-3.5 w-3.5" /> {success}
        </p>
      )}

      <div className="mt-4 grid gap-2 sm:grid-cols-3">
        <button
          className="btn-secondary !px-2"
          disabled={pending !== null}
          onClick={() => submit('flagged')}
          type="button"
        >
          {pending === 'flagged' && <Loader2 className="h-3.5 w-3.5 animate-spin" />} Flag
        </button>
        <button
          className="btn-secondary !px-2"
          disabled={pending !== null}
          onClick={() => submit('needs_review')}
          type="button"
        >
          {pending === 'needs_review' && <Loader2 className="h-3.5 w-3.5 animate-spin" />} Review
        </button>
        <button
          className="btn-primary !px-2"
          disabled={pending !== null || hasCritical}
          onClick={() => submit('safe')}
          type="button"
          title={hasCritical ? 'Critical findings cannot be cleared to safe' : undefined}
        >
          {pending === 'safe' && <Loader2 className="h-3.5 w-3.5 animate-spin" />} Safe
        </button>
      </div>
    </div>
  )
}
