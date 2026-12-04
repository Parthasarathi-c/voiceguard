import { useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'

import { ErrorState, LoadingState } from '../components/States'
import { api } from '../lib/api'
import type { ConversationDetail } from '../lib/types'
import { useApi } from '../lib/useApi'
import { ConversationDetailView } from './ConversationDetailView'

export function ConversationDetailPage() {
  const { id = '' } = useParams()
  const { data, loading, error, refetch } = useApi(`conversation:${id}`, () =>
    api.conversation(id),
  )
  const [override, setOverride] = useState<ConversationDetail | null>(null)

  useEffect(() => {
    setOverride(null)
  }, [id])

  const conversation = override ?? data
  if (loading && !conversation) return <LoadingState label="Loading conversation…" />
  if (error && !conversation) return <ErrorState error={error} onRetry={refetch} />
  if (!conversation) return <LoadingState />

  return (
    <ConversationDetailView
      conversation={conversation}
      onUpdated={(updated) => setOverride(updated)}
    />
  )
}
