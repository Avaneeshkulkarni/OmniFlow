from datetime import date
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_scoped_business, require_roles
from app.db.session import get_db
from app.models.business import BusinessProfile
from app.models.growth import Experiment, ExperimentVariant, OptimizationRecommendation
from app.models.user import OrganizationMember, OrganizationRole
from app.schemas.growth import (
    ExperimentCreateRequest,
    ExperimentRead,
    OptimizationRead,
    SandboxRequest,
)
from app.services.governance import record_audit_log
from app.services.growth import (
    analyze_and_propose_optimizations,
    compute_analytics_breakdown,
    evaluate_experiment_significance,
    simulate_sandbox_scenarios,
)

router = APIRouter(prefix="/businesses/{business_id}", tags=["growth"])


@router.get("/analytics")
def get_analytics(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    business: BusinessProfile = Depends(get_scoped_business),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return compute_analytics_breakdown(
        db, business, start_date=start_date, end_date=end_date
    )


@router.get("/optimizations", response_model=list[OptimizationRead])
def list_optimizations(
    business: BusinessProfile = Depends(get_scoped_business),
    db: Session = Depends(get_db),
) -> list[OptimizationRecommendation]:
    return (
        db.query(OptimizationRecommendation)
        .filter(OptimizationRecommendation.business_id == business.id)
        .order_by(OptimizationRecommendation.created_at.desc())
        .all()
    )


@router.post("/optimizations/analyze", response_model=list[OptimizationRead], status_code=status.HTTP_201_CREATED)
def run_optimization_analysis(
    business: BusinessProfile = Depends(get_scoped_business),
    membership: OrganizationMember = Depends(
        require_roles([OrganizationRole.OWNER.value, OrganizationRole.MARKETING_MANAGER.value])
    ),
    db: Session = Depends(get_db),
) -> list[OptimizationRecommendation]:
    return analyze_and_propose_optimizations(db, business=business, user_id=membership.user_id)


@router.post("/optimizations/{rec_id}/apply", response_model=OptimizationRead)
def apply_optimization(
    rec_id: str,
    business: BusinessProfile = Depends(get_scoped_business),
    membership: OrganizationMember = Depends(
        require_roles([OrganizationRole.OWNER.value, OrganizationRole.MARKETING_MANAGER.value])
    ),
    db: Session = Depends(get_db),
) -> OptimizationRecommendation:
    if business.emergency_stop:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Emergency stop is active; optimization actions are blocked.",
        )
    rec = (
        db.query(OptimizationRecommendation)
        .filter(
            OptimizationRecommendation.id == rec_id,
            OptimizationRecommendation.business_id == business.id,
        )
        .first()
    )
    if not rec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recommendation not found")
    rec.status = "applied"
    record_audit_log(
        db,
        organization_id=business.organization_id,
        business_id=business.id,
        actor_type="user",
        actor_id=membership.user_id,
        action="optimization.applied",
        resource_type="optimization_recommendation",
        resource_id=rec.id,
    )
    db.commit()
    db.refresh(rec)
    return rec


@router.get("/experiments", response_model=list[ExperimentRead])
def list_experiments(
    business: BusinessProfile = Depends(get_scoped_business),
    db: Session = Depends(get_db),
) -> list[Experiment]:
    return (
        db.query(Experiment)
        .filter(Experiment.business_id == business.id)
        .order_by(Experiment.created_at.desc())
        .all()
    )


@router.post("/experiments", response_model=ExperimentRead, status_code=status.HTTP_201_CREATED)
def create_experiment(
    payload: ExperimentCreateRequest,
    business: BusinessProfile = Depends(get_scoped_business),
    _: OrganizationMember = Depends(
        require_roles([OrganizationRole.OWNER.value, OrganizationRole.MARKETING_MANAGER.value])
    ),
    db: Session = Depends(get_db),
) -> Experiment:
    exp = Experiment(
        organization_id=business.organization_id,
        business_id=business.id,
        name=payload.name,
        hypothesis=payload.hypothesis,
        experiment_type=payload.experiment_type,
        min_sample_size=payload.min_sample_size,
    )
    db.add(exp)
    db.flush()
    for v in payload.variants:
        db.add(ExperimentVariant(experiment_id=exp.id, **v.model_dump()))
    db.commit()
    db.refresh(exp)
    return exp


@router.post("/experiments/{experiment_id}/evaluate", response_model=ExperimentRead)
def evaluate_experiment(
    experiment_id: str,
    business: BusinessProfile = Depends(get_scoped_business),
    db: Session = Depends(get_db),
) -> Experiment:
    exp = (
        db.query(Experiment)
        .filter(Experiment.id == experiment_id, Experiment.business_id == business.id)
        .first()
    )
    if not exp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Experiment not found")
    evaluate_experiment_significance(exp)
    if exp.status == "concluded" and exp.conclusion_note:
        from app.models.agents import AgentMemory

        title = f"Experiment Result: {exp.name}"
        exists = (
            db.query(AgentMemory)
            .filter(AgentMemory.business_id == business.id, AgentMemory.title == title)
            .first()
        )
        if not exists:
            db.add(
                AgentMemory(
                    organization_id=business.organization_id,
                    business_id=business.id,
                    memory_type="experiment",
                    title=title,
                    content=exp.conclusion_note,
                    tags=[exp.experiment_type, "experiment"],
                    outcome_status="positive",
                )
            )
    db.commit()
    db.refresh(exp)
    return exp


@router.post("/sandbox/simulate")
def simulate_sandbox(
    payload: SandboxRequest,
    business: BusinessProfile = Depends(get_scoped_business),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return simulate_sandbox_scenarios(
        db, business, [s.model_dump() for s in payload.scenarios]
    )
