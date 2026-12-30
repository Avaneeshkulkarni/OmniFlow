from typing import Any

from sqlalchemy import JSON, Boolean, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class BrandAsset(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "brand_assets"

    organization_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=False
    )
    business_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("business_profiles.id", ondelete="CASCADE"), index=True, nullable=False
    )
    asset_type: Mapped[str] = mapped_column(
        String(40), default="logo", nullable=False
    )  # logo, secondary_logo, product_image, illustration
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    data_url: Mapped[str] = mapped_column(Text, nullable=False)
    mime_type: Mapped[str] = mapped_column(String(80), default="image/png", nullable=False)


class DesignTemplate(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "design_templates"

    organization_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=True
    )  # NULL = system starter template
    business_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("business_profiles.id", ondelete="CASCADE"), index=True, nullable=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[str] = mapped_column(String(80), index=True, nullable=False)  # festival, business, industry
    subcategory: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    design_style: Mapped[str] = mapped_column(String(80), default="modern", nullable=False)
    width: Mapped[int] = mapped_column(Integer, default=1080, nullable=False)
    height: Mapped[int] = mapped_column(Integer, default=1080, nullable=False)
    supported_platforms: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    thumbnail_svg: Mapped[str] = mapped_column(Text, nullable=False)
    document_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    is_system: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class FavouriteTemplate(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "favourite_templates"
    __table_args__ = (
        UniqueConstraint("user_id", "template_id", name="uq_fav_user_template"),
    )

    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    template_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("design_templates.id", ondelete="CASCADE"), index=True, nullable=False
    )


class CreativeDesign(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "creative_designs"

    organization_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=False
    )
    business_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("business_profiles.id", ondelete="CASCADE"), index=True, nullable=False
    )
    template_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("design_templates.id", ondelete="SET NULL"), nullable=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    schema_version: Mapped[str] = mapped_column(String(20), default="1.0", nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="draft", nullable=False)

    pages: Mapped[list["DesignPage"]] = relationship(
        back_populates="design",
        cascade="all, delete-orphan",
        order_by="DesignPage.page_order",
    )
    versions: Mapped[list["CreativeVersion"]] = relationship(
        back_populates="design", cascade="all, delete-orphan"
    )


class DesignPage(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "design_pages"

    design_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("creative_designs.id", ondelete="CASCADE"), index=True, nullable=False
    )
    page_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    name: Mapped[str] = mapped_column(String(120), default="Page 1", nullable=False)
    width: Mapped[int] = mapped_column(Integer, default=1080, nullable=False)
    height: Mapped[int] = mapped_column(Integer, default=1080, nullable=False)
    background: Mapped[str] = mapped_column(String(40), default="#0F172A", nullable=False)
    document_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)

    design: Mapped["CreativeDesign"] = relationship(back_populates="pages")


class CreativeVersion(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "creative_versions"

    design_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("creative_designs.id", ondelete="CASCADE"), index=True, nullable=False
    )
    version_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    snapshot_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    note: Mapped[str | None] = mapped_column(String(255), nullable=True)

    design: Mapped["CreativeDesign"] = relationship(back_populates="versions")


class CreativeGenerationJob(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "creative_generation_jobs"

    organization_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=False
    )
    business_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("business_profiles.id", ondelete="CASCADE"), index=True, nullable=False
    )
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    provider: Mapped[str] = mapped_column(String(50), nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="completed", nullable=False)
    concepts_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)


class SocialCreativeVariant(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "social_creative_variants"

    design_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("creative_designs.id", ondelete="CASCADE"), index=True, nullable=False
    )
    platform: Mapped[str] = mapped_column(String(50), nullable=False)
    width: Mapped[int] = mapped_column(Integer, nullable=False)
    height: Mapped[int] = mapped_column(Integer, nullable=False)
    has_overflow_warning: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    document_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    caption: Mapped[str] = mapped_column(Text, nullable=False)
    hashtags: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    cta: Mapped[str] = mapped_column(String(80), default="Learn More", nullable=False)
