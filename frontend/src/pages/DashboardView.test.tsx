import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'

import { DashboardView } from './DashboardView'
import { overviewFixture } from '../test/fixtures'

describe('DashboardView', () => {
  it('renders every KPI from the provided data', () => {
    render(
      <MemoryRouter>
        <DashboardView overview={overviewFixture} onRefresh={() => undefined} />
      </MemoryRouter>,
    )
    expect(screen.getByText('Total conversations')).toBeInTheDocument()
    expect(screen.getByText('1,280')).toBeInTheDocument()
    expect(screen.getByText('Violations detected')).toBeInTheDocument()
    expect(screen.getAllByText('96').length).toBeGreaterThan(0)
    expect(screen.getByText('Critical violations')).toBeInTheDocument()
    expect(screen.getAllByText('21').length).toBeGreaterThan(0)
    expect(screen.getByText('92.5%')).toBeInTheDocument()
    expect(screen.getByText(/1,178 safe of 1,274 evaluated conversations/i)).toBeInTheDocument()
  })

  it('renders recent flagged conversations and policy performance', () => {
    render(
      <MemoryRouter>
        <DashboardView overview={overviewFixture} onRefresh={() => undefined} />
      </MemoryRouter>,
    )
    expect(screen.getByText('demo-call-0023')).toBeInTheDocument()
    expect(screen.getByText('demo-call-0024')).toBeInTheDocument()
    expect(screen.getByText('Harassment, threats and abusive language')).toBeInTheDocument()
    expect(screen.getByText(/Semantic LLM disabled/i)).toBeInTheDocument()
  })

  it('shows the onboarding banner when no conversations exist', () => {
    const empty = {
      ...overviewFixture,
      summary: {
        ...overviewFixture.summary,
        total_conversations: 0,
        evaluated_conversations: 0,
        violations_detected: 0,
        critical_violations: 0,
        safe_conversations: 0,
        flagged_conversations: 0,
        needs_review_conversations: 0,
        evaluation_errors: 0,
        safety_rate: null,
      },
      recent: [],
      trends: overviewFixture.trends.map((point) => ({
        ...point,
        total: 0,
        violations: 0,
        critical: 0,
      })),
      severity_distribution: overviewFixture.severity_distribution.map((item) => ({
        ...item,
        count: 0,
      })),
    }
    render(
      <MemoryRouter>
        <DashboardView overview={empty} onRefresh={() => undefined} />
      </MemoryRouter>,
    )
    expect(screen.getByText('No conversations yet')).toBeInTheDocument()
    expect(screen.getByText('Nothing needs attention')).toBeInTheDocument()
    expect(screen.getByText('No findings recorded')).toBeInTheDocument()
  })
})
