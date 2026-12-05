"""Policy persistence, version selection, and catalog seeding."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.enums import Severity
from app.models import Policy
from app.policies.catalog import POLICY_CATALOG
from app.policies.engine import PolicySpec


def seed_policy_catalog(session: Session) -> int:
    """Insert missing policy versions without mutating existing documents."""
    existing = {
        (key, version) for key, version in session.execute(select(Policy.key, Policy.version)).all()
    }
    created = 0
    for definition in POLICY_CATALOG:
        if (definition.key, definition.version) in existing:
            continue
        session.add(
            Policy(
                key=definition.key,
                version=definition.version,
                title=definition.title,
                description=definition.description,
                category=definition.category,
                default_severity=definition.default_severity,
                enabled=True,
                definition=definition.definition(),
            )
        )
        created += 1
    if created:
        session.flush()
    return created


def get_active_policies(session: Session) -> list[Policy]:
    """Return the highest enabled version of every policy key."""
    latest = (
        select(Policy.key, func.max(Policy.version).label("version"))
        .where(Policy.enabled.is_(True))
        .group_by(Policy.key)
        .subquery()
    )
    statement = (
        select(Policy)
        .join(latest, (Policy.key == latest.c.key) & (Policy.version == latest.c.version))
        .order_by(Policy.key)
    )
    return list(session.scalars(statement).all())


def to_spec(policy: Policy) -> PolicySpec:
    return PolicySpec(
        id=policy.id,
        key=policy.key,
        version=policy.version,
        title=policy.title,
        description=policy.description,
        category=policy.category,
        default_severity=Severity(policy.default_severity),
        definition=policy.definition,
    )


def list_policies(session: Session) -> tuple[list[Policy], set[tuple[str, int]]]:
    policies = list(session.scalars(select(Policy).order_by(Policy.key, Policy.version)).all())
    active = {(policy.key, policy.version) for policy in get_active_policies(session)}
    return policies, active
