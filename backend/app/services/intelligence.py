from datetime import UTC, datetime

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.business import BudgetConstraint, BusinessProfile
from app.models.intelligence import (
    AudienceSegment,
    IntelligenceReport,
    MarketingReport,
    MarketingStrategy,
)
from app.models.marketing import MarketingMetric
from app.providers.llm import get_llm_provider
from app.services.governance import record_audit_log


async def generate_intelligence_report(
    db: Session,
    *,
    business: BusinessProfile,
    user_id: str,
    focus_area: str,
) -> IntelligenceReport:
    """Generate a traceable business intelligence & SWOT report (explicitly labelled if simulated)."""
    llm = get_llm_provider()
    llm_res = await llm.generate(
        f"Generate market intelligence summary for {business.name} ({business.industry}) focusing on: {focus_area}"
    )

    now_iso = datetime.now(UTC).isoformat()
    report = IntelligenceReport(
        organization_id=business.organization_id,
        business_id=business.id,
        title=f"{business.name} — Market Intelligence ({focus_area[:60]})",
        market_summary=llm_res.content,
        opportunity_score=74.0 if llm_res.is_simulated else 80.0,
        swot_analysis={
            "strengths": [f"Focused positioning in {business.industry}", "Agile digital execution"],
            "weaknesses": ["Limited historical cross-channel attribution data"],
            "opportunities": ["High-intent social & search acquisition", "Creative A/B testing"],
            "threats": ["Rising CPMs in peak seasonal periods"],
        },
        trends=[
            f"Short-form video creative dominance in {business.industry}",
            "First-party audience retargeting efficiency",
        ],
        sources=[
            {
                "label": "Business Profile & Internal Workspace",
                "url": business.website_url or "internal://business-profile",
                "retrieved_at": now_iso,
                "is_simulated": llm_res.is_simulated,
            }
        ],
        is_simulated=llm_res.is_simulated,
    )
    db.add(report)

    # Seed an initial persona if none exist yet for this business
    existing_persona = (
        db.query(AudienceSegment).filter(AudienceSegment.business_id == business.id).first()
    )
    if not existing_persona:
        db.add(
            AudienceSegment(
                organization_id=business.organization_id,
                business_id=business.id,
                name=f"Core {business.industry} Buyers",
                demographics="Adults 22–40, urban & tier-1/2 digital shoppers",
                pain_points=["Price-to-quality uncertainty", "Delivery speed"],
                interests=[business.industry, "Online shopping", "Product reviews"],
                recommended_channels=["meta", "instagram", "google_search"],
            )
        )

    record_audit_log(
        db,
        organization_id=business.organization_id,
        business_id=business.id,
        actor_type="agent",
        actor_id="marketing_intelligence",
        action="intelligence_report.generated",
        resource_type="intelligence_report",
        resource_id="pending",
        details={"user_id": user_id, "is_simulated": llm_res.is_simulated},
    )
    db.commit()
    db.refresh(report)
    return report


def generate_marketing_strategy(
    db: Session,
    *,
    business: BusinessProfile,
    user_id: str,
    objective: str,
    monthly_budget: float,
    target_audience_summary: str,
) -> MarketingStrategy:
    """Generate a deterministic, budget-bounded marketing strategy & 4-week calendar."""
    constraints = (
        db.query(BudgetConstraint)
        .filter(BudgetConstraint.business_id == business.id)
        .first()
    )
    effective_budget = monthly_budget
    assumptions = [
        f"Target audience: {target_audience_summary}",
        "Channel split assumes Meta Marketing API as primary initial paid channel.",
    ]
    if constraints and monthly_budget > constraints.max_monthly_budget:
        effective_budget = constraints.max_monthly_budget
        assumptions.append(
            f"Requested budget ({monthly_budget}) capped to max_monthly_budget ({constraints.max_monthly_budget})."
        )

    channel_allocation = [
        {"channel": "Meta Ads (Feed & Reels)", "share_pct": 60, "budget": round(effective_budget * 0.6, 2)},
        {"channel": "Meta Retargeting", "share_pct": 25, "budget": round(effective_budget * 0.25, 2)},
        {"channel": "Organic Social & Content", "share_pct": 15, "budget": round(effective_budget * 0.15, 2)},
    ]
    funnel_design = {
        "tofu": "Short-form video & awareness hooks",
        "mofu": "Product benefits, social proof, and carousel comparisons",
        "bofu": "Dynamic retargeting with clear offer & CTA",
    }
    campaign_calendar = [
        {"week": 1, "focus": "Launch core prospecting + 3 creative variants"},
        {"week": 2, "focus": "Evaluate CTR/CPC & launch retargeting ad set"},
        {"week": 3, "focus": "Run controlled headline/audience A/B test"},
        {"week": 4, "focus": "Scale winning ad set within safety caps & refresh fatigued creatives"},
    ]

    strategy = MarketingStrategy(
        organization_id=business.organization_id,
        business_id=business.id,
        title=f"{business.name} — {objective.title()} Strategy",
        objective=objective,
        monthly_budget=effective_budget,
        channel_allocation=channel_allocation,
        funnel_design=funnel_design,
        campaign_calendar=campaign_calendar,
        assumptions=assumptions,
        status="draft",
    )
    db.add(strategy)
    record_audit_log(
        db,
        organization_id=business.organization_id,
        business_id=business.id,
        actor_type="agent",
        actor_id="marketing_strategy",
        action="strategy.generated",
        resource_type="marketing_strategy",
        resource_id="pending",
        details={"user_id": user_id, "monthly_budget": effective_budget, "objective": objective},
    )
    db.commit()
    db.refresh(strategy)
    return strategy


def generate_marketing_report(
    db: Session,
    *,
    business: BusinessProfile,
    user_id: str,
    report_type: str,
) -> MarketingReport:
    """Compile a MarketingReport strictly from actual DB metrics (never fabricated)."""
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
    spend, impr, clicks, conv, rev = float(agg[0]), int(agg[1]), int(agg[2]), int(agg[3]), float(agg[4])
    has_live = (
        db.query(MarketingMetric.id)
        .filter(MarketingMetric.business_id == business.id, MarketingMetric.is_simulated.is_(False))
        .first()
        is not None
    )
    roas = round(rev / spend, 2) if spend > 0 else 0.0
    ctr = round((clicks / impr) * 100, 2) if impr > 0 else 0.0

    snapshot = {
        "spend": spend,
        "impressions": impr,
        "clicks": clicks,
        "conversions": conv,
        "platform_reported_revenue": rev,
        "roas": roas,
        "ctr": ctr,
    }
    recs = (
        ["Connect Meta Ads or ingest campaign metrics to unlock live optimization recommendations."]
        if spend == 0
        else [
            f"Current ROAS is {roas}x with {ctr}% CTR; review top-performing ad sets for scaling."
        ]
    )

    report = MarketingReport(
        organization_id=business.organization_id,
        business_id=business.id,
        report_type=report_type,
        title=f"{business.name} — {report_type.title()} Marketing Report",
        summary=(
            f"Aggregated {report_type} performance: Spend {business.currency} {spend:,.2f}, "
            f"{conv} conversions, ROAS {roas}x."
        ),
        metrics_snapshot=snapshot,
        recommendations=recs,
        is_simulated=not has_live,
    )
    db.add(report)
    record_audit_log(
        db,
        organization_id=business.organization_id,
        business_id=business.id,
        actor_type="agent",
        actor_id="analytics",
        action="report.generated",
        resource_type="marketing_report",
        resource_id="pending",
        details={"user_id": user_id, "report_type": report_type},
    )
    db.commit()
    db.refresh(report)
    return report
