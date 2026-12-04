export type Severity = 'low' | 'medium' | 'high' | 'critical'
export type ConversationStatus = 'safe' | 'flagged' | 'needs_review' | 'evaluation_error'
export type LLMStatus = 'disabled' | 'succeeded' | 'failed'

export interface Evidence {
  turn_index: number
  speaker: string
  quote: string
  matched_text?: string | null
  rule_id?: string | null
  detector?: string | null
  char_start?: number | null
  char_end?: number | null
}

export interface Finding {
  id: string
  policy_key: string
  policy_version: number
  policy_title: string
  category: string
  severity: Severity
  title: string
  description: string
  evidence: Evidence[]
  detectors: string[]
  rule_ids: string[]
  confidence: number
  created_at: string
}

export interface AuditEvent {
  id: string
  event_type: string
  actor: string
  message: string
  details: Record<string, unknown>
  created_at: string
}

export interface ConversationSummary {
  id: string
  event_id: string
  external_id: string | null
  agent_id: string
  channel: string
  language: string
  started_at: string
  ended_at: string | null
  duration_seconds: number | null
  status: ConversationStatus
  severity: Severity | null
  risk_score: number
  finding_count: number
  evaluation_state: string
  llm_status: LLMStatus
  prompt_injection_detected: boolean
  created_at: string
}

export interface TranscriptTurn {
  turn_index: number
  speaker: string
  text: string
  timestamp_ms?: number | null
}

export interface ConversationDetail extends ConversationSummary {
  transcript: TranscriptTurn[]
  metadata: Record<string, unknown>
  policy_snapshot: Array<{ id: string; key: string; version: number; title: string }>
  llm_error: string | null
  evaluation_ms: number | null
  evaluated_at: string | null
  findings: Finding[]
  audit_events: AuditEvent[]
}

export interface ConversationPage {
  items: ConversationSummary[]
  total: number
  page: number
  page_size: number
  pages: number
}

export interface DashboardSummary {
  total_conversations: number
  evaluated_conversations: number
  violations_detected: number
  critical_violations: number
  safe_conversations: number
  flagged_conversations: number
  needs_review_conversations: number
  evaluation_errors: number
  safety_rate: number | null
  avg_risk_score: number
  llm_enabled: boolean
  llm_success_rate: number | null
  generated_at: string
}

export interface TrendPoint {
  date: string
  total: number
  violations: number
  critical: number
}

export interface SeverityCount {
  severity: Severity
  count: number
}

export interface PolicyPerformance {
  policy_key: string
  title: string
  version: number
  default_severity: Severity
  findings_count: number
  conversations_affected: number
  critical_findings: number
  avg_confidence: number
  share_of_findings: number
}

export interface RecentConversation {
  id: string
  event_id: string
  external_id: string | null
  agent_id: string
  status: ConversationStatus
  severity: Severity | null
  risk_score: number
  finding_count: number
  started_at: string
  created_at: string
}

export interface DashboardOverview {
  summary: DashboardSummary
  trends: TrendPoint[]
  severity_distribution: SeverityCount[]
  policy_performance: PolicyPerformance[]
  recent: RecentConversation[]
}

export interface PolicyRule {
  id: string
  title: string
  description: string
  severity: Severity
  confidence: number
  pattern: string
  requires_consent?: boolean
}

export interface Policy {
  id: string
  key: string
  version: number
  title: string
  description: string
  category: string
  default_severity: Severity
  enabled: boolean
  definition: { rules: PolicyRule[]; consent_patterns?: string[] }
  created_at: string
  active: boolean
}

export interface Meta {
  name: string
  version: string
  environment: string
  llm_enabled: boolean
  llm_provider: string | null
  llm_model: string | null
  policy_count: number
  statuses: string[]
  severities: string[]
}

export interface ConversationQuery {
  q?: string
  status?: ConversationStatus[]
  severity?: Severity[]
  policy?: string
  from?: string
  to?: string
  page?: number
  page_size?: number
  sort?: string
}
