from enum import Enum
from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, Boolean, Float, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.user import Organization


class AutonomyMode(str, Enum):
    ADVISORY = "advisory"
    APPROVAL = "approval"
    AUTONOMOUS = "autonomous"


class BusinessProfile(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "business_profiles"

    organization_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    industry: Mapped[str] = mapped_column(String(120), nullable=False)
    business_type: Mapped[str] = mapped_column(String(80), default="ecommerce", nullable=False)
    website_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    currency: Mapped[str] = mapped_column(String(10), default="INR", nullable=False)
    timezone: Mapped[str] = mapped_column(String(64), default="Asia/Kolkata", nullable=False)
    autonomy_mode: Mapped[str] = mapped_column(
        String(32), default=AutonomyMode.APPROVAL.value, nullable=False
    )
    emergency_stop: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    organization: Mapped["Organization"] = relationship(back_populates="businesses")  # type: ignore[name-defined]
    brand_identity: Mapped["BrandIdentityProfile | None"] = relationship(
        back_populates="business", uselist=False, cascade="all, delete-orphan"
    )
    budget_constraint: Mapped["BudgetConstraint | None"] = relationship(
        back_populates="business", uselist=False, cascade="all, delete-orphan"
    )


class BrandIdentityProfile(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "brand_identity_profiles"

    organization_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=False
    )
    business_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("business_profiles.id", ondelete="CASCADE"),
        unique=True,
        index=True,
        nullable=False,
    )
    company_name: Mapped[str] = mapped_column(String(255), nullable=False)
    logo_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    brand_colors: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    fonts: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    brand_guidelines: Mapped[str | None] = mapped_column(Text, nullable=True)
    website: Mapped[str | None] = mapped_column(String(500), nullable=True)
    products: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    services: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    contact_info: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    brand_tone: Mapped[str] = mapped_column(String(120), default="professional", nullable=False)
    target_customers: Mapped[str | None] = mapped_column(Text, nullable=True)
    preferred_creative_styles: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)

    business: Mapped["BusinessProfile"] = relationship(back_populates="brand_identity")


class BudgetConstraint(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "budget_constraints"

    organization_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=False
    )
    business_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("business_profiles.id", ondelete="CASCADE"),
        unique=True,
        index=True,
        nullable=False,
    )
    max_daily_budget: Mapped[float] = mapped_column(Float, default=2000.0, nullable=False)
    max_monthly_budget: Mapped[float] = mapped_column(Float, default=50000.0, nullable=False)
    max_campaign_spend: Mapped[float] = mapped_column(Float, default=25000.0, nullable=False)
    max_budget_increase_pct: Mapped[float] = mapped_column(Float, default=25.0, nullable=False)
    require_approval_above: Mapped[float] = mapped_column(Float, default=5000.0, nullable=False)
    allowed_objectives: Mapped[list[str]] = mapped_column(
        JSON,
        default=lambda: ["sales", "leads", "traffic", "awareness"],
        nullable=False,
    )

    business: Mapped["BusinessProfile"] = relationship(back_populates="budget_constraint")
