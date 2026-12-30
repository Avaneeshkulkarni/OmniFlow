from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class BrandAssetCreate(BaseModel):
    asset_type: Literal["logo", "secondary_logo", "product_image", "illustration"] = "logo"
    name: str = Field(min_length=1, max_length=255)
    data_url: str = Field(min_length=5)
    mime_type: str = "image/png"


class BrandAssetRead(BrandAssetCreate):
    id: str
    business_id: str
    created_at: datetime

    model_config = {"from_attributes": True}


class DesignTemplateRead(BaseModel):
    id: str
    name: str
    category: str
    subcategory: str
    design_style: str
    width: int
    height: int
    supported_platforms: list[str]
    thumbnail_svg: str
    document_json: dict[str, Any]
    is_system: bool
    is_favorite: bool = False

    model_config = {"from_attributes": True}


class DesignTemplateCreate(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    category: str = "business"
    subcategory: str = "custom"
    design_style: str = "modern"
    width: int = 1080
    height: int = 1080
    supported_platforms: list[str] = Field(default_factory=lambda: ["instagram", "facebook"])
    document_json: dict[str, Any]


class DesignPagePayload(BaseModel):
    id: str | None = None
    page_order: int = 0
    name: str = "Page 1"
    width: int = 1080
    height: int = 1080
    background: str = "#0F172A"
    document_json: dict[str, Any] = Field(default_factory=dict)


class DesignPageRead(DesignPagePayload):
    id: str

    model_config = {"from_attributes": True}


class CreativeDesignCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    template_id: str | None = None
    pages: list[DesignPagePayload] = Field(min_length=1)


class CreativeDesignUpdate(BaseModel):
    title: str | None = None
    status: str | None = None
    version_note: str | None = None
    pages: list[DesignPagePayload] | None = None


class CreativeDesignRead(BaseModel):
    id: str
    business_id: str
    template_id: str | None
    title: str
    schema_version: str
    status: str
    created_at: datetime
    updated_at: datetime
    pages: list[DesignPageRead] = []

    model_config = {"from_attributes": True}


class CreativeVersionRead(BaseModel):
    id: str
    version_number: int
    note: str | None
    snapshot_json: dict[str, Any]
    created_at: datetime

    model_config = {"from_attributes": True}


class AIPosterGenerateRequest(BaseModel):
    prompt: str = Field(min_length=3, max_length=2000)
    occasion: str | None = None
    offer: str | None = None
    language: Literal["en", "hi", "mr"] = "en"
    design_style: str = "modern luxury"
    width: int = 1080
    height: int = 1080


class AIConceptOption(BaseModel):
    concept_name: str
    layout_type: str
    rationale: str
    document_json: dict[str, Any]


class AIPosterGenerateResponse(BaseModel):
    job_id: str
    provider: str
    is_simulated: bool
    concepts: list[AIConceptOption]


class SocialAdaptRequest(BaseModel):
    platforms: list[
        Literal["instagram_post", "instagram_story", "linkedin_post", "x_post", "youtube_thumbnail"]
    ] = Field(default_factory=lambda: ["instagram_post", "instagram_story", "linkedin_post", "x_post"])


class SocialVariantRead(BaseModel):
    id: str
    platform: str
    width: int
    height: int
    has_overflow_warning: bool
    document_json: dict[str, Any]
    caption: str
    hashtags: list[str]
    cta: str

    model_config = {"from_attributes": True}
