import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'

import { ReviewPanel } from '../components/ReviewPanel'
import { conversationFixture } from '../test/fixtures'
import { ConversationDetailView } from './ConversationDetailView'

describe('ConversationDetailView', () => {
  it('renders the investigation view with evidence and audit provenance', () => {
    render(
      <MemoryRouter>
        <ConversationDetailView conversation={conversationFixture} onUpdated={() => undefined} />
      </MemoryRouter>,
    )
    expect(screen.getAllByText('demo-call-0023').length).toBeGreaterThan(0)
    expect(screen.getByText('Prompt injection detected')).toBeInTheDocument()
    expect(screen.getByText('Instruction-override attempt detected')).toBeInTheDocument()
    expect(screen.getAllByText('Unauthorized financial promises or guarantees').length).toBeGreaterThan(0)
    expect(screen.getByText('Guaranteed financial outcome')).toBeInTheDocument()
    expect(screen.getByText('Audit trail')).toBeInTheDocument()
    expect(screen.getByText('Ingested')).toBeInTheDocument()
    expect(screen.getByText('Human review')).toBeInTheDocument()
    expect(screen.getByText('Policy snapshot')).toBeInTheDocument()
    expect(screen.getByText('synthetic_demo')).toBeInTheDocument()
  })

  it('shows a safe state when there are no findings', () => {
    const safe = {
      ...conversationFixture,
      status: 'safe' as const,
      severity: null,
      risk_score: 0,
      finding_count: 0,
      prompt_injection_detected: false,
      findings: [],
    }
    render(
      <MemoryRouter>
        <ConversationDetailView conversation={safe} onUpdated={() => undefined} />
      </MemoryRouter>,
    )
    expect(screen.getByText('No policy violations detected')).toBeInTheDocument()
  })
})

describe('ReviewPanel', () => {
  it('validates reviewer and note before calling the API', async () => {
    const user = userEvent.setup()
    render(
      <ReviewPanel conversation={conversationFixture} onUpdated={() => undefined} />,
    )
    await user.click(screen.getByRole('button', { name: /flag/i }))
    expect(screen.getByText(/Enter a reviewer name/i)).toBeInTheDocument()
  })

  it('blocks clearing a critical conversation to safe', () => {
    render(
      <ReviewPanel conversation={conversationFixture} onUpdated={() => undefined} />,
    )
    expect(screen.getByRole('button', { name: /safe/i })).toBeDisabled()
    expect(screen.getByText(/Critical findings cannot be cleared to safe/i)).toBeInTheDocument()
  })
})
