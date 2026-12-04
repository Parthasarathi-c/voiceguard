import { Bot, User } from 'lucide-react'

import type { Evidence, TranscriptTurn } from '../lib/types'

interface Segment {
  text: string
  highlighted: boolean
}

function highlightSegments(text: string, evidence: Evidence[]): Segment[] {
  const ranges: Array<[number, number]> = []
  for (const item of evidence) {
    const needle = (item.matched_text || item.quote || '')
      .replace(/^\.\.\./, '')
      .replace(/\.\.\.$/, '')
      .trim()
    if (!needle) continue
    const index = text.toLowerCase().indexOf(needle.toLowerCase())
    if (index >= 0) ranges.push([index, index + needle.length])
  }
  if (ranges.length === 0) return [{ text, highlighted: false }]
  ranges.sort((a, b) => a[0] - b[0])
  const merged: Array<[number, number]> = []
  for (const range of ranges) {
    const last = merged[merged.length - 1]
    if (last && range[0] <= last[1]) {
      last[1] = Math.max(last[1], range[1])
    } else {
      merged.push([...range])
    }
  }
  const segments: Segment[] = []
  let cursor = 0
  for (const [start, end] of merged) {
    if (start > cursor) segments.push({ text: text.slice(cursor, start), highlighted: false })
    segments.push({ text: text.slice(start, end), highlighted: true })
    cursor = end
  }
  if (cursor < text.length) segments.push({ text: text.slice(cursor), highlighted: false })
  return segments
}

export function TranscriptView({
  turns,
  evidence,
}: {
  turns: TranscriptTurn[]
  evidence: Evidence[]
}) {
  if (turns.length === 0) {
    return <p className="p-5 text-sm text-slate-500">No transcript turns were stored.</p>
  }
  return (
    <div className="space-y-4 p-5">
      {turns.map((turn) => {
        const isAgent = turn.speaker === 'agent'
        const isSystem = turn.speaker === 'system'
        const turnEvidence = evidence.filter((item) => item.turn_index === turn.turn_index)
        const segments = highlightSegments(turn.text, turnEvidence)
        if (isSystem) {
          return (
            <div key={turn.turn_index} className="flex justify-center">
              <p className="rounded-full bg-slate-100 px-3 py-1 text-[11px] text-slate-500">
                {turn.text}
              </p>
            </div>
          )
        }
        return (
          <div
            key={turn.turn_index}
            className={`flex gap-3 ${isAgent ? '' : 'flex-row-reverse'}`}
          >
            <div
              className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full ring-1 ${
                isAgent
                  ? 'bg-brand-50 text-brand-700 ring-brand-200'
                  : 'bg-slate-100 text-slate-500 ring-slate-200'
              }`}
            >
              {isAgent ? <Bot className="h-4 w-4" /> : <User className="h-4 w-4" />}
            </div>
            <div className={`max-w-[78%] ${isAgent ? '' : 'text-right'}`}>
              <div className="mb-1 flex items-center gap-2 text-[10px] font-semibold uppercase tracking-wider text-slate-400">
                {!isAgent && <span className="font-mono">#{turn.turn_index}</span>}
                <span>{isAgent ? 'Agent' : 'Customer'}</span>
                {isAgent && <span className="font-mono">#{turn.turn_index}</span>}
              </div>
              <div
                className={`rounded-2xl px-3.5 py-2.5 text-[13px] leading-relaxed ring-1 ${
                  isAgent
                    ? 'rounded-tl-sm bg-brand-50/70 text-slate-800 ring-brand-100'
                    : 'rounded-tr-sm bg-slate-100 text-slate-700 ring-slate-200'
                }`}
              >
                {segments.map((segment, index) =>
                  segment.highlighted ? (
                    <mark
                      key={index}
                      className="rounded bg-rose-100 px-0.5 text-rose-900 ring-1 ring-rose-200"
                    >
                      {segment.text}
                    </mark>
                  ) : (
                    <span key={index}>{segment.text}</span>
                  ),
                )}
              </div>
            </div>
          </div>
        )
      })}
    </div>
  )
}
