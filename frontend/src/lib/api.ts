import type {
  ConversationDetail,
  ConversationPage,
  ConversationQuery,
  ConversationStatus,
  DashboardOverview,
  Meta,
  Policy,
} from './types'

const API_BASE = import.meta.env.VITE_API_BASE ?? '/api/v1'

export class ApiError extends Error {
  readonly status: number
  readonly code: string

  constructor(message: string, status: number, code = 'request_failed') {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
  }
}

function buildQuery(params: Record<string, unknown>): string {
  const search = new URLSearchParams()
  for (const [key, value] of Object.entries(params)) {
    if (value === undefined || value === null || value === '') continue
    if (Array.isArray(value)) {
      for (const item of value) search.append(key, String(item))
    } else {
      search.set(key, String(value))
    }
  }
  const query = search.toString()
  return query ? `?${query}` : ''
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response
  try {
    response = await fetch(`${API_BASE}${path}`, {
      ...init,
      headers: {
        'Content-Type': 'application/json',
        ...(init?.headers ?? {}),
      },
    })
  } catch (error) {
    throw new ApiError(
      error instanceof Error ? error.message : 'Network request failed',
      0,
      'network_error',
    )
  }
  if (!response.ok) {
    let message = `Request failed with status ${response.status}`
    let code = 'request_failed'
    try {
      const body = (await response.json()) as {
        error?: { message?: string; code?: string }
      }
      if (body.error?.message) message = body.error.message
      if (body.error?.code) code = body.error.code
    } catch {
      // Keep the status-based fallback message.
    }
    throw new ApiError(message, response.status, code)
  }
  return (await response.json()) as T
}

export const api = {
  overview: (days = 14) =>
    request<DashboardOverview>(`/dashboard/overview${buildQuery({ days })}`),
  conversations: (query: ConversationQuery = {}) =>
    request<ConversationPage>(`/conversations${buildQuery({ ...query })}`),
  conversation: (id: string) => request<ConversationDetail>(`/conversations/${id}`),
  updateStatus: (
    id: string,
    payload: { status: Exclude<ConversationStatus, 'evaluation_error'>; reviewer: string; note: string },
  ) =>
    request<ConversationDetail>(`/conversations/${id}/status`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    }),
  policies: () => request<Policy[]>('/policies'),
  meta: () => request<Meta>('/meta'),
}
