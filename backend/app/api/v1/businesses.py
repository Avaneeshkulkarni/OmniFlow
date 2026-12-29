from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.deps import get_org_membership, get_scoped_business, require_roles
from app.db.session import get_db
from app.models.business import BrandIdentityProfile, BudgetConstraint, BusinessProfile
from app.models.marketing import ApprovalRequest, AuditLog, Campaign, MarketingMetric
from app.models.user import OrganizationMember, OrganizationRole
from app.schemas.common import (
    BrandIdentityRead,
    BrandIdentityUpsert,
    BudgetConstraintRead,
    BudgetConstraintUpsert,
    BusinessCreate,
    BusinessRead,
    DashboardSummary,
)
from app.services.governance import record_audit_log

router = APIRouter(prefix="/businesses", tags=["businesses"])


@router.get("", response_model=list[BusinessRead])
def list_businesses(
    membership: OrganizationMember = Depends(get_org_membership),
    db: Session = Depends(get_db),
) -> list[BusinessProfile]:
    return (
        db.query(BusinessProfile)
        .filter(
            BusinessProfile.organization_id == membership.organization_id,
            BusinessProfile.deleted_at.is_(None),
        )
        .order_by(BusinessProfile.created_at.desc())
        .all()
    )


@router.post("", response_model=BusinessRead, status_code=status.HTTP_201_CREATED)
def create_business(
    payload: BusinessCreate,
    membership: OrganizationMember = Depends(
        require_roles([OrganizationRole.OWNER.value, OrganizationRole.MARKETING_MANAGER.value])
    ),
    db: Session = Depends(get_db),
) -> BusinessProfile:
    business = BusinessProfile(
        organization_id=membership.organization_id,
        **payload.model_dump(),
    )
    db.add(business)
    db.flush()

    default_constraints = BudgetConstraint(
        organization_id=membership.organization_id,
        business_id=business.id,
    )
    db.add(default_constraints)

    record_audit_log(
        db,
        organization_id=membership.organization_id,
        business_id=business.id,
        actor_type="user",
        actor_id=membership.user_id,
        action="business.created",
        resource_type="business_profile",
        resource_id=business.id,
        details={"name": business.name, "autonomy_mode": business.autonomy_mode},
    )
    db.commit()
    db.refresh(business)
    return business


@router.get("/{business_id}", response_model=BusinessRead)
def get_business(
    business: BusinessProfile = Depends(get_scoped_business),
) -> BusinessProfile:
    return business


@router.put("/{business_id}/brand-identity", response_model=BrandIdentityRead)
def upsert_brand_identity(
    payload: BrandIdentityUpsert,
    business: BusinessProfile = Depends(get_scoped_business),
    membership: OrganizationMember = Depends(
        require_roles([OrganizationRole.OWNER.value, OrganizationRole.MARKETING_MANAGER.value])
    ),
    db: Session = Depends(get_db),
) -> BrandIdentityProfile:
    brand = (
        db.query(BrandIdentityProfile)
        .filter(BrandIdentityProfile.business_id == business.id)
        .first()
    )
    if brand:
        for key, value in payload.model_dump().items():
            setattr(brand, key, value)
    else:
        brand = BrandIdentityProfile(
            organization_id=business.organization_id,
            business_id=business.id,
            **payload.model_dump(),
        )
        db.add(brand)

    record_audit_log(
        db,
        organization_id=business.organization_id,
        business_id=business.id,
        actor_type="user",
        actor_id=membership.user_id,
        action="brand_identity.updated",
        resource_type="brand_identity_profile",
        resource_id=business.id,
    )
    db.commit()
    db.refresh(brand)
    return brand


@router.get("/{business_id}/brand-identity", response_model=BrandIdentityRead)
def get_brand_identity(
    business: BusinessProfile = Depends(get_scoped_business),
    db: Session = Depends(get_db),
) -> BrandIdentityProfile:
    brand = (
        db.query(BrandIdentityProfile)
        .filter(BrandIdentityProfile.business_id == business.id)
        .first()
    )
    if not brand:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Brand identity profile not configured yet",
        )
    return brand


@router.put("/{business_id}/budget-constraints", response_model=BudgetConstraintRead)
def update_budget_constraints(
    payload: BudgetConstraintUpsert,
    business: BusinessProfile = Depends(get_scoped_business),
    membership: OrganizationMember = Depends(require_roles([OrganizationRole.OWNER.value])),
    db: Session = Depends(get_db),
) -> BudgetConstraint:
    constraint = (
        db.query(BudgetConstraint)
        .filter(BudgetConstraint.business_id == business.id)
        .first()
    )
    if not constraint:
        constraint = BudgetConstraint(
            organization_id=business.organization_id,
            business_id=business.id,
            **payload.model_dump(),
        )
        db.add(constraint)
    else:
        for key, value in payload.model_dump().items():
            setattr(constraint, key, value)

    record_audit_log(
        db,
        organization_id=business.organization_id,
        business_id=business.id,
        actor_type="user",
        actor_id=membership.user_id,
        action="budget_constraints.updated",
        resource_type="budget_constraint",
        resource_id=business.id,
        details=payload.model_dump(),
    )
    db.commit()
    db.refresh(constraint)
    return constraint


@router.get("/{business_id}/budget-constraints", response_model=BudgetConstraintRead)
def get_budget_constraints(
    business: BusinessProfile = Depends(get_scoped_business),
    db: Session = Depends(get_db),
) -> BudgetConstraint:
    constraint = (
        db.query(BudgetConstraint)
        .filter(BudgetConstraint.business_id == business.id)
        .first()
    )
    if not constraint:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
    return constraint


@router.post("/{business_id}/emergency-stop", response_model=BusinessRead)
def toggle_emergency_stop(
    active: bool,
    business: BusinessProfile = Depends(get_scoped_business),
    membership: OrganizationMember = Depends(
        require_roles([OrganizationRole.OWNER.value, OrganizationRole.MARKETING_MANAGER.value])
    ),
    db: Session = Depends(get_db),
) -> BusinessProfile:
    business.emergency_stop = active
    record_audit_log(
        db,
        organization_id=business.organization_id,
        business_id=business.id,
        actor_type="user",
        actor_id=membership.user_id,
        action="business.emergency_stop_toggled",
        resource_type="business_profile",
        resource_id=business.id,
        details={"emergency_stop": active},
    )
    db.commit()
    db.refresh(business)
    return business


@router.get("/{business_id}/dashboard", response_model=DashboardSummary)
def get_dashboard_summary(
    business: BusinessProfile = Depends(get_scoped_business),
    db: Session = Depends(get_db),
) -> DashboardSummary:
    agg = (
        db.query(
            func.coalesce(func.sum(MarketingMetric.spend), 0.0),
            func.coalesce(func.sum(MarketingMetric.impressions), 0),
            func.coalesce(func.sum(MarketingMetric.clicks), 0),
            func.coalesce(func.sum(MarketingMetric.conversions), 0),
            func.coalesce(func.sum(MarketingMetric.platform_reported_revenue), 0.0),
        )
        .filter(MarketingMetric.business_id == business.id)
        .one()
    )
    total_spend, impressions, clicks, conversions, revenue = (
        float(agg[0]),
        int(agg[1]),
        int(agg[2]),
        int(agg[3]),
        float(agg[4]),
    )
    has_metrics = (
        db.query(MarketingMetric.id).filter(MarketingMetric.business_id == business.id).first()
        is not None
    )
    sim_count = (
        db.query(MarketingMetric.id)
        .filter(MarketingMetric.business_id == business.id, MarketingMetric.is_simulated.is_(True))
        .count()
    )

    ctr = round((clicks / impressions) * 100, 2) if impressions > 0 else 0.0
    cpc = round(total_spend / clicks, 2) if clicks > 0 else 0.0
    cpa = round(total_spend / conversions, 2) if conversions > 0 else 0.0
    roas = round(revenue / total_spend, 2) if total_spend > 0 else 0.0

    active_campaigns = (
        db.query(Campaign)
        .filter(Campaign.business_id == business.id, Campaign.status == "active")
        .count()
    )
    pending_approvals = (
        db.query(ApprovalRequest)
        .filter(ApprovalRequest.business_id == business.id, ApprovalRequest.status == "pending")
        .count()
    )
    audits = (
        db.query(AuditLog)
        .filter(AuditLog.business_id == business.id)
        .order_by(AuditLog.created_at.desc())
        .limit(10)
        .all()
    )

    return DashboardSummary(
        business_id=business.id,
        is_data_simulated=(sim_count > 0) or not has_metrics,
        data_notice=(
            "Showing live connected metrics."
            if has_metrics and sim_count == 0
            else "No live ad platform metrics ingested yet; connect Meta Ads or run a simulation."
        ),
        total_spend=total_spend,
        impressions=impressions,
        clicks=clicks,
        conversions=conversions,
        ctr=ctr,
        cpc=cpc,
        cpa=cpa,
        roas=roas,
        active_campaigns=active_campaigns,
        pending_approvals=pending_approvals,
        emergency_stop=business.emergency_stop,
        autonomy_mode=business.autonomy_mode,
        recent_audit_actions=[
            {
                "id": a.id,
                "action": a.action,
                "actor_type": a.actor_type,
                "created_at": a.created_at.isoformat(),
                "details": a.details,
            }
            for a in audits
        ],
    )
