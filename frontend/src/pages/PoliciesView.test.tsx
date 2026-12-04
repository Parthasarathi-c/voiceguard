import { render, screen } from '@testing-library/react'

import { policiesFixture } from '../test/fixtures'
import { PoliciesView } from './PoliciesView'

describe('PoliciesView', () => {
  it('renders every policy version and its deterministic rules', () => {
    render(<PoliciesView policies={policiesFixture} />)
    expect(screen.getByText('Policy catalog')).toBeInTheDocument()
    expect(screen.getByText('2 active policies · 2 rules')).toBeInTheDocument()
    expect(
      screen.getAllByText('Unauthorized financial promises or guarantees').length,
    ).toBeGreaterThan(0)
    expect(screen.getByText('Harassment, threats and abusive language')).toBeInTheDocument()
    expect(screen.getByText('Guaranteed financial outcome')).toBeInTheDocument()
    expect(screen.getAllByText('Active')).toHaveLength(2)
  })

  it('renders an empty state when the catalog is empty', () => {
    render(<PoliciesView policies={[]} />)
    expect(screen.getByText('No policies configured')).toBeInTheDocument()
  })
})
