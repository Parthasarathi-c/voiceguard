import { ErrorState, LoadingState } from '../components/States'
import { api } from '../lib/api'
import { useApi } from '../lib/useApi'
import { PoliciesView } from './PoliciesView'

export function PoliciesPage() {
  const { data, loading, error, refetch } = useApi('policies-page', api.policies)
  if (loading && !data) return <LoadingState label="Loading policy catalog…" />
  if (error) return <ErrorState error={error} onRetry={refetch} />
  return <PoliciesView policies={data ?? []} />
}
