from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_scoped_business, require_roles
from app.db.session import get_db
from app.models.business import BusinessProfile
from app.models.creative import CreativeAsset, FestivalEvent, SocialPost
from app.models.user import OrganizationMember, OrganizationRole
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
