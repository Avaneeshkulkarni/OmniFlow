import json
import re

import httpx
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_scoped_business, require_roles
from app.db.session import get_db
from app.models.business import BrandIdentityProfile, BusinessProfile
from app.models.creative import CreativeAsset, FestivalEvent, SocialPost
from app.models.user import OrganizationMember, OrganizationRole
from app.providers.llm import get_llm_provider
from app.schemas.creative import (
    CreativeAssetRead,
    CreativeGenerateRequest,
    FestivalEventRead,
    SocialPostCreate,
    SocialPostRead,
)
from app.services.creative import (
    ensure_festival_calendar,
    generate_creative_asset,
    publish_social_post,
)

router = APIRouter(prefix="/businesses/{business_id}", tags=["creative"])


@router.get("/creatives", response_model=list[CreativeAssetRead])
def list_creatives(
    business: BusinessProfile = Depends(get_scoped_business),
    db: Session = Depends(get_db),
) -> list[CreativeAsset]:
    return (
        db.query(CreativeAsset)
        .filter(CreativeAsset.business_id == business.id)
        .order_by(CreativeAsset.created_at.desc())
        .all()
    )


@router.post("/creatives/generate", response_model=CreativeAssetRead, status_code=status.HTTP_201_CREATED)
async def create_creative(
    payload: CreativeGenerateRequest,
    business: BusinessProfile = Depends(get_scoped_business),
    membership: OrganizationMember = Depends(
        require_roles([OrganizationRole.OWNER.value, OrganizationRole.MARKETING_MANAGER.value])
    ),
    db: Session = Depends(get_db),
) -> CreativeAsset:
    return await generate_creative_asset(
        db,
        business=business,
        user_id=membership.user_id,
        prompt=payload.prompt,
        asset_type=payload.asset_type,
        event_name=payload.event_name,
        language=payload.language,
        template=payload.template,
        include_company_info=payload.include_company_info,
    )


@router.get("/social-posts", response_model=list[SocialPostRead])
def list_social_posts(
    business: BusinessProfile = Depends(get_scoped_business),
    db: Session = Depends(get_db),
) -> list[SocialPost]:
    return (
        db.query(SocialPost)
        .filter(SocialPost.business_id == business.id)
        .order_by(SocialPost.created_at.desc())
        .all()
    )


@router.post("/social-posts", response_model=SocialPostRead, status_code=status.HTTP_201_CREATED)
def create_social_post(
    payload: SocialPostCreate,
    business: BusinessProfile = Depends(get_scoped_business),
    _: OrganizationMember = Depends(
        require_roles([OrganizationRole.OWNER.value, OrganizationRole.MARKETING_MANAGER.value])
    ),
    db: Session = Depends(get_db),
) -> SocialPost:
    post = SocialPost(
        organization_id=business.organization_id,
        business_id=business.id,
        status="scheduled" if payload.scheduled_for else "draft",
        **payload.model_dump(),
    )
    db.add(post)
    db.commit()
    db.refresh(post)
    return post


@router.post("/social-posts/{post_id}/publish", response_model=SocialPostRead)
async def publish_post_endpoint(
    post_id: str,
    business: BusinessProfile = Depends(get_scoped_business),
    membership: OrganizationMember = Depends(
        require_roles([OrganizationRole.OWNER.value, OrganizationRole.MARKETING_MANAGER.value])
    ),
    db: Session = Depends(get_db),
) -> SocialPost:
    post = (
        db.query(SocialPost)
        .filter(SocialPost.id == post_id, SocialPost.business_id == business.id)
        .first()
    )
    if not post:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Social post not found")
    return await publish_social_post(db, business=business, post=post, user_id=membership.user_id)


@router.get("/calendar", response_model=list[FestivalEventRead])
def get_calendar(
    business: BusinessProfile = Depends(get_scoped_business),
    db: Session = Depends(get_db),
) -> list[FestivalEvent]:
    return ensure_festival_calendar(db, business)


class CaptionGenerateRequest(BaseModel):
    platform: str = "instagram"
    topic: str = Field(min_length=2, max_length=500)
    tone: str = "engaging"


class SocialPostUpdate(BaseModel):
    caption: str = Field(min_length=1, max_length=3000)
    hashtags: list[str] | None = None


@router.post("/social-posts/generate-caption")
async def generate_social_caption(
    payload: CaptionGenerateRequest,
    business: BusinessProfile = Depends(get_scoped_business),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    brand = (
        db.query(BrandIdentityProfile)
        .filter(BrandIdentityProfile.business_id == business.id)
        .first()
    )
    company = brand.company_name if brand else business.name
    tone = brand.brand_tone if brand else payload.tone
    products = ", ".join(brand.products) if brand and brand.products else business.industry
    website = (brand.website if brand and brand.website else business.website_url) or ""
    target = (brand.target_customers if brand and brand.target_customers else None) or "customers"

    def _strip_md(s: str) -> str:
        s = re.sub(r"(?m)^\s{0,3}#{1,6}\s*", "", s)
        return s.replace("*", "").replace("#", "").replace("`", "").strip()

    hook = f"Upgrade your experience with {company}!"
    body = f"Discover {payload.topic} — tailored for {target} with {products}."
    cta = f"Explore more{f' at {website}' if website else ' today'}."
    hashtags = [
        f"#{company.replace(' ', '')}",
        f"#{business.industry.replace(' ', '')}",
        f"#{payload.platform.title()}",
    ]

    llm = get_llm_provider()
    prompt = (
        f"Return ONLY valid JSON (no markdown, no asterisks, no hashes) with keys: "
        f"hook (1 punchy opening sentence), body (2 specific value-driven sentences), "
        f"cta (1 clear call-to-action sentence), hashtags (list of 5 short tags without #). "
        f"Platform: {payload.platform}. Company: {company} ({business.industry}, tone: {tone}). "
        f"Offerings: {products}. Audience: {target}. Website: {website or 'N/A'}. Topic: {payload.topic}."
    )
    try:
        res = await llm.generate(prompt)
        if not res.is_simulated and res.content.strip():
            raw = res.content.strip()
            if raw.startswith("```"):
                raw = re.sub(r"^```(?:json)?\s*", "", raw)
                raw = re.sub(r"\s*```$", "", raw)
            parsed = json.loads(raw)
            hook = _strip_md(str(parsed.get("hook", hook)))
            body = _strip_md(str(parsed.get("body", body)))
            cta = _strip_md(str(parsed.get("cta", cta)))
            if isinstance(parsed.get("hashtags"), list) and parsed["hashtags"]:
                hashtags = [f"#{_strip_md(str(h)).lstrip('#').replace(' ', '')}" for h in parsed["hashtags"][:6]]
    except (httpx.HTTPError, json.JSONDecodeError, ValueError, TypeError):
        pass

    caption = f"{hook}\n\n{body}\n\n{cta}"
    return {"platform": payload.platform, "caption": caption, "hashtags": hashtags}


@router.patch("/social-posts/{post_id}", response_model=SocialPostRead)
def update_social_post(
    post_id: str,
    payload: SocialPostUpdate,
    business: BusinessProfile = Depends(get_scoped_business),
    _: OrganizationMember = Depends(
        require_roles([OrganizationRole.OWNER.value, OrganizationRole.MARKETING_MANAGER.value])
    ),
    db: Session = Depends(get_db),
) -> SocialPost:
    post = (
        db.query(SocialPost)
        .filter(SocialPost.id == post_id, SocialPost.business_id == business.id)
        .first()
    )
    if not post:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Social post not found")
    post.caption = payload.caption
    if payload.hashtags is not None:
        post.hashtags = payload.hashtags
    db.commit()
    db.refresh(post)
    return post
