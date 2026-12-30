import copy
import json
from typing import Any

import httpx
from sqlalchemy.orm import Session

from app.models.business import BrandIdentityProfile, BusinessProfile
from app.models.creative_studio import (
    CreativeDesign,
    CreativeGenerationJob,
    SocialCreativeVariant,
)
from app.providers.llm import get_llm_provider
from app.services.template_catalog import build_fabric_document

PLATFORM_DIMENSIONS = {
    "instagram_post": (1080, 1080),
    "instagram_story": (1080, 1920),
    "linkedin_post": (1200, 627),
    "x_post": (1600, 900),
    "youtube_thumbnail": (1280, 720),
}


async def generate_ai_poster_concepts(
    db: Session,
    *,
    business: BusinessProfile,
    prompt: str,
    occasion: str | None,
    offer: str | None,
    language: str,
    design_style: str,
    width: int,
    height: int,
) -> CreativeGenerationJob:
    """Generate 3 genuinely distinct editable Fabric.js poster concepts using Brand Kit + LLM."""
    brand = (
        db.query(BrandIdentityProfile)
        .filter(BrandIdentityProfile.business_id == business.id)
        .first()
    )
    company_name = brand.company_name if brand else business.name
    colors = brand.brand_colors if brand and brand.brand_colors else ["#0B132B", "#F59E0B"]
    bg_color = colors[0]
    accent_color = colors[1] if len(colors) > 1 else "#F59E0B"
    website = (brand.website if brand and brand.website else business.website_url) or "www.yourbrand.com"
    contact = (
        " | ".join(str(v) for v in brand.contact_info.values() if v)
        if brand and brand.contact_info
        else "Contact Us"
    )

    headline = offer or occasion or prompt[:42]
    subtext = prompt[:95]
    badge = occasion or business.industry
    cta = "Shop Now" if business.business_type == "ecommerce" else "Learn More"

    llm = get_llm_provider()
    llm_prompt = (
        f"Return ONLY valid JSON with keys: badge, headline, subtext, cta. "
        f"Language: {language}. Company: {company_name} ({business.industry}). "
        f"Brief: {prompt}. Occasion: {occasion or 'None'}. Offer: {offer or 'None'}. Style: {design_style}."
    )
    provider_used = "template_fallback"
    try:
        llm_res = await llm.generate(llm_prompt)
        provider_used = llm_res.provider
        if not llm_res.is_simulated:
            raw = llm_res.content.strip().strip("`")
            if raw.startswith("json"):
                raw = raw[4:].strip()
            parsed = json.loads(raw)
            badge = str(parsed.get("badge", badge))[:32]
            headline = str(parsed.get("headline", headline))[:60]
            subtext = str(parsed.get("subtext", subtext))[:105]
            cta = str(parsed.get("cta", cta))[:24]
    except (httpx.HTTPError, json.JSONDecodeError, ValueError, TypeError):
        provider_used = "template_fallback"

    specs = [
        ("Luxury Centered Frame", "centered_luxury", "Balanced editorial hierarchy with framed borders and centered CTA."),
        ("Modern Split Hero", "hero_split", "Asymmetric two-column composition ideal for bold headlines and product focus."),
        ("High-Impact Promo Grid", "bold_promo_grid", "Dynamic card-framed offer layout optimized for social feed conversion."),
    ]
    concepts: list[dict[str, Any]] = []
    for concept_name, layout_type, rationale in specs:
        doc = build_fabric_document(
            width=width,
            height=height,
            bg_color=bg_color,
            accent_color=accent_color,
            layout_type=layout_type,
            badge=badge,
            headline=headline,
            subtext=subtext,
            cta=cta,
            company_name=company_name,
            website=website,
            contact=contact,
        )
        concepts.append(
            {
                "concept_name": concept_name,
                "layout_type": layout_type,
                "rationale": rationale,
                "document_json": doc,
            }
        )

    job = CreativeGenerationJob(
        organization_id=business.organization_id,
        business_id=business.id,
        prompt=prompt,
        provider=provider_used,
        status="completed",
        concepts_json=concepts,
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return job


def adapt_design_for_platforms(
    db: Session,
    *,
    design: CreativeDesign,
    platforms: list[str],
) -> list[SocialCreativeVariant]:
    """Intelligently reflow a design's primary page into target platform aspect ratios."""
    if not design.pages:
        return []
    base_page = design.pages[0]
    src_w = max(base_page.width, 1)
    src_h = max(base_page.height, 1)

    variants: list[SocialCreativeVariant] = []
    for plat in platforms:
        tgt_w, tgt_h = PLATFORM_DIMENSIONS.get(plat, (1080, 1080))
        scale_x = tgt_w / src_w
        scale_y = tgt_h / src_h
        text_scale = min(scale_x, scale_y)

        doc = copy.deepcopy(base_page.document_json or {"version": "6.0.0", "objects": []})
        overflow = False
        safe_margin = 36

        for obj in doc.get("objects", []):
            obj["left"] = round(float(obj.get("left", 0)) * scale_x, 1)
            obj["top"] = round(float(obj.get("top", 0)) * scale_y, 1)
            if "width" in obj:
                obj["width"] = round(float(obj["width"]) * scale_x, 1)
            if "height" in obj:
                obj["height"] = round(float(obj["height"]) * scale_y, 1)
            if "fontSize" in obj:
                obj["fontSize"] = max(12, round(float(obj["fontSize"]) * text_scale))
            if "radius" in obj:
                obj["radius"] = round(float(obj["radius"]) * text_scale, 1)

            # Safe-margin & overflow check for textboxes
            if obj.get("type") == "Textbox":
                right_edge = obj["left"] + float(obj.get("width", 0))
                if right_edge > tgt_w - safe_margin or obj["top"] > tgt_h - safe_margin:
                    overflow = True
                    obj["left"] = max(safe_margin, min(obj["left"], tgt_w - safe_margin - 100))

        variant = SocialCreativeVariant(
            design_id=design.id,
            platform=plat,
            width=tgt_w,
            height=tgt_h,
            has_overflow_warning=overflow,
            document_json=doc,
            caption=f"{design.title} — adapted for {plat.replace('_', ' ').title()}",
            hashtags=["#OmniFlow", f"#{plat.split('_')[0]}"],
            cta="Learn More",
        )
        db.add(variant)
        variants.append(variant)

    db.commit()
    for v in variants:
        db.refresh(v)
    return variants
