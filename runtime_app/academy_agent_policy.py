"""Pure authorization checks; authenticated grants must come from trusted server."""
from dataclasses import dataclass
import math

OWNER_ONLY = frozenset({"production.deploy", "permissions.change", "billing.spend", "data.delete", "agent.grant"})

@dataclass(frozen=True)
class Grant:
    tenant: str
    project: str
    agent: str
    actions: frozenset
    expires_at: float

def authorize(grant, tenant, project, agent, action, now):
    if not isinstance(grant, Grant):
        return False
    if not all(isinstance(x, str) and x.strip() for x in (tenant, project, agent, action)):
        return False
    if not isinstance(grant.actions, frozenset):
        return False
    if not isinstance(now, (int, float)) or not isinstance(grant.expires_at, (int, float)):
        return False
    if not math.isfinite(now) or not math.isfinite(grant.expires_at):
        return False
    return (now < grant.expires_at and
            (tenant, project, agent) == (grant.tenant, grant.project, grant.agent)
            and action not in OWNER_ONLY and action in grant.actions)
