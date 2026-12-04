#!/usr/bin/env python
"""Seed the synthetic demo dataset into the configured database."""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import delete  # noqa: E402

from app.config import get_settings  # noqa: E402
from app.db import Database  # noqa: E402
from app.demo import seed_demo_conversations  # noqa: E402
from app.evaluation.llm.factory import build_llm_provider  # noqa: E402
from app.models import AuditEvent, Base, Conversation, Finding  # noqa: E402
from app.services.policies import (  # noqa: E402
    get_active_policies,
    seed_policy_catalog,
    to_spec,
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--force",
        action="store_true",
        help="Delete existing conversations and recreate the demo dataset.",
    )
    args = parser.parse_args()

    settings = get_settings()
    database = Database(settings)
    database.wait_until_ready(settings.database_connect_retries)
    Base.metadata.create_all(database.engine)
    provider = build_llm_provider(settings)
    with database.session() as session:
        seed_policy_catalog(session)
        if args.force:
            session.execute(delete(AuditEvent))
            session.execute(delete(Finding))
            session.execute(delete(Conversation))
            session.flush()
        policies = [to_spec(policy) for policy in get_active_policies(session)]
        created = seed_demo_conversations(session, provider, policies, force=args.force)
    database.dispose()
    print(f"Seeded {created} synthetic demo conversations.")


if __name__ == "__main__":
    main()
