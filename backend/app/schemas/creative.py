from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field


class CreativeGenerateRequest(BaseModel):
    prompt: str = Field(min_length=3, max_length=1000)
    asset_type: Literal["poster", "ad_copy", "carousel", "video_script"] = "poster"
    template: Literal[
        "festive_celebration",
        "product_launch",
        "sale_promo",
        "corporate_announcement",
    ] = "festive_celebration"
    include_company_info: bool = True
    event_name: str | None = None
    language: Literal["en", "hi", "mr"] = "en"


class CreativeVariationRead(BaseModel):
    id: str
    platform: str
    aspect_ratio: str
    adapted_caption: str
    adapted_hashtags: list[str]
    tone: str

    model_config = {"from_attributes": True}


class CreativeAssetRead(BaseModel):
    id: str
    title: str
    asset_type: str
    event_name: str | None
    language: str
    headline: str
    primary_text: str
    cta: str
    hashtags: list[str]
    svg_preview: str | None
    is_simulated: bool
    created_at: datetime
    variations: list[CreativeVariationRead] = []

    model_config = {"from_attributes": True}


class SocialPostCreate(BaseModel):
    creative_asset_id: str | None = None
    platform: Literal["instagram", "facebook", "linkedin", "x", "tiktok", "youtube", "pinterest"]
    caption: str = Field(min_length=1, max_length=3000)
    hashtags: list[str] = Field(default_factory=list)
    scheduled_for: datetime | None = None


class SocialPostRead(BaseModel):
    id: str
    creative_asset_id: str | None
    platform: str
    caption: str
    hashtags: list[str]
    status: str
    scheduled_for: datetime | None
    external_post_id: str | None
    is_simulated: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class FestivalEventRead(BaseModel):
    id: str
    name: str
    event_date: date
    category: str
    region: str
    relevance_note: str

    model_config = {"from_attributes": True}
