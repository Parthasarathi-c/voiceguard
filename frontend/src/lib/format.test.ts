import {
  formatDuration,
  formatNumber,
  formatPercent,
  riskTone,
  severityLabel,
  statusLabel,
} from './format'

describe('format helpers', () => {
  it('formats counts and percentages', () => {
    expect(formatNumber(1234567)).toBe('1,234,567')
    expect(formatNumber(null)).toBe('—')
    expect(formatPercent(92.456)).toBe('92.5%')
    expect(formatPercent(null)).toBe('—')
  })

  it('formats durations', () => {
    expect(formatDuration(42)).toBe('42s')
    expect(formatDuration(125)).toBe('2m 5s')
    expect(formatDuration(null)).toBe('—')
  })

  it('labels severities and statuses', () => {
    expect(severityLabel('critical')).toBe('Critical')
    expect(severityLabel(null)).toBe('None')
    expect(statusLabel('needs_review')).toBe('Needs review')
    expect(statusLabel('evaluation_error')).toBe('Evaluation error')
  })

  it('maps risk scores to tones', () => {
    expect(riskTone(90)).toBe('text-rose-600')
    expect(riskTone(60)).toBe('text-orange-600')
    expect(riskTone(20)).toBe('text-amber-600')
    expect(riskTone(0)).toBe('text-emerald-600')
  })
})
