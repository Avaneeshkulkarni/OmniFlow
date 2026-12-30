import json
import re
from datetime import UTC, datetime

import httpx
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.business import BrandIdentityProfile, BudgetConstraint, BusinessProfile
from app.models.intelligence import (
    AudienceSegment,
    IntelligenceReport,
    MarketingReport,
    MarketingStrategy,
)
from app.models.marketing import MarketingMetric
from app.providers.llm import get_llm_provider
from app.services.governance import record_audit_log


def _clean_text(text: str) -> str:
    """Strip raw markdown asterisks, hashes, and backticks, and preserve clean line breaks."""
    cleaned = re.sub(r"(?m)^\s{0,3}#{1,6}\s*", "", text)
    cleaned = re.sub(r"\*{1,3}([^*]+)\*{1,3}", r"\1", cleaned)
    cleaned = cleaned.replace("*", "").replace("#", "").replace("`", "")
    cleaned = re.sub(r"\s+([•\-]\s+)", r"\n\1", cleaned)
    return cleaned.strip()


def _parse_json_block(raw: str) -> dict:
    text = raw.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    return json.loads(text)


async def generate_intelligence_report(
    db: Session,
    *,
    business: BusinessProfile,
    user_id: str,
    focus_area: str,
) -> IntelligenceReport:
    """Generate a personalized, clean (no raw markdown) business intelligence & SWOT report."""
    brand = (
        db.query(BrandIdentityProfile)
        .filter(BrandIdentityProfile.business_id == business.id)
        .first()
    )
    products = ", ".join(brand.products) if brand and brand.products else "General offerings"
    services = ", ".join(brand.services) if brand and brand.services else "Standard services"
    target = (brand.target_customers if brand and brand.target_customers else None) or "Digital buyers"
    website = (brand.website if brand and brand.website else business.website_url) or "Not provided"

    llm = get_llm_provider()
    prompt = (
        f"Return ONLY valid JSON (no markdown, no asterisks) with keys: "
        f"market_summary (string, 2-3 crisp sentences), "
        f"opportunity_score (number 0-100), "
        f"swot_analysis (object with keys strengths, weaknesses, opportunities, threats — each a list of 3 short strings), "
        f"trends (list of 3 short strings). "
        f"Personalize specifically for Business: {business.name}, Industry: {business.industry}, "
        f"Type: {business.business_type}, Website: {website}, Products: {products}, "
        f"Services: {services}, Target Customers: {target}, Focus Area: {focus_area}."
    )

    market_summary = ""
    opportunity_score = 74.0
    swot = {
        "strengths": [f"Focused positioning for {business.name} in {business.industry}"],
        "weaknesses": ["Limited historical cross-channel attribution data"],
        "opportunities": [f"Targeted campaigns for {target}", "Creative A/B testing"],
        "threats": ["Rising CPMs in peak seasonal periods"],
    }
    trends = [
        f"Short-form video creative dominance in {business.industry}",
        "First-party audience retargeting efficiency",
    ]
    is_simulated = True

    try:
        llm_res = await llm.generate(prompt)
        is_simulated = llm_res.is_simulated
        if not is_simulated:
            parsed = _parse_json_block(llm_res.content)
            market_summary = _clean_text(str(parsed.get("market_summary", "")))
            if "opportunity_score" in parsed:
                opportunity_score = float(parsed["opportunity_score"])
            if isinstance(parsed.get("swot_analysis"), dict):
                swot = {
                    k: [_clean_text(str(item)) for item in v]
                    for k, v in parsed["swot_analysis"].items()
                    if isinstance(v, list)
                }
            if isinstance(parsed.get("trends"), list):
                trends = [_clean_text(str(t)) for t in parsed["trends"]]
        else:
            market_summary = _clean_text(llm_res.content)
    except (httpx.HTTPError, json.JSONDecodeError, ValueError, TypeError):
        market_summary = (
            f"{business.name} ({business.industry}) can capture growth by focusing on "
            f"{focus_area} for {target}."
        )

    now_iso = datetime.now(UTC).isoformat()
    report = IntelligenceReport(
        organization_id=business.organization_id,
        business_id=business.id,
        title=f"{business.name} — Market Intelligence ({focus_area[:60]})",
        market_summary=market_summary,
        opportunity_score=opportunity_score,
        swot_analysis=swot,
        trends=trends,
        sources=[
            {
                "label": f"{business.name} Brand & Business Profile",
                "url": website if website != "Not provided" else "internal://business-profile",
                "retrieved_at": now_iso,
                "is_simulated": is_simulated,
            }
        ],
        is_simulated=is_simulated,
    )
    db.add(report)

    existing_persona = (
        db.query(AudienceSegment).filter(AudienceSegment.business_id == business.id).first()
    )
    if not existing_persona:
        db.add(
            AudienceSegment(
                organization_id=business.organization_id,
                business_id=business.id,
                name=f"Core {business.industry} Buyers",
                demographics=target,
                pain_points=["Price-to-quality uncertainty", "Discovery & trust"],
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
        details={"user_id": user_id, "is_simulated": is_simulated},
    )
    db.commit()
    db.refresh(report)
    return report


async def generate_marketing_strategy(
    db: Session,
    *,
    business: BusinessProfile,
    user_id: str,
    objective: str,
    monthly_budget: float,
    target_audience_summary: str,
) -> MarketingStrategy:
    """Generate a personalized, budget-bounded marketing strategy via LLM with deterministic cap."""
    constraints = (
        db.query(BudgetConstraint)
        .filter(BudgetConstraint.business_id == business.id)
        .first()
    )
    effective_budget = monthly_budget
    assumptions = [
        f"Target audience: {target_audience_summary}",
        f"Objective: {objective} for {business.name} ({business.industry}).",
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
        "tofu": f"Awareness hooks tailored to {target_audience_summary}",
        "mofu": f"Product proof & value comparison for {business.name}",
        "bofu": f"Conversion offer optimized for {objective}",
    }
    campaign_calendar = [
        {"week": 1, "focus": f"Launch {objective} prospecting for {target_audience_summary}"},
        {"week": 2, "focus": "Evaluate CTR/CPC & launch retargeting ad set"},
        {"week": 3, "focus": "Run controlled headline/audience A/B test"},
        {"week": 4, "focus": "Scale winning ad set within safety caps & refresh fatigued creatives"},
    ]

    llm = get_llm_provider()
    strat_prompt = (
        f"Return ONLY valid JSON (no markdown, no asterisks) with keys: "
        f"channel_allocation (list of 3 objects with channel, share_pct summing to 100), "
        f"funnel_design (object with tofu, mofu, bofu strings), "
        f"campaign_calendar (list of 4 objects with week 1-4 and focus string). "
        f"Tailor specifically for Business: {business.name} ({business.industry}, {business.business_type}), "
        f"Objective: {objective}, Monthly Budget: {effective_budget} {business.currency}, "
        f"Audience: {target_audience_summary}."
    )
    try:
        llm_res = await llm.generate(strat_prompt)
        if not llm_res.is_simulated:
            parsed = _parse_json_block(llm_res.content)
            if isinstance(parsed.get("channel_allocation"), list) and len(parsed["channel_allocation"]) >= 2:
                allocs = []
                for item in parsed["channel_allocation"][:4]:
                    pct = float(item.get("share_pct", 33))
                    allocs.append({
                        "channel": _clean_text(str(item.get("channel", "Channel"))),
                        "share_pct": pct,
                        "budget": round(effective_budget * (pct / 100.0), 2),
                    })
                channel_allocation = allocs
            if isinstance(parsed.get("funnel_design"), dict):
                funnel_design = {
                    k: _clean_text(str(v)) for k, v in parsed["funnel_design"].items()
                }
            if isinstance(parsed.get("campaign_calendar"), list) and len(parsed["campaign_calendar"]) >= 2:
                campaign_calendar = [
                    {
                        "week": int(item.get("week", idx + 1)),
                        "focus": _clean_text(str(item.get("focus", ""))),
                    }
                    for idx, item in enumerate(parsed["campaign_calendar"][:4])
                ]
    except (httpx.HTTPError, json.JSONDecodeError, ValueError, TypeError):
        pass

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


async def compare_competitors(
    db: Session,
    *,
    business: BusinessProfile,
    competitor_names: list[str],
) -> dict[str, object]:
    """Generate a structured, readable competitor comparison matrix for the business."""
    brand = (
        db.query(BrandIdentityProfile)
        .filter(BrandIdentityProfile.business_id == business.id)
        .first()
    )
    products = ", ".join(brand.products) if brand and brand.products else business.industry
    names = [n.strip() for n in competitor_names if n.strip()] or ["Leading Industry Competitor"]

    comparisons = [
        {
            "competitor": name,
            "positioning_gap": f"{business.name} can differentiate from {name} with faster value delivery and localized messaging.",
            "their_strength": "Established market awareness",
            "their_weakness": "Generic messaging lacking hyper-targeted offers",
            "winning_angle": f"Highlight {business.name}'s {products} with clear proof & offer.",
        }
        for name in names
    ]
    summary = f"Comparison of {business.name} ({business.industry}) against {', '.join(names)}."
    is_simulated = True

    llm = get_llm_provider()
    prompt = (
        f"Return ONLY valid JSON (no markdown, no asterisks, no hashes) with keys: "
        f"summary (2 crisp sentences), comparisons (list of objects for each competitor with keys: "
        f"competitor, positioning_gap, their_strength, their_weakness, winning_angle). "
        f"Business: {business.name} ({business.industry}, offerings: {products}). "
        f"Competitors: {', '.join(names)}."
    )
    try:
        res = await llm.generate(prompt)
        is_simulated = res.is_simulated
        if not is_simulated:
            parsed = _parse_json_block(res.content)
            if parsed.get("summary"):
                summary = _clean_text(str(parsed["summary"]))
            if isinstance(parsed.get("comparisons"), list) and parsed["comparisons"]:
                comparisons = [
                    {
                        "competitor": _clean_text(str(c.get("competitor", "Competitor"))),
                        "positioning_gap": _clean_text(str(c.get("positioning_gap", ""))),
                        "their_strength": _clean_text(str(c.get("their_strength", ""))),
                        "their_weakness": _clean_text(str(c.get("their_weakness", ""))),
                        "winning_angle": _clean_text(str(c.get("winning_angle", ""))),
                    }
                    for c in parsed["comparisons"]
                ]
    except (httpx.HTTPError, json.JSONDecodeError, ValueError, TypeError):
        pass

    return {
        "business_name": business.name,
        "summary": summary,
        "comparisons": comparisons,
        "is_simulated": is_simulated,
    }
