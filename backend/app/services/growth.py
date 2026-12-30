import math
from datetime import date
from typing import Any

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.business import BusinessProfile
from app.models.growth import Experiment, OptimizationRecommendation
from app.models.marketing import MarketingMetric
from app.services.governance import record_audit_log


def compute_analytics_breakdown(
    db: Session,
    business: BusinessProfile,
    *,
    start_date: date | None = None,
    end_date: date | None = None,
) -> dict[str, Any]:
    """Return channel-level KPIs with optional date-range filtering and anomaly flags."""
    query = db.query(
        MarketingMetric.channel,
        func.coalesce(func.sum(MarketingMetric.spend), 0.0),
        func.coalesce(func.sum(MarketingMetric.impressions), 0),
        func.coalesce(func.sum(MarketingMetric.clicks), 0),
        func.coalesce(func.sum(MarketingMetric.conversions), 0),
        func.coalesce(func.sum(MarketingMetric.platform_reported_revenue), 0.0),
        func.coalesce(func.sum(MarketingMetric.verified_business_revenue), 0.0),
    ).filter(MarketingMetric.business_id == business.id)

    if start_date:
        query = query.filter(MarketingMetric.metric_date >= start_date)
    if end_date:
        query = query.filter(MarketingMetric.metric_date <= end_date)

    rows = query.group_by(MarketingMetric.channel).all()
    channels = []
    anomalies = []
    for ch, spend, impr, clicks, conv, plat_rev, ver_rev in rows:
        spend_f = float(spend)
        impr_i = int(impr)
        clicks_i = int(clicks)
        conv_i = int(conv)
        ctr = round((clicks_i / impr_i) * 100, 2) if impr_i > 0 else 0.0
        cpm = round((spend_f / impr_i) * 1000, 2) if impr_i > 0 else 0.0
        conv_rate = round((conv_i / clicks_i) * 100, 2) if clicks_i > 0 else 0.0

        if impr_i >= 500 and ctr < 0.5:
            anomalies.append(f"Low CTR anomaly on {ch}: {ctr}% across {impr_i} impressions.")

        channels.append(
            {
                "channel": ch,
                "spend": spend_f,
                "impressions": impr_i,
                "clicks": clicks_i,
                "conversions": conv_i,
                "platform_reported_revenue": float(plat_rev),
                "verified_business_revenue": float(ver_rev),
                "roas_platform": round(float(plat_rev) / spend_f, 2) if spend_f > 0 else 0.0,
                "roas_verified": round(float(ver_rev) / spend_f, 2) if spend_f > 0 else 0.0,
                "ctr": ctr,
                "cpm": cpm,
                "conversion_rate": conv_rate,
                "cpc": round(spend_f / clicks_i, 2) if clicks_i > 0 else 0.0,
                "cpa": round(spend_f / conv_i, 2) if conv_i > 0 else 0.0,
            }
        )
    return {
        "business_id": business.id,
        "attribution_note": "Platform-reported revenue and verified business revenue are tracked separately to prevent double-counting.",
        "anomalies": anomalies,
        "channels": channels,
    }


def evaluate_experiment_significance(exp: Experiment) -> Experiment:
    """Two-proportion z-test on clicks -> conversions. Never declares a winner on insufficient sample."""
    if len(exp.variants) < 2:
        exp.status = "inconclusive"
        exp.conclusion_note = "At least two variants are required."
        return exp

    v1, v2 = exp.variants[0], exp.variants[1]
    n1, x1 = v1.clicks, v1.conversions
    n2, x2 = v2.clicks, v2.conversions

    if n1 < exp.min_sample_size or n2 < exp.min_sample_size:
        exp.status = "inconclusive"
        exp.p_value = None
        exp.winner_variant_id = None
        exp.conclusion_note = (
            f"Insufficient sample size: need >= {exp.min_sample_size} clicks per variant "
            f"(observed {n1} and {n2})."
        )
        return exp

    p1 = x1 / n1
    p2 = x2 / n2
    pooled = (x1 + x2) / (n1 + n2)
    se = math.sqrt(pooled * (1.0 - pooled) * (1.0 / n1 + 1.0 / n2))
    if se == 0:
        exp.status = "inconclusive"
        exp.p_value = 1.0
        exp.winner_variant_id = None
        exp.conclusion_note = "Zero variance across variants; result is inconclusive."
        return exp

    z = abs(p1 - p2) / se
    p_value = 2.0 * (1.0 - 0.5 * (1.0 + math.erf(z / math.sqrt(2.0))))
    exp.p_value = round(p_value, 4)

    if p_value < 0.05:
        winner = v1 if p1 > p2 else v2
        exp.status = "concluded"
        exp.winner_variant_id = winner.id
        exp.conclusion_note = (
            f"Statistically significant winner: '{winner.name}' "
            f"(p={exp.p_value}, conversion rate {max(p1, p2):.2%} vs {min(p1, p2):.2%})."
        )
    else:
        exp.status = "inconclusive"
        exp.winner_variant_id = None
        exp.conclusion_note = (
            f"Difference is not statistically significant (p={exp.p_value} >= 0.05). Continue testing."
        )
    return exp


def analyze_and_propose_optimizations(
    db: Session,
    *,
    business: BusinessProfile,
    user_id: str,
) -> list[OptimizationRecommendation]:
    """Generate evidence-based optimization proposals using minimum-data thresholds."""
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

    if impr < 500 or clicks < 20:
        rec = OptimizationRecommendation(
            organization_id=business.organization_id,
            business_id=business.id,
            title="Insufficient Data for Automated Budget Scaling",
            what_happened=f"Observed {impr} impressions and {clicks} clicks across campaigns.",
            why_it_happened="Sample size is below the minimum threshold (500 impressions & 20 clicks) required for reliable optimization.",
            evidence={"impressions": impr, "clicks": clicks, "spend": spend},
            proposed_action="Maintain current pacing and run a controlled creative A/B test until sufficient data accrues.",
            expected_outcome="Avoid premature budget shifts caused by random early variance.",
            risks="Delayed scaling by 2-3 days while statistical confidence builds.",
            confidence_score=0.9,
            status="pending",
        )
    else:
        roas = round(rev / spend, 2) if spend > 0 else 0.0
        ctr = round((clicks / impr) * 100, 2) if impr > 0 else 0.0
        if ctr < 1.0:
            rec = OptimizationRecommendation(
                organization_id=business.organization_id,
                business_id=business.id,
                title="Creative Fatigue / Low CTR Refresh Recommended",
                what_happened=f"CTR dropped to {ctr}% across {impr} impressions.",
                why_it_happened="Audience engagement with current creative hooks is below the 1.0% benchmark.",
                evidence={"ctr": ctr, "impressions": impr, "clicks": clicks, "roas": roas},
                proposed_action="Generate 3 fresh creative variations in Creative Studio and pause lowest-CTR ad.",
                expected_outcome="Recover CTR above 1.5% and lower effective CPC.",
                risks="New creatives re-enter learning phase temporarily.",
                confidence_score=0.78,
                status="pending",
            )
        else:
            rec = OptimizationRecommendation(
                organization_id=business.organization_id,
                business_id=business.id,
                title="Scale Winning Campaign Within Safety Caps",
                what_happened=f"Campaigns achieved {roas}x ROAS with {ctr}% CTR ({conv} conversions).",
                why_it_happened="Strong click-to-conversion efficiency above minimum sample thresholds.",
                evidence={"roas": roas, "ctr": ctr, "conversions": conv, "spend": spend},
                proposed_action="Increase daily budget by up to 20% subject to BudgetConstraint limits.",
                expected_outcome="Incremental conversion volume while preserving target CPA.",
                risks="Marginal CPA may rise slightly as reach expands.",
                confidence_score=0.82,
                status="pending",
            )

    db.add(rec)
    record_audit_log(
        db,
        organization_id=business.organization_id,
        business_id=business.id,
        actor_type="agent",
        actor_id="optimization",
        action="optimization.analyzed",
        resource_type="optimization_recommendation",
        resource_id="pending",
        details={"user_id": user_id, "title": rec.title},
    )
    db.commit()
    db.refresh(rec)
    return [rec]


def simulate_sandbox_scenarios(
    db: Session, business: BusinessProfile, scenarios: list[dict[str, Any]]
) -> dict[str, Any]:
    """Compare budget/structure scenarios; explicitly label assumption-based estimates."""
    agg = (
        db.query(
            func.coalesce(func.sum(MarketingMetric.spend), 0.0),
            func.coalesce(func.sum(MarketingMetric.conversions), 0),
            func.coalesce(func.sum(MarketingMetric.platform_reported_revenue), 0.0),
        )
        .filter(MarketingMetric.business_id == business.id)
        .one()
    )
    hist_spend, hist_conv, hist_rev = float(agg[0]), int(agg[1]), float(agg[2])
    has_history = hist_spend >= 500.0 and hist_conv >= 5

    # Either use historical baseline or explicit industry assumption
    base_cpa = (hist_spend / hist_conv) if has_history else 180.0
    base_roas = (hist_rev / hist_spend) if has_history else 2.5

    results = []
    for sc in scenarios:
        total_budget = sc["daily_budget"] * sc["days"]
        # Slight diversification penalty/bonus for multi-campaign split
        efficiency = 1.0 if sc["campaigns_count"] == 1 else 0.95
        proj_conv = round((total_budget / base_cpa) * efficiency, 1)
        proj_rev = round(total_budget * base_roas * efficiency, 2)
        results.append(
            {
                "name": sc["name"],
                "total_budget": total_budget,
                "projected_conversions_low": round(proj_conv * 0.75, 1),
                "projected_conversions_mid": proj_conv,
                "projected_conversions_high": round(proj_conv * 1.25, 1),
                "projected_roas_mid": round(proj_rev / total_budget, 2),
                "projected_cac_mid": round(total_budget / proj_conv, 2) if proj_conv > 0 else 0.0,
            }
        )

    return {
        "is_assumption_based": not has_history,
        "basis_note": (
            f"Based on historical workspace baseline (CPA={base_cpa:.2f}, ROAS={base_roas:.2f}x)."
            if has_history
            else f"ASSUMPTION-BASED ESTIMATE (no sufficient historical spend): using baseline CPA={base_cpa}, ROAS={base_roas}x with ±25% uncertainty interval."
        ),
        "scenarios": results,
    }
