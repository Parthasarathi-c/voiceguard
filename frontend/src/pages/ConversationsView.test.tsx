import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { vi } from 'vitest'

import { conversationPageFixture, policiesFixture } from '../test/fixtures'
import { ConversationsView, type ConversationFilters } from './ConversationsView'

const filters: ConversationFilters = {
  q: '',
  statuses: [],
  severities: [],
  policy: '',
  fromDate: '',
  toDate: '',
  sort: '-created_at',
  page: 1,
}

function renderView(overrides: Partial<React.ComponentProps<typeof ConversationsView>> = {}) {
  const onFiltersChange = vi.fn()
  render(
    <MemoryRouter>
      <ConversationsView
        data={conversationPageFixture}
        policies={policiesFixture}
        filters={filters}
        loading={false}
        error={null}
        onFiltersChange={onFiltersChange}
        onRefresh={() => undefined}
        {...overrides}
      />
    </MemoryRouter>,
  )
  return { onFiltersChange }
}

describe('ConversationsView', () => {
  it('renders stored conversations and pagination', () => {
    renderView()
    expect(screen.getByText('demo-call-0023')).toBeInTheDocument()
    expect(screen.getByText('demo-call-0024')).toBeInTheDocument()
    expect(screen.getByText('2 results')).toBeInTheDocument()
    expect(screen.getByText(/Showing page/i)).toBeInTheDocument()
  })

  it('applies status filters through the handler', async () => {
    const user = userEvent.setup()
    const { onFiltersChange } = renderView()
    await user.click(screen.getByRole('button', { name: 'Flagged' }))
    expect(onFiltersChange).toHaveBeenCalledWith({ statuses: ['flagged'], page: 1 })
  })

  it('renders an empty state when no rows match', () => {
    renderView({
      data: { items: [], total: 0, page: 1, page_size: 20, pages: 1 },
    })
    expect(screen.getByText('No conversations match these filters')).toBeInTheDocument()
  })

  it('renders an error state when the request fails', () => {
    renderView({ data: null, error: new Error('API unavailable') })
    expect(screen.getByText('Unable to load data')).toBeInTheDocument()
    expect(screen.getByText('API unavailable')).toBeInTheDocument()
  })
})
