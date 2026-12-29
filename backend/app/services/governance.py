from dataclasses import dataclass
from typing import Any

from sqlalchemy.orm import Session

from app.models.business import AutonomyMode, BudgetConstraint, BusinessProfile
from app.models.marketing import AuditLog


@dataclass
class GovernanceDecision:
    decision: str  # "allow", "require_approval", "block"
    reason: str


def record_audit_log(
    db: Session,
    *,
    organization_id: str,
    actor_type: str,
    actor_id: str,
    action: str,
    resource_type: str,
    resource_id: str,
    business_id: str | None = None,
    details: dict[str, Any] | None = None,
) -> AuditLog:
    """Persist an immutable audit trail record."""
    entry = AuditLog(
        organization_id=organization_id,
        business_id=business_id,
        actor_type=actor_type,
        actor_id=actor_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        details=details or {},
    )
    db.add(entry)
    return entry


def evaluate_campaign_action(
    business: BusinessProfile,
    constraints: BudgetConstraint | None,
    *,
    daily_budget: float,
    objective: str,
) -> GovernanceDecision:
    """Deterministic safety & governance check. Never bypassed by LLMs."""
    if business.emergency_stop:
        return GovernanceDecision(
            decision="block",
            reason="Global emergency stop is active for this business workspace.",
        )

    if constraints:
        if daily_budget > constraints.max_daily_budget:
            return GovernanceDecision(
                decision="block",
                reason=(
                    f"Proposed daily budget ({daily_budget}) exceeds max_daily_budget "
                    f"({constraints.max_daily_budget})."
                ),
            )
        if objective not in constraints.allowed_objectives:
            return GovernanceDecision(
                decision="block",
                reason=f"Objective '{objective}' is not in allowed_objectives.",
            )
        if (
            business.autonomy_mode == AutonomyMode.AUTONOMOUS.value
            and daily_budget > constraints.require_approval_above
        ):
            return GovernanceDecision(
                decision="require_approval",
                reason=(
                    f"Daily budget ({daily_budget}) exceeds autonomous threshold "
                    f"({constraints.require_approval_above})."
                ),
            )

    if business.autonomy_mode in (AutonomyMode.ADVISORY.value, AutonomyMode.APPROVAL.value):
        return GovernanceDecision(
            decision="require_approval",
            reason=f"Business is in '{business.autonomy_mode}' mode; human approval required.",
        )

    return GovernanceDecision(decision="allow", reason="Within autonomous safety limits.")
