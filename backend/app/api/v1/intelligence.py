from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_scoped_business, require_roles
from app.db.session import get_db
from app.models.business import BusinessProfile
from app.models.intelligence import (
    AudienceSegment,
    CompetitorProfile,
    IntelligenceReport,
    MarketingReport,
    MarketingStrategy,
)
from app.models.user import OrganizationMember, OrganizationRole
from app.schemas.intelligence import (
    AudienceSegmentCreate,
    AudienceSegmentRead,
    CompetitorCreate,
    CompetitorRead,
    IntelligenceGenerateRequest,
    IntelligenceReportRead,
    MarketingReportRead,
    MarketingStrategyRead,
    ReportGenerateRequest,
    StrategyGenerateRequest,
)
from app.services.intelligence import (
    compare_competitors,
    generate_intelligence_report,
    generate_marketing_report,
    generate_marketing_strategy,
)

router = APIRouter(prefix="/businesses/{business_id}", tags=["intelligence"])


@router.get("/intelligence", response_model=list[IntelligenceReportRead])
def list_intelligence_reports(
    business: BusinessProfile = Depends(get_scoped_business),
    db: Session = Depends(get_db),
) -> list[IntelligenceReport]:
    return (
        db.query(IntelligenceReport)
        .filter(IntelligenceReport.business_id == business.id)
        .order_by(IntelligenceReport.created_at.desc())
        .all()
    )


@router.post("/intelligence/generate", response_model=IntelligenceReportRead, status_code=status.HTTP_201_CREATED)
async def create_intelligence_report(
    payload: IntelligenceGenerateRequest,
    business: BusinessProfile = Depends(get_scoped_business),
    membership: OrganizationMember = Depends(
        require_roles([OrganizationRole.OWNER.value, OrganizationRole.MARKETING_MANAGER.value])
    ),
    db: Session = Depends(get_db),
) -> IntelligenceReport:
    return await generate_intelligence_report(
        db,
        business=business,
        user_id=membership.user_id,
        focus_area=payload.focus_area,
    )


@router.get("/audiences", response_model=list[AudienceSegmentRead])
def list_audiences(
    business: BusinessProfile = Depends(get_scoped_business),
    db: Session = Depends(get_db),
) -> list[AudienceSegment]:
    return (
        db.query(AudienceSegment)
        .filter(AudienceSegment.business_id == business.id)
        .order_by(AudienceSegment.created_at.desc())
        .all()
    )


@router.post("/audiences", response_model=AudienceSegmentRead, status_code=status.HTTP_201_CREATED)
def create_audience(
    payload: AudienceSegmentCreate,
    business: BusinessProfile = Depends(get_scoped_business),
    _: OrganizationMember = Depends(
        require_roles([OrganizationRole.OWNER.value, OrganizationRole.MARKETING_MANAGER.value])
    ),
    db: Session = Depends(get_db),
) -> AudienceSegment:
    seg = AudienceSegment(
        organization_id=business.organization_id,
        business_id=business.id,
        **payload.model_dump(),
    )
    db.add(seg)
    db.commit()
    db.refresh(seg)
    return seg


@router.get("/competitors", response_model=list[CompetitorRead])
def list_competitors(
    business: BusinessProfile = Depends(get_scoped_business),
    db: Session = Depends(get_db),
) -> list[CompetitorProfile]:
    return (
        db.query(CompetitorProfile)
        .filter(CompetitorProfile.business_id == business.id)
        .order_by(CompetitorProfile.researched_at.desc())
        .all()
    )


@router.post("/competitors", response_model=CompetitorRead, status_code=status.HTTP_201_CREATED)
def create_competitor(
    payload: CompetitorCreate,
    business: BusinessProfile = Depends(get_scoped_business),
    _: OrganizationMember = Depends(
        require_roles([OrganizationRole.OWNER.value, OrganizationRole.MARKETING_MANAGER.value])
    ),
    db: Session = Depends(get_db),
) -> CompetitorProfile:
    comp = CompetitorProfile(
        organization_id=business.organization_id,
        business_id=business.id,
        **payload.model_dump(),
    )
    db.add(comp)
    db.commit()
    db.refresh(comp)
    return comp


@router.post("/competitors/compare")
async def compare_business_competitors(
    business: BusinessProfile = Depends(get_scoped_business),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    comps = (
        db.query(CompetitorProfile)
        .filter(CompetitorProfile.business_id == business.id)
        .all()
    )
    names = [c.name for c in comps]
    return await compare_competitors(db, business=business, competitor_names=names)


@router.get("/strategies", response_model=list[MarketingStrategyRead])
def list_strategies(
    business: BusinessProfile = Depends(get_scoped_business),
    db: Session = Depends(get_db),
) -> list[MarketingStrategy]:
    return (
        db.query(MarketingStrategy)
        .filter(MarketingStrategy.business_id == business.id)
        .order_by(MarketingStrategy.created_at.desc())
        .all()
    )


@router.post("/strategies/generate", response_model=MarketingStrategyRead, status_code=status.HTTP_201_CREATED)
async def create_strategy(
    payload: StrategyGenerateRequest,
    business: BusinessProfile = Depends(get_scoped_business),
    membership: OrganizationMember = Depends(
        require_roles([OrganizationRole.OWNER.value, OrganizationRole.MARKETING_MANAGER.value])
    ),
    db: Session = Depends(get_db),
) -> MarketingStrategy:
    return await generate_marketing_strategy(
        db,
        business=business,
        user_id=membership.user_id,
        objective=payload.objective,
        monthly_budget=payload.monthly_budget,
        target_audience_summary=payload.target_audience_summary,
    )


@router.get("/reports", response_model=list[MarketingReportRead])
def list_reports(
    business: BusinessProfile = Depends(get_scoped_business),
    db: Session = Depends(get_db),
) -> list[MarketingReport]:
    return (
        db.query(MarketingReport)
        .filter(MarketingReport.business_id == business.id)
        .order_by(MarketingReport.created_at.desc())
        .all()
    )


@router.post("/reports/generate", response_model=MarketingReportRead, status_code=status.HTTP_201_CREATED)
def create_report(
    payload: ReportGenerateRequest,
    business: BusinessProfile = Depends(get_scoped_business),
    membership: OrganizationMember = Depends(
        require_roles([OrganizationRole.OWNER.value, OrganizationRole.MARKETING_MANAGER.value])
    ),
    db: Session = Depends(get_db),
) -> MarketingReport:
    return generate_marketing_report(
        db,
        business=business,
        user_id=membership.user_id,
        report_type=payload.report_type,
    )
