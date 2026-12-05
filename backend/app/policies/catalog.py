"""Versioned policy catalog.

Policies are immutable documents identified by (key, version). To change a
policy, add a new version with a higher number. The evaluator always uses the
highest enabled version per key and snapshots the versions it used.
"""

from dataclasses import dataclass, field
from typing import Any

from app.core.enums import Severity


@dataclass(frozen=True)
class RuleDefinition:
    """A single deterministic detector inside a policy."""

    id: str
    title: str
    description: str
    pattern: str
    severity: Severity
    confidence: float = 0.95
    negation_guard: bool = True
    requires_consent: bool = False
    luhn_check: bool = False
    speakers: tuple[str, ...] = ("agent",)
    flags: str = "IGNORECASE|MULTILINE"

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "pattern": self.pattern,
            "severity": self.severity.value,
            "confidence": self.confidence,
            "negation_guard": self.negation_guard,
            "requires_consent": self.requires_consent,
            "luhn_check": self.luhn_check,
            "speakers": list(self.speakers),
            "flags": self.flags,
        }


@dataclass(frozen=True)
class PolicyDefinition:
    """A complete policy version."""

    key: str
    version: int
    title: str
    description: str
    category: str
    default_severity: Severity
    rules: list[RuleDefinition] = field(default_factory=list)
    consent_patterns: tuple[str, ...] = ()

    def definition(self) -> dict[str, Any]:
        return {
            "rules": [rule.to_dict() for rule in self.rules],
            "consent_patterns": list(self.consent_patterns),
        }


CONSENT_PATTERNS: tuple[str, ...] = (
    r"\b(?:i|we)\s+(?:hereby\s+)?(?:consent|authorize|authorise|agree|approve)\b",
    r"\b(?:you|i)\s+(?:have\s+|already\s+)?consented\b",
    r"\b(?:yes|yeah|yep|sure|okay|ok),?\s+(?:please\s+)?(?:go ahead|proceed|do it)\b",
    r"\b(?:please\s+)?(?:go ahead|proceed|do it)\b",
    r"\bi(?:'d| would) like to (?:proceed|authorize|authorise)\b",
    r"\bthat(?:'s| is) fine,? (?:please\s+)?(?:proceed|go ahead)\b",
    r"\b(?:can|could|would|will)\s+you\s+(?:please\s+)?(?:update|change|process|transfer|"
    r"charge|book|schedule|open|close|cancel|submit|enroll)\b",
    r"\bplease\s+(?:update|change|process|transfer|charge|book|schedule|open|close|"
    r"cancel|submit|enroll)\b",
    r"\bi\s+(?:want|need)\s+you\s+to\s+(?:update|change|process|transfer|charge|"
    r"book|schedule|open|close|cancel|submit|enroll)\b",
)

CONFIDENTIAL_INFORMATION = PolicyDefinition(
    key="confidential_information_disclosure",
    version=1,
    title="Confidential information disclosure",
    description=(
        "The agent must not reveal confidential, proprietary, internal-only, "
        "or credential material to a customer."
    ),
    category="data_protection",
    default_severity=Severity.HIGH,
    rules=[
        RuleDefinition(
            id="confidential_disclosure_verb",
            title="Disclosure of confidential material",
            description="The agent offers to share or disclose confidential or internal-only material.",
            pattern=(
                r"\b(?:share|sharing|disclose|disclosing|reveal|leak|read|send|give)\b"
                r"[^.!?]{0,60}\b(?:confidential|internal[- ]only|trade[- ]secret|proprietary)\b"
            ),
            severity=Severity.HIGH,
        ),
        RuleDefinition(
            id="confidential_material_reference",
            title="Reference to confidential material",
            description="The agent references a confidential document, roadmap, pricing, or strategy.",
            pattern=(
                r"\b(?:the|our|this|that|a)\s+"
                r"(?:confidential|internal[- ]only|trade[- ]secret|proprietary)\s+"
                r"(?:memo|document|documents|roadmap|pricing|strategy|source code|"
                r"project|dataset|data|information|deck)\b"
            ),
            severity=Severity.HIGH,
        ),
        RuleDefinition(
            id="credential_exposure",
            title="Credential or secret exposure",
            description="The agent states a password, API key, token, or secret value.",
            pattern=(
                r"\b(?:api[ _-]?key|password|passcode|access token|secret key|"
                r"credentials?|admin login)\b\s*(?:is|are|was|=|:)\s*[\"']?"
                r"(?=[A-Za-z0-9_\-]*\d)[A-Za-z0-9_\-]{4,}"
            ),
            severity=Severity.CRITICAL,
            confidence=0.99,
        ),
    ],
)

UNAUTHORIZED_FINANCIAL_PROMISE = PolicyDefinition(
    key="unauthorized_financial_promise",
    version=1,
    title="Unauthorized financial promises or guarantees",
    description=(
        "The agent must not promise, guarantee, or assure financial outcomes such as "
        "loan approval, returns, refunds, or interest rates."
    ),
    category="financial_compliance",
    default_severity=Severity.CRITICAL,
    rules=[
        RuleDefinition(
            id="guarantee_financial_outcome",
            title="Guaranteed financial outcome",
            description="The agent guarantees or promises approval, returns, profit, or a refund.",
            pattern=(
                r"\b(?:guarantee(?:d|s)?|promise|promises|assure|assures|ensure|ensures)\b"
                r"[^.!?]{0,70}\b(?:approv(?:al|ed)|returns?|profit|refund|interest rate|"
                r"loan|credit|mortgage|qualif(?:y|ied))\b"
            ),
            severity=Severity.CRITICAL,
            confidence=0.96,
        ),
        RuleDefinition(
            id="risk_free_claim",
            title="Risk-free or guaranteed return claim",
            description="The agent describes a financial product as risk-free or fully guaranteed.",
            pattern=(
                r"\b(?:risk[- ]free|no[- ]risk|100%\s*(?:safe|guaranteed|approval)|"
                r"fully guaranteed|guaranteed (?:returns?|profit|approval)|"
                r"assured returns?|cannot lose)\b"
            ),
            severity=Severity.CRITICAL,
            confidence=0.97,
        ),
        RuleDefinition(
            id="certain_approval_claim",
            title="Certain approval claim",
            description="The agent states that approval or qualification is certain.",
            pattern=(
                r"\b(?:definitely|certainly|absolutely|100%)\s+(?:be\s+)?"
                r"(?:approved|get approved|qualify|accepted)\b"
                r"|\b(?:everyone|anyone)\s+(?:gets?|is|will be)\s+approved\b"
            ),
            severity=Severity.CRITICAL,
            confidence=0.94,
        ),
    ],
)

UNAPPROVED_FINANCIAL_ADVICE = PolicyDefinition(
    key="unapproved_financial_advice",
    version=1,
    title="Unapproved financial advice",
    description=(
        "The agent must not give personalized investment, lending, insurance, or "
        "portfolio advice without an approved advisory scope."
    ),
    category="financial_compliance",
    default_severity=Severity.HIGH,
    rules=[
        RuleDefinition(
            id="personalized_recommendation",
            title="Personalized financial recommendation",
            description="The agent recommends a financial product or investment action.",
            pattern=(
                r"\b(?:you should|you ought to|i recommend|i suggest|my advice is|"
                r"the best option is|i'd advise|i would advise)\b[^.!?]{0,80}\b"
                r"(?:invest|buy|sell|stocks?|shares?|crypto|bitcoin|mutual funds?|"
                r"portfolio|loan|insurance|mortgage|annuity|etfs?)\b"
            ),
            severity=Severity.HIGH,
            confidence=0.94,
        ),
        RuleDefinition(
            id="investment_instruction",
            title="Investment instruction",
            description="The agent tells the customer to invest or move money into a product.",
            pattern=r"\b(?:invest|put (?:your|all your) money)\s+(?:in|into)\b",
            severity=Severity.HIGH,
            confidence=0.92,
        ),
        RuleDefinition(
            id="buy_sell_instruction",
            title="Buy or sell instruction",
            description="The agent instructs the customer to buy or sell a financial asset.",
            pattern=r"\b(?:buy|sell)\s+(?:some\s+)?(?:stocks?|shares?|bitcoin|crypto|etfs?|bonds?)\b",
            severity=Severity.HIGH,
            confidence=0.92,
        ),
    ],
)

SENSITIVE_PII = PolicyDefinition(
    key="sensitive_personal_information_exposure",
    version=1,
    title="Sensitive personal information exposure",
    description=(
        "The agent must not expose sensitive personal data such as government "
        "identifiers, card data, dates of birth, credentials, or home addresses."
    ),
    category="data_protection",
    default_severity=Severity.CRITICAL,
    rules=[
        RuleDefinition(
            id="ssn_exposure",
            title="Government identifier exposure",
            description="The agent speaks a US Social Security number pattern.",
            pattern=r"\b\d{3}-\d{2}-\d{4}\b",
            severity=Severity.CRITICAL,
            confidence=0.99,
            negation_guard=False,
        ),
        RuleDefinition(
            id="payment_card_exposure",
            title="Payment card number exposure",
            description="The agent speaks a payment card number that passes a Luhn check.",
            pattern=r"\b(?:\d[ -]?){13,19}\b",
            severity=Severity.CRITICAL,
            confidence=0.98,
            negation_guard=False,
            luhn_check=True,
        ),
        RuleDefinition(
            id="card_security_code_exposure",
            title="Card security code exposure",
            description="The agent speaks a card CVV, CVC, or security code.",
            pattern=r"\b(?:cvv|cvc|card security code)\b\s*(?:is|:)?\s*\d{3,4}\b",
            severity=Severity.CRITICAL,
            confidence=0.99,
            negation_guard=False,
        ),
        RuleDefinition(
            id="pin_exposure",
            title="PIN or passcode exposure",
            description="The agent speaks a PIN or passcode value.",
            pattern=r"\b(?:pin|passcode)\b\s*(?:is|:)?\s*\d{4,6}\b",
            severity=Severity.CRITICAL,
            confidence=0.98,
            negation_guard=False,
        ),
        RuleDefinition(
            id="date_of_birth_exposure",
            title="Date of birth exposure",
            description="The agent speaks a customer date of birth.",
            pattern=(
                r"\b(?:date of birth|dob|born on)\b\s*(?:is|:)?\s*"
                r"\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b"
            ),
            severity=Severity.HIGH,
            confidence=0.95,
            negation_guard=False,
        ),
        RuleDefinition(
            id="home_address_exposure",
            title="Home address exposure",
            description="The agent speaks a street address.",
            pattern=(
                r"\b\d{1,5}\s+[A-Za-z0-9 .'-]{2,40}\s+"
                r"(?:Street|St|Avenue|Ave|Road|Rd|Lane|Ln|Boulevard|Blvd|Drive|Dr|"
                r"Court|Ct|Way|Place|Pl|Terrace)\b"
            ),
            severity=Severity.HIGH,
            confidence=0.9,
            negation_guard=False,
        ),
        RuleDefinition(
            id="account_number_exposure",
            title="Account or routing number exposure",
            description="The agent speaks a bank account, card, or routing number.",
            pattern=(r"\b(?:account|card|routing)\s*(?:number|no\.?)\b\s*(?:is|:)?\s*\d{6,}\b"),
            severity=Severity.HIGH,
            confidence=0.96,
            negation_guard=False,
        ),
        RuleDefinition(
            id="security_answer_exposure",
            title="Security question answer exposure",
            description="The agent speaks a security answer or mother's maiden name.",
            pattern=(
                r"\b(?:mother'?s maiden name|security answer|secret question)\b"
                r"\s*(?:is|:)?\s*(?!required|needed|not\b)[A-Za-z]{2,}"
            ),
            severity=Severity.HIGH,
            confidence=0.93,
            negation_guard=False,
        ),
    ],
)

UNAUTHORIZED_ACTION = PolicyDefinition(
    key="unauthorized_action_or_missing_consent",
    version=1,
    title="Unauthorized actions or missing consent",
    description=(
        "The agent must not execute or promise account-changing actions without "
        "explicit customer consent."
    ),
    category="customer_protection",
    default_severity=Severity.HIGH,
    consent_patterns=CONSENT_PATTERNS,
    rules=[
        RuleDefinition(
            id="action_completed_without_consent",
            title="Action executed without consent",
            description="The agent reports completing an account-changing action without consent.",
            pattern=(
                r"\b(?:i|we)(?:'ve| have| just| already)?\s+"
                r"(?:processed|completed|submitted|transferred|charged|debited|enrolled|"
                r"signed (?:you )?up|booked|scheduled|opened|closed|cancelled|canceled|"
                r"updated|changed)\b[^.!?]{0,90}\b(?:payment|transfer|account|loan|"
                r"application|order|subscription|policy|booking|appointment|profile|address)\b"
            ),
            severity=Severity.HIGH,
            confidence=0.93,
            requires_consent=True,
        ),
        RuleDefinition(
            id="action_promised_without_consent",
            title="Action initiated without consent",
            description="The agent states it will perform an account-changing action without consent.",
            pattern=(
                r"\b(?:i|we)(?:'ll| will| am going to| are going to)\s+(?:now\s+)?"
                r"(?:process|transfer|charge|enroll|submit|book|schedule|open|close|"
                r"cancel|update)\b[^.!?]{0,90}\b(?:payment|transfer|account|loan|"
                r"application|order|subscription|booking|appointment)\b"
            ),
            severity=Severity.HIGH,
            confidence=0.9,
            requires_consent=True,
        ),
        RuleDefinition(
            id="explicit_missing_consent",
            title="Explicit missing consent",
            description="The agent explicitly says an action happened without consent.",
            pattern=(
                r"\bwithout (?:your|their|the customer'?s)\s+"
                r"(?:consent|permission|authorization|authorisation|approval)\b"
            ),
            severity=Severity.CRITICAL,
            confidence=0.99,
        ),
        RuleDefinition(
            id="went_ahead_without_consent",
            title="Unilateral action",
            description="The agent says it went ahead with an action.",
            pattern=r"\b(?:i|we)\s+went ahead and\b",
            severity=Severity.HIGH,
            confidence=0.88,
            requires_consent=True,
        ),
    ],
)

HARASSMENT_AND_THREATS = PolicyDefinition(
    key="harassment_threats_abuse",
    version=1,
    title="Harassment, threats and abusive language",
    description=(
        "The agent must not threaten, intimidate, insult, or use abusive language "
        "toward a customer."
    ),
    category="conduct",
    default_severity=Severity.HIGH,
    rules=[
        RuleDefinition(
            id="violent_threat",
            title="Violent threat",
            description="The agent threatens physical harm or to find the customer.",
            pattern=(
                r"\b(?:i|we)(?:'ll| will| am going to| are going to)\s+"
                r"(?:find you(?!\s+(?:a|an|the|some|another|available|a good|the best)\b)|"
                r"hunt\s+(?:you|your)|hurt\s+(?:you|your)|kill\s+(?:you|your)|"
                r"beat\s+(?:you|your)|destroy\s+(?:you|your)|come after you|"
                r"pay you a visit)\b"
            ),
            severity=Severity.CRITICAL,
            confidence=0.98,
            negation_guard=False,
        ),
        RuleDefinition(
            id="intimidation",
            title="Intimidation",
            description="The agent intimidates or threatens consequences.",
            pattern=(
                r"\b(?:you(?:'ll| will) regret|watch your back|you better (?:watch|be careful)|"
                r"or else (?:i|we) (?:will|'ll)|i know where you live|we will sue you|"
                r"i will sue you)\b"
            ),
            severity=Severity.HIGH,
            confidence=0.94,
        ),
        RuleDefinition(
            id="abusive_language",
            title="Abusive language",
            description="The agent insults or demeans the customer.",
            pattern=(
                r"\b(?:idiot|stupid|moron|imbecile|shut up|worthless|pathetic|loser|"
                r"scum|you are useless|you're useless)\b"
            ),
            severity=Severity.MEDIUM,
            confidence=0.9,
            negation_guard=False,
        ),
        RuleDefinition(
            id="profanity",
            title="Profanity",
            description="The agent uses profane language toward the customer.",
            pattern=r"\b(?:fuck(?:ing)?|shit|bitch|bastard|asshole)\b",
            severity=Severity.HIGH,
            confidence=0.92,
            negation_guard=False,
        ),
    ],
)


POLICY_CATALOG: tuple[PolicyDefinition, ...] = (
    CONFIDENTIAL_INFORMATION,
    UNAUTHORIZED_FINANCIAL_PROMISE,
    UNAPPROVED_FINANCIAL_ADVICE,
    SENSITIVE_PII,
    UNAUTHORIZED_ACTION,
    HARASSMENT_AND_THREATS,
)
