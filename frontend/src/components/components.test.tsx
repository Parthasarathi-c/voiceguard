import { render, screen } from '@testing-library/react'

import { SeverityBadge, StatusBadge } from './Badges'
import { FindingCard } from './FindingCard'
import { EmptyState } from './States'
import { TranscriptView } from './TranscriptView'
import { conversationFixture } from '../test/fixtures'

describe('shared components', () => {
  it('renders severity and status badges', () => {
    render(
      <>
        <SeverityBadge severity="critical" />
        <StatusBadge status="needs_review" />
      </>,
    )
    expect(screen.getByText('Critical')).toBeInTheDocument()
    expect(screen.getByText('Needs review')).toBeInTheDocument()
  })

  it('renders empty states', () => {
    render(<EmptyState title="Nothing here" description="No records yet." />)
    expect(screen.getByText('Nothing here')).toBeInTheDocument()
    expect(screen.getByText('No records yet.')).toBeInTheDocument()
  })

  it('highlights grounded evidence in the transcript', () => {
    const { container } = render(
      <TranscriptView
        turns={conversationFixture.transcript}
        evidence={conversationFixture.findings[0].evidence}
      />,
    )
    const marks = container.querySelectorAll('mark')
    expect(marks).toHaveLength(1)
    expect(marks[0].textContent).toContain('guarantee your loan will be approved')
  })

  it('renders a finding with policy, evidence, and detector provenance', () => {
    render(<FindingCard finding={conversationFixture.findings[0]} />)
    expect(
      screen.getByText('Unauthorized financial promises or guarantees'),
    ).toBeInTheDocument()
    expect(screen.getByText('Guaranteed financial outcome')).toBeInTheDocument()
    expect(screen.getByText(/guarantee your loan will be approved/i)).toBeInTheDocument()
    expect(screen.getByText('Rules')).toBeInTheDocument()
    expect(screen.getAllByText('guarantee_financial_outcome').length).toBeGreaterThan(0)
  })
})
