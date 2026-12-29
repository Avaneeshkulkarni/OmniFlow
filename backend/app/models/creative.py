from datetime import date, datetime
from typing import Any

from sqlalchemy import JSON, Boolean, Date, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin, utc_now


class CreativeAsset(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "creative_assets"

    organization_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=False
    )
    business_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("business_profiles.id", ondelete="CASCADE"), index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    asset_type: Mapped[str] = mapped_column(String(50), default="poster", nullable=False)
    event_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    language: Mapped[str] = mapped_column(String(16), default="en", nullable=False)
    headline: Mapped[str] = mapped_column(String(255), nullable=False)
    primary_text: Mapped[str] = mapped_column(Text, nullable=False)
    cta: Mapped[str] = mapped_column(String(80), default="Learn More", nullable=False)
    hashtags: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    svg_preview: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    variations: Mapped[list["CreativeVariation"]] = relationship(
        back_populates="asset", cascade="all, delete-orphan"
    )


class CreativeVariation(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "creative_variations"

    creative_asset_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("creative_assets.id", ondelete="CASCADE"), index=True, nullable=False
    )
    platform: Mapped[str] = mapped_column(String(40), nullable=False)
    aspect_ratio: Mapped[str] = mapped_column(String(20), nullable=False)
    adapted_caption: Mapped[str] = mapped_column(Text, nullable=False)
    adapted_hashtags: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    tone: Mapped[str] = mapped_column(String(60), nullable=False)

    asset: Mapped["CreativeAsset"] = relationship(back_populates="variations")


class SocialPost(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "social_posts"

    organization_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=False
    )
    business_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("business_profiles.id", ondelete="CASCADE"), index=True, nullable=False
    )
    creative_asset_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("creative_assets.id", ondelete="SET NULL"), nullable=True
    )
    platform: Mapped[str] = mapped_column(String(40), nullable=False)
    caption: Mapped[str] = mapped_column(Text, nullable=False)
    hashtags: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="draft", nullable=False)
    scheduled_for: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    external_post_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class PublishingRecord(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "publishing_records"

    social_post_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("social_posts.id", ondelete="CASCADE"), index=True, nullable=False
    )
    provider: Mapped[str] = mapped_column(String(50), nullable=False)
    status: Mapped[str] = mapped_column(String(40), nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    response_payload: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )


class FestivalEvent(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "festival_events"

    business_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("business_profiles.id", ondelete="CASCADE"), index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    event_date: Mapped[date] = mapped_column(Date, nullable=False)
    category: Mapped[str] = mapped_column(String(60), default="festival", nullable=False)
    region: Mapped[str] = mapped_column(String(60), default="IN", nullable=False)
    relevance_note: Mapped[str] = mapped_column(Text, nullable=False)
