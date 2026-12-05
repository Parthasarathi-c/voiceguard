import { api } from '../lib/api'
import { useApi } from '../lib/useApi'
import { ErrorState, LoadingState } from '../components/States'
import { DashboardView } from './DashboardView'

export function DashboardPage() {
  const { data, loading, error, refetch } = useApi('dashboard-overview', () => api.overview(14))
  if (loading && !data) return <LoadingState label="Loading safety overview…" />
  if (error) return <ErrorState error={error} onRetry={refetch} />
  if (!data) return <LoadingState />
  return <DashboardView overview={data} onRefresh={refetch} />
}
