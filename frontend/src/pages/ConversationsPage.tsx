import { useMemo, useState } from 'react'

import { api } from '../lib/api'
import { useApi } from '../lib/useApi'
import { ConversationsView, type ConversationFilters } from './ConversationsView'

const initialFilters: ConversationFilters = {
  q: '',
  statuses: [],
  severities: [],
  policy: '',
  fromDate: '',
  toDate: '',
  sort: '-created_at',
  page: 1,
}

export function ConversationsPage() {
  const [filters, setFilters] = useState<ConversationFilters>(initialFilters)
  const queryKey = useMemo(() => JSON.stringify(filters), [filters])
  const conversations = useApi(`conversations:${queryKey}`, () =>
    api.conversations({
      q: filters.q || undefined,
      status: filters.statuses.length ? filters.statuses : undefined,
      severity: filters.severities.length ? filters.severities : undefined,
      policy: filters.policy || undefined,
      from: filters.fromDate ? `${filters.fromDate}T00:00:00Z` : undefined,
      to: filters.toDate ? `${filters.toDate}T23:59:59Z` : undefined,
      page: filters.page,
      page_size: 20,
      sort: filters.sort,
    }),
  )
  const policies = useApi('policies', api.policies)

  return (
    <ConversationsView
      data={conversations.data}
      policies={policies.data ?? []}
      filters={filters}
      loading={conversations.loading}
      error={conversations.error}
      onFiltersChange={(next) => setFilters((current) => ({ ...current, ...next }))}
      onRefresh={conversations.refetch}
    />
  )
}
