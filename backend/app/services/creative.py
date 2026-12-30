from datetime import date

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.business import BrandIdentityProfile, BusinessProfile
from app.models.creative import (
    CreativeAsset,
    CreativeVariation,
    FestivalEvent,
    PublishingRecord,
    SocialPost,
)
from app.providers.creative import MockImageGenerationProvider, MockSocialPublishingProvider
from app.providers.llm import get_llm_provider
from app.services.governance import record_audit_log

PLATFORM_SPECS = [
    ("instagram", "1:1", "conversational, visual"),
    ("facebook", "4:5", "engaging, community"),
    ("linkedin", "1.91:1", "professional, value-driven"),
    ("x", "16:9", "concise, punchy"),
]

LANGUAGE_GREETINGS = {
    "en": "Celebrating with you",
    "hi": "आप सभी को हार्दिक शुभकामनाएँ",
    "mr": "आपणा सर्वांना मनःपूर्वक शुभेच्छा",
}


async def generate_creative_asset(
    db: Session,
    *,
    business: BusinessProfile,
    user_id: str,
    prompt: str,
    asset_type: str,
    event_name: str | None,
    language: str,
    template: str = "festive_celebration",
    include_company_info: bool = True,
) -> CreativeAsset:
    """Generate a brand-consistent creative asset + platform-specific variations."""
    brand = (
        db.query(BrandIdentityProfile)
        .filter(BrandIdentityProfile.business_id == business.id)
        .first()
    )
    company_name = brand.company_name if brand else business.name
    colors = brand.brand_colors if brand and brand.brand_colors else ["#312E81", "#6366F1"]
    primary_color = colors[0]
    accent_color = colors[1] if len(colors) > 1 else colors[0]
    tone = brand.brand_tone if brand else "modern, trustworthy"

    greeting = LANGUAGE_GREETINGS.get(language, LANGUAGE_GREETINGS["en"])
    headline = f"{company_name}: {event_name or prompt[:50]}"
    primary_text = f"{greeting}! {prompt} — brought to you by {company_name} ({tone})."
    cta = "Shop Now" if business.business_type == "ecommerce" else "Learn More"

    llm = get_llm_provider()
    llm_res = await llm.generate(
        f"Write a concise {language} marketing poster headline and 2-sentence caption for "
        f"{company_name} ({business.industry}, tone: {tone}). Request: {prompt}. Event: {event_name or 'None'}."
    )
    if not llm_res.is_simulated and llm_res.content.strip():
        primary_text = llm_res.content.strip()

    website = (brand.website if brand and brand.website else business.website_url) if include_company_info else None
    contact_line = None
    if include_company_info and brand and brand.contact_info:
        parts = [str(v) for v in brand.contact_info.values() if v]
        contact_line = " | ".join(parts) if parts else None

    img_provider = MockImageGenerationProvider()
    img_res = await img_provider.generate_image(
        prompt,
        company_name=company_name,
        primary_color=primary_color,
        accent_color=accent_color,
        template=template,
        headline=headline,
        cta=cta,
        website=website,
        contact_line=contact_line,
        logo_url=brand.logo_url if brand else None,
    )
    hashtags = [
        f"#{company_name.replace(' ', '')}",
        f"#{business.industry.replace(' ', '')}",
        "#OmniFlow",
    ]
    if event_name:
        hashtags.append(f"#{event_name.replace(' ', '')}")

    asset = CreativeAsset(
        organization_id=business.organization_id,
        business_id=business.id,
        title=prompt[:120],
        asset_type=asset_type,
        event_name=event_name,
        language=language,
        headline=headline,
        primary_text=primary_text,
        cta="Shop Now" if business.business_type == "ecommerce" else "Learn More",
        hashtags=hashtags,
        svg_preview=img_res["svg"],
        is_simulated=img_res["is_simulated"],
    )
    db.add(asset)
    db.flush()

    for platform, aspect_ratio, plat_tone in PLATFORM_SPECS:
        adapted = (
            f"[{platform.upper()}] {primary_text[:200]}"
            if platform == "x"
            else f"{primary_text}\n\n{headline}"
        )
        db.add(
            CreativeVariation(
                creative_asset_id=asset.id,
                platform=platform,
                aspect_ratio=aspect_ratio,
                adapted_caption=adapted,
                adapted_hashtags=hashtags[:2] if platform == "x" else hashtags,
                tone=plat_tone,
            )
        )

    record_audit_log(
        db,
        organization_id=business.organization_id,
        business_id=business.id,
        actor_type="agent",
        actor_id="creative_intelligence",
        action="creative_asset.generated",
        resource_type="creative_asset",
        resource_id=asset.id,
        details={"user_id": user_id, "language": language, "is_simulated": asset.is_simulated},
    )
    db.commit()
    db.refresh(asset)
    return asset


async def publish_social_post(
    db: Session,
    *,
    business: BusinessProfile,
    post: SocialPost,
    user_id: str,
) -> SocialPost:
    """Publish a social post through SocialPublishingProvider while respecting emergency_stop."""
    if business.emergency_stop:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Emergency stop is active; social publishing is blocked.",
        )

    provider = MockSocialPublishingProvider()
    res = await provider.publish_post(post.platform, post.caption)
    post.status = res["status"]
    post.external_post_id = res["external_post_id"]
    post.is_simulated = res["is_simulated"]

    db.add(
        PublishingRecord(
            social_post_id=post.id,
            provider=post.platform,
            status=res["status"],
            response_payload=res,
        )
    )
    record_audit_log(
        db,
        organization_id=business.organization_id,
        business_id=business.id,
        actor_type="user",
        actor_id=user_id,
        action="social_post.published",
        resource_type="social_post",
        resource_id=post.id,
        details={"platform": post.platform, "is_simulated": post.is_simulated},
    )
    db.commit()
    db.refresh(post)
    return post


def ensure_festival_calendar(db: Session, business: BusinessProfile) -> list[FestivalEvent]:
    """Return business-relevant festival & promotional events, seeding defaults if empty."""
    events = (
        db.query(FestivalEvent)
        .filter(FestivalEvent.business_id == business.id)
        .order_by(FestivalEvent.event_date.asc())
        .all()
    )
    if events:
        return events

    defaults = [
        ("New Year Kickoff", date(2027, 1, 1), "national_holiday", "Brand greetings & Q1 launch offer"),
        ("Makar Sankranti / Pongal", date(2027, 1, 14), "festival", "Regional festive campaign"),
        ("Republic Day", date(2027, 1, 26), "national_holiday", "Patriotic brand greeting & special"),
        ("Holi", date(2027, 3, 22), "festival", "Vibrant seasonal product showcase"),
        ("Diwali", date(2027, 10, 29), "festival", "Flagship festive greeting & sale"),
    ]
    for name, dt, cat, note in defaults:
        db.add(
            FestivalEvent(
                business_id=business.id,
                name=name,
                event_date=dt,
                category=cat,
                region="IN",
                relevance_note=f"{note} ({business.industry})",
            )
        )
    db.commit()
    return (
        db.query(FestivalEvent)
        .filter(FestivalEvent.business_id == business.id)
        .order_by(FestivalEvent.event_date.asc())
        .all()
    )
