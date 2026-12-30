from fastapi import APIRouter, Depends, Header, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_org_membership, require_roles
from app.db.session import get_db
from app.models.business import BrandIdentityProfile, BusinessProfile
from app.models.creative_studio import (
    BrandAsset,
    CreativeDesign,
    CreativeVersion,
    DesignPage,
    DesignTemplate,
    FavouriteTemplate,
    SocialCreativeVariant,
)
from app.models.user import OrganizationMember, OrganizationRole
from app.schemas.common import BrandIdentityRead, BrandIdentityUpsert
from app.schemas.creative_studio import (
    AIConceptOption,
    AIPosterGenerateRequest,
    AIPosterGenerateResponse,
    BrandAssetCreate,
    BrandAssetRead,
    CreativeDesignCreate,
    CreativeDesignRead,
    CreativeDesignUpdate,
    CreativeVersionRead,
    DesignTemplateCreate,
    DesignTemplateRead,
    SocialAdaptRequest,
    SocialVariantRead,
)
from app.services.creative_studio import adapt_design_for_platforms, generate_ai_poster_concepts
from app.services.template_catalog import ensure_starter_templates

router = APIRouter(prefix="/creative", tags=["creative-studio"])


def _resolve_business(
    business_id: str | None = Query(default=None),
    x_business_id: str | None = Header(default=None, alias="X-Business-Id"),
    membership: OrganizationMember = Depends(get_org_membership),
    db: Session = Depends(get_db),
) -> BusinessProfile:
    target_id = business_id or x_business_id
    query = db.query(BusinessProfile).filter(
        BusinessProfile.organization_id == membership.organization_id,
        BusinessProfile.deleted_at.is_(None),
    )
    if target_id:
        query = query.filter(BusinessProfile.id == target_id)
    biz = query.order_by(BusinessProfile.created_at.asc()).first()
    if not biz:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Business workspace not found")
    return biz


# ---------------- Brand Kit ----------------
@router.get("/brand", response_model=BrandIdentityRead)
def get_brand_kit(
    business: BusinessProfile = Depends(_resolve_business),
    db: Session = Depends(get_db),
) -> BrandIdentityProfile:
    brand = db.query(BrandIdentityProfile).filter(BrandIdentityProfile.business_id == business.id).first()
    if not brand:
        brand = BrandIdentityProfile(
            organization_id=business.organization_id,
            business_id=business.id,
            company_name=business.name,
            brand_colors=["#0F172A", "#6366F1", "#F59E0B"],
            fonts=["Inter"],
            website=business.website_url,
        )
        db.add(brand)
        db.commit()
        db.refresh(brand)
    return brand


@router.post("/brand", response_model=BrandIdentityRead)
@router.put("/brand", response_model=BrandIdentityRead)
def upsert_brand_kit(
    payload: BrandIdentityUpsert,
    business: BusinessProfile = Depends(_resolve_business),
    _: OrganizationMember = Depends(
        require_roles([OrganizationRole.OWNER.value, OrganizationRole.MARKETING_MANAGER.value])
    ),
    db: Session = Depends(get_db),
) -> BrandIdentityProfile:
    brand = db.query(BrandIdentityProfile).filter(BrandIdentityProfile.business_id == business.id).first()
    if brand:
        for k, v in payload.model_dump().items():
            setattr(brand, k, v)
    else:
        brand = BrandIdentityProfile(
            organization_id=business.organization_id,
            business_id=business.id,
            **payload.model_dump(),
        )
        db.add(brand)
    db.commit()
    db.refresh(brand)
    return brand


@router.get("/brand/assets", response_model=list[BrandAssetRead])
def list_brand_assets(
    business: BusinessProfile = Depends(_resolve_business),
    db: Session = Depends(get_db),
) -> list[BrandAsset]:
    return (
        db.query(BrandAsset)
        .filter(BrandAsset.business_id == business.id)
        .order_by(BrandAsset.created_at.desc())
        .all()
    )


@router.post("/brand/assets", response_model=BrandAssetRead, status_code=status.HTTP_201_CREATED)
def upload_brand_asset(
    payload: BrandAssetCreate,
    business: BusinessProfile = Depends(_resolve_business),
    _: OrganizationMember = Depends(
        require_roles([OrganizationRole.OWNER.value, OrganizationRole.MARKETING_MANAGER.value])
    ),
    db: Session = Depends(get_db),
) -> BrandAsset:
    asset = BrandAsset(
        organization_id=business.organization_id,
        business_id=business.id,
        **payload.model_dump(),
    )
    db.add(asset)
    db.commit()
    db.refresh(asset)
    return asset


# ---------------- Templates ----------------
@router.get("/templates", response_model=list[DesignTemplateRead])
def list_templates(
    category: str | None = Query(default=None),
    q: str | None = Query(default=None),
    membership: OrganizationMember = Depends(get_org_membership),
    db: Session = Depends(get_db),
) -> list[DesignTemplateRead]:
    ensure_starter_templates(db)
    query = db.query(DesignTemplate).filter(
        (DesignTemplate.is_system.is_(True))
        | (DesignTemplate.organization_id == membership.organization_id)
    )
    if category:
        query = query.filter(DesignTemplate.category == category)
    if q:
        like = f"%{q}%"
        query = query.filter((DesignTemplate.name.ilike(like)) | (DesignTemplate.subcategory.ilike(like)))
    templates = query.order_by(DesignTemplate.category, DesignTemplate.name).all()
    fav_ids = {
        f.template_id
        for f in db.query(FavouriteTemplate).filter(FavouriteTemplate.user_id == membership.user_id).all()
    }
    return [
        DesignTemplateRead(
            id=t.id,
            name=t.name,
            category=t.category,
            subcategory=t.subcategory,
            design_style=t.design_style,
            width=t.width,
            height=t.height,
            supported_platforms=t.supported_platforms,
            thumbnail_svg=t.thumbnail_svg,
            document_json=t.document_json,
            is_system=t.is_system,
            is_favorite=t.id in fav_ids,
        )
        for t in templates
    ]


@router.get("/templates/{template_id}", response_model=DesignTemplateRead)
def get_template(
    template_id: str,
    membership: OrganizationMember = Depends(get_org_membership),
    db: Session = Depends(get_db),
) -> DesignTemplate:
    tpl = (
        db.query(DesignTemplate)
        .filter(
            DesignTemplate.id == template_id,
            (DesignTemplate.is_system.is_(True))
            | (DesignTemplate.organization_id == membership.organization_id),
        )
        .first()
    )
    if not tpl:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Template not found")
    return tpl


@router.post("/templates", response_model=DesignTemplateRead, status_code=status.HTTP_201_CREATED)
def create_template(
    payload: DesignTemplateCreate,
    business: BusinessProfile = Depends(_resolve_business),
    db: Session = Depends(get_db),
) -> DesignTemplate:
    tpl = DesignTemplate(
        organization_id=business.organization_id,
        business_id=business.id,
        thumbnail_svg='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><rect width="100" height="100" fill="#312E81"/></svg>',
        is_system=False,
        **payload.model_dump(),
    )
    db.add(tpl)
    db.commit()
    db.refresh(tpl)
    return tpl


@router.post("/templates/{template_id}/duplicate", response_model=DesignTemplateRead, status_code=status.HTTP_201_CREATED)
def duplicate_template(
    template_id: str,
    business: BusinessProfile = Depends(_resolve_business),
    db: Session = Depends(get_db),
) -> DesignTemplate:
    src = db.query(DesignTemplate).filter(DesignTemplate.id == template_id).first()
    if not src:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Template not found")
    copy_tpl = DesignTemplate(
        organization_id=business.organization_id,
        business_id=business.id,
        name=f"{src.name} (Copy)",
        category=src.category,
        subcategory=src.subcategory,
        design_style=src.design_style,
        width=src.width,
        height=src.height,
        supported_platforms=src.supported_platforms,
        thumbnail_svg=src.thumbnail_svg,
        document_json=src.document_json,
        is_system=False,
    )
    db.add(copy_tpl)
    db.commit()
    db.refresh(copy_tpl)
    return copy_tpl


@router.post("/templates/{template_id}/favorite")
def toggle_favorite_template(
    template_id: str,
    membership: OrganizationMember = Depends(get_org_membership),
    db: Session = Depends(get_db),
) -> dict[str, bool]:
    existing = (
        db.query(FavouriteTemplate)
        .filter(FavouriteTemplate.user_id == membership.user_id, FavouriteTemplate.template_id == template_id)
        .first()
    )
    if existing:
        db.delete(existing)
        db.commit()
        return {"is_favorite": False}
    db.add(FavouriteTemplate(user_id=membership.user_id, template_id=template_id))
    db.commit()
    return {"is_favorite": True}


# ---------------- Designs & Pages ----------------
@router.get("/designs", response_model=list[CreativeDesignRead])
def list_designs(
    business: BusinessProfile = Depends(_resolve_business),
    db: Session = Depends(get_db),
) -> list[CreativeDesign]:
    return (
        db.query(CreativeDesign)
        .filter(CreativeDesign.business_id == business.id)
        .order_by(CreativeDesign.updated_at.desc())
        .all()
    )


@router.post("/designs", response_model=CreativeDesignRead, status_code=status.HTTP_201_CREATED)
def create_design(
    payload: CreativeDesignCreate,
    business: BusinessProfile = Depends(_resolve_business),
    db: Session = Depends(get_db),
) -> CreativeDesign:
    design = CreativeDesign(
        organization_id=business.organization_id,
        business_id=business.id,
        template_id=payload.template_id,
        title=payload.title,
    )
    db.add(design)
    db.flush()
    for idx, p in enumerate(payload.pages):
        db.add(
            DesignPage(
                design_id=design.id,
                page_order=idx,
                name=p.name,
                width=p.width,
                height=p.height,
                background=p.background,
                document_json=p.document_json,
            )
        )
    db.commit()
    db.refresh(design)
    return design


@router.get("/designs/{design_id}", response_model=CreativeDesignRead)
def get_design(
    design_id: str,
    business: BusinessProfile = Depends(_resolve_business),
    db: Session = Depends(get_db),
) -> CreativeDesign:
    design = (
        db.query(CreativeDesign)
        .filter(CreativeDesign.id == design_id, CreativeDesign.business_id == business.id)
        .first()
    )
    if not design:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Design not found")
    return design


@router.put("/designs/{design_id}", response_model=CreativeDesignRead)
def update_design(
    design_id: str,
    payload: CreativeDesignUpdate,
    business: BusinessProfile = Depends(_resolve_business),
    db: Session = Depends(get_db),
) -> CreativeDesign:
    design = (
        db.query(CreativeDesign)
        .filter(CreativeDesign.id == design_id, CreativeDesign.business_id == business.id)
        .first()
    )
    if not design:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Design not found")
    if payload.title is not None:
        design.title = payload.title
    if payload.status is not None:
        design.status = payload.status
    if payload.pages is not None:
        db.query(DesignPage).filter(DesignPage.design_id == design.id).delete()
        for idx, p in enumerate(payload.pages):
            db.add(
                DesignPage(
                    design_id=design.id,
                    page_order=idx,
                    name=p.name,
                    width=p.width,
                    height=p.height,
                    background=p.background,
                    document_json=p.document_json,
                )
            )
        ver_num = (
            db.query(CreativeVersion).filter(CreativeVersion.design_id == design.id).count() + 1
        )
        db.add(
            CreativeVersion(
                design_id=design.id,
                version_number=ver_num,
                note=payload.version_note or f"Saved v{ver_num}",
                snapshot_json={"pages": [p.model_dump() for p in payload.pages]},
            )
        )
    db.commit()
    db.refresh(design)
    return design


@router.delete("/designs/{design_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_design(
    design_id: str,
    business: BusinessProfile = Depends(_resolve_business),
    db: Session = Depends(get_db),
) -> None:
    design = (
        db.query(CreativeDesign)
        .filter(CreativeDesign.id == design_id, CreativeDesign.business_id == business.id)
        .first()
    )
    if not design:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Design not found")
    db.delete(design)
    db.commit()


@router.get("/designs/{design_id}/versions", response_model=list[CreativeVersionRead])
def list_design_versions(
    design_id: str,
    business: BusinessProfile = Depends(_resolve_business),
    db: Session = Depends(get_db),
) -> list[CreativeVersion]:
    design = (
        db.query(CreativeDesign)
        .filter(CreativeDesign.id == design_id, CreativeDesign.business_id == business.id)
        .first()
    )
    if not design:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Design not found")
    return (
        db.query(CreativeVersion)
        .filter(CreativeVersion.design_id == design.id)
        .order_by(CreativeVersion.version_number.desc())
        .all()
    )


# ---------------- AI 3-Concept Generator & Social Adaptation ----------------
@router.post("/generate", response_model=AIPosterGenerateResponse, status_code=status.HTTP_201_CREATED)
async def ai_generate_poster_concepts(
    payload: AIPosterGenerateRequest,
    business: BusinessProfile = Depends(_resolve_business),
    db: Session = Depends(get_db),
) -> AIPosterGenerateResponse:
    job = await generate_ai_poster_concepts(
        db,
        business=business,
        prompt=payload.prompt,
        occasion=payload.occasion,
        offer=payload.offer,
        language=payload.language,
        design_style=payload.design_style,
        width=payload.width,
        height=payload.height,
    )
    return AIPosterGenerateResponse(
        job_id=job.id,
        provider=job.provider,
        is_simulated=job.provider == "mock",
        concepts=[AIConceptOption(**c) for c in job.concepts_json],
    )


@router.post("/designs/{design_id}/adapt", response_model=list[SocialVariantRead])
def adapt_design_platforms(
    design_id: str,
    payload: SocialAdaptRequest,
    business: BusinessProfile = Depends(_resolve_business),
    db: Session = Depends(get_db),
) -> list[SocialCreativeVariant]:
    design = (
        db.query(CreativeDesign)
        .filter(CreativeDesign.id == design_id, CreativeDesign.business_id == business.id)
        .first()
    )
    if not design:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Design not found")
    return adapt_design_for_platforms(db, design=design, platforms=payload.platforms)
