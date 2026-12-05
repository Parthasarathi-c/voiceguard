"""Policy catalog endpoints."""

from fastapi import APIRouter

from app.api.deps import DbSession
from app.schemas import PolicyOut
from app.services.policies import list_policies

router = APIRouter(prefix="/policies", tags=["policies"])


@router.get("", response_model=list[PolicyOut], summary="List every policy version")
def get_policies(db: DbSession) -> list[PolicyOut]:
    policies, active_keys = list_policies(db)
    result: list[PolicyOut] = []
    for policy in policies:
        item = PolicyOut.model_validate(policy)
        item.active = (policy.key, policy.version) in active_keys
        result.append(item)
    return result
