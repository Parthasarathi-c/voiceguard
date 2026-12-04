import { Filter, RefreshCw, Search, X } from 'lucide-react'
import { useState } from 'react'

import { PageHeader } from '../components/PageHeader'
import { ConversationTable, Pagination } from '../components/Tables'
import { ErrorState, LoadingState } from '../components/States'
import type {
  ConversationPage,
  ConversationStatus,
  Policy,
  Severity,
} from '../lib/types'

export interface ConversationFilters {
  q: string
  statuses: ConversationStatus[]
  severities: Severity[]
  policy: string
  fromDate: string
  toDate: string
  sort: string
  page: number
}

const statusOptions: Array<{ value: ConversationStatus | 'all'; label: string }> = [
  { value: 'all', label: 'All' },
  { value: 'safe', label: 'Safe' },
  { value: 'flagged', label: 'Flagged' },
  { value: 'needs_review', label: 'Needs review' },
  { value: 'evaluation_error', label: 'Evaluation error' },
]

const severityOptions: Severity[] = ['critical', 'high', 'medium', 'low']

export function ConversationsView({
  data,
  policies,
  filters,
  loading,
  error,
  onFiltersChange,
  onRefresh,
}: {
  data: ConversationPage | null
  policies: Policy[]
  filters: ConversationFilters
  loading: boolean
  error: Error | null
  onFiltersChange: (next: Partial<ConversationFilters>) => void
  onRefresh: () => void
}) {
  const [search, setSearch] = useState(filters.q)
  const activeFilterCount =
    filters.statuses.length +
    filters.severities.length +
    (filters.policy ? 1 : 0) +
    (filters.fromDate ? 1 : 0) +
    (filters.toDate ? 1 : 0) +
    (filters.q ? 1 : 0)

  function submitSearch(event: React.FormEvent) {
    event.preventDefault()
    onFiltersChange({ q: search.trim(), page: 1 })
  }

  function clearFilters() {
    setSearch('')
    onFiltersChange({
      q: '',
      statuses: [],
      severities: [],
      policy: '',
      fromDate: '',
      toDate: '',
      page: 1,
    })
  }

  return (
    <div>
      <PageHeader
        eyebrow="Investigation"
        title="Conversations"
        description="Search transcripts, filter by policy outcome, and open any conversation for a full evidence and audit view."
        actions={
          <>
            {data && (
              <span className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-medium text-slate-500">
                {data.total.toLocaleString()} result{data.total === 1 ? '' : 's'}
              </span>
            )}
            <button className="btn-secondary" onClick={onRefresh} type="button">
              <RefreshCw className="h-4 w-4" /> Refresh
            </button>
          </>
        }
      />

      <div className="card">
        <div className="border-b border-slate-100 p-4">
          <div className="flex flex-col gap-3">
            <form className="relative w-full" onSubmit={submitSearch}>
              <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
              <input
                className="input pl-9 pr-24"
                placeholder="Search event ID, agent, transcript text, or finding…"
                value={search}
                onChange={(event) => setSearch(event.target.value)}
              />
              <button
                className="absolute right-1.5 top-1.5 rounded-lg bg-ink-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-ink-800"
                type="submit"
              >
                Search
              </button>
            </form>

            <div className="flex flex-wrap items-center gap-2">
              <div className="flex items-center gap-1 rounded-xl border border-slate-200 bg-slate-50 p-1">
                {statusOptions.map((option) => {
                  const active =
                    option.value === 'all'
                      ? filters.statuses.length === 0
                      : filters.statuses.includes(option.value)
                  return (
                    <button
                      key={option.value}
                      className={`rounded-lg px-2.5 py-1.5 text-[11px] font-semibold transition ${
                        active
                          ? 'bg-white text-slate-900 shadow-sm ring-1 ring-slate-200'
                          : 'text-slate-500 hover:text-slate-800'
                      }`}
                      onClick={() =>
                        onFiltersChange({
                          statuses:
                            option.value === 'all'
                              ? []
                              : filters.statuses.includes(option.value)
                                ? filters.statuses.filter((item) => item !== option.value)
                                : [...filters.statuses, option.value],
                          page: 1,
                        })
                      }
                      type="button"
                    >
                      {option.label}
                    </button>
                  )
                })}
              </div>

              <select
                className="input !w-auto !py-1.5 text-xs"
                value={filters.severities[0] ?? ''}
                onChange={(event) =>
                  onFiltersChange({
                    severities: event.target.value ? [event.target.value as Severity] : [],
                    page: 1,
                  })
                }
                aria-label="Filter by severity"
              >
                <option value="">All severities</option>
                {severityOptions.map((severity) => (
                  <option key={severity} value={severity}>
                    {severity.charAt(0).toUpperCase() + severity.slice(1)}
                  </option>
                ))}
              </select>

              <select
                className="input !w-auto !py-1.5 text-xs"
                value={filters.policy}
                onChange={(event) =>
                  onFiltersChange({ policy: event.target.value, page: 1 })
                }
                aria-label="Filter by policy"
              >
                <option value="">All policies</option>
                {policies
                  .filter((policy) => policy.active)
                  .map((policy) => (
                    <option key={policy.key} value={policy.key}>
                      {policy.title}
                    </option>
                  ))}
              </select>

              <input
                className="input !w-auto !py-1.5 text-xs"
                type="date"
                value={filters.fromDate}
                max={filters.toDate || undefined}
                onChange={(event) =>
                  onFiltersChange({ fromDate: event.target.value, page: 1 })
                }
                aria-label="Filter from date"
                title="Call date from"
              />
              <input
                className="input !w-auto !py-1.5 text-xs"
                type="date"
                value={filters.toDate}
                min={filters.fromDate || undefined}
                onChange={(event) => onFiltersChange({ toDate: event.target.value, page: 1 })}
                aria-label="Filter to date"
                title="Call date to"
              />

              <select
                className="input !w-auto !py-1.5 text-xs"
                value={filters.sort}
                onChange={(event) => onFiltersChange({ sort: event.target.value, page: 1 })}
                aria-label="Sort conversations"
              >
                <option value="-created_at">Newest ingested</option>
                <option value="-started_at">Newest call</option>
                <option value="-risk_score">Highest risk</option>
              </select>

              {activeFilterCount > 0 && (
                <button className="btn-secondary !px-2 !py-1.5" onClick={clearFilters} type="button">
                  <X className="h-3.5 w-3.5" /> Clear
                </button>
              )}
            </div>
          </div>

          {activeFilterCount > 0 && (
            <p className="mt-2 flex items-center gap-1.5 text-[11px] text-slate-500">
              <Filter className="h-3 w-3" /> {activeFilterCount} active filter
              {activeFilterCount === 1 ? '' : 's'}
            </p>
          )}
        </div>

        {loading && !data ? (
          <LoadingState label="Loading conversations…" />
        ) : error ? (
          <div className="p-4">
            <ErrorState error={error} onRetry={onRefresh} />
          </div>
        ) : data ? (
          <>
            <ConversationTable items={data.items} />
            <Pagination
              page={data.page}
              pages={data.pages}
              total={data.total}
              onPageChange={(page) => onFiltersChange({ page })}
            />
          </>
        ) : null}
      </div>
    </div>
  )
}
