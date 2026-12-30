from abc import ABC, abstractmethod
from html import escape
from typing import Any, ClassVar


class ImageGenerationProvider(ABC):
    """Provider-independent interface for image/poster generation."""

    @abstractmethod
    async def generate_image(
        self,
        prompt: str,
        *,
        company_name: str,
        primary_color: str,
        accent_color: str,
        template: str = "festive_celebration",
        headline: str = "",
        cta: str = "Learn More",
        website: str | None = None,
        contact_line: str | None = None,
        logo_url: str | None = None,
    ) -> dict[str, Any]:
        """Generate a branded image or poster."""

    @abstractmethod
    async def generate_variation(
        self, asset_id: str, aspect_ratio: str
    ) -> dict[str, Any]:
        """Generate a platform-specific visual variation."""


class BrandedTemplateImageProvider(ImageGenerationProvider):
    """Renders crisp, template-based SVG marketing posters with brand colors, logo, and company info."""

    TEMPLATES: ClassVar[dict[str, str]] = {
        "festive_celebration": "Festive Celebration",
        "product_launch": "Product Launch",
        "sale_promo": "Sale & Promotion",
        "corporate_announcement": "Corporate Announcement",
    }

    async def generate_image(
        self,
        prompt: str,
        *,
        company_name: str,
        primary_color: str,
        accent_color: str,
        template: str = "festive_celebration",
        headline: str = "",
        cta: str = "Learn More",
        website: str | None = None,
        contact_line: str | None = None,
        logo_url: str | None = None,
    ) -> dict[str, Any]:
        safe_company = escape((company_name or "Your Brand")[:42])
        safe_headline = escape((headline or prompt)[:64])
        safe_prompt = escape(prompt[:110])
        safe_cta = escape((cta or "Learn More")[:24])
        safe_web = escape((website or "")[:48])
        safe_contact = escape((contact_line or "")[:56])
        p_col = escape(primary_color or "#312E81")
        a_col = escape(accent_color or "#6366F1")

        # Decorative motif per template
        if template == "festive_celebration":
            motif = (
                '<circle cx="670" cy="140" r="140" fill="#ffffff" fill-opacity="0.08"/>'
                '<circle cx="670" cy="140" r="90" fill="#ffffff" fill-opacity="0.10"/>'
                '<circle cx="130" cy="640" r="110" fill="#ffffff" fill-opacity="0.07"/>'
            )
            badge = "FESTIVE GREETINGS"
        elif template == "product_launch":
            motif = (
                '<polygon points="620,60 760,200 620,340 480,200" fill="#ffffff" fill-opacity="0.08"/>'
                '<rect x="70" y="540" width="220" height="8" rx="4" fill="#ffffff" fill-opacity="0.4"/>'
            )
            badge = "NEW LAUNCH"
        elif template == "sale_promo":
            motif = (
                '<rect x="520" y="60" width="210" height="210" rx="32" transform="rotate(15 625 165)" fill="#ffffff" fill-opacity="0.10"/>'
                '<circle cx="110" cy="120" r="65" fill="#ffffff" fill-opacity="0.08"/>'
            )
            badge = "SPECIAL OFFER"
        else:
            motif = (
                '<line x1="60" y1="220" x2="740" y2="220" stroke="#ffffff" stroke-opacity="0.2" stroke-width="2"/>'
                '<rect x="640" y="80" width="90" height="90" rx="16" fill="#ffffff" fill-opacity="0.10"/>'
            )
            badge = "ANNOUNCEMENT"

        logo_block = (
            f'<image href="{escape(logo_url)}" x="72" y="72" width="64" height="64" preserveAspectRatio="xMidYMid meet"/>'
            if logo_url
            else f'<rect x="72" y="72" width="56" height="56" rx="14" fill="#ffffff" fill-opacity="0.2"/>'
            f'<text x="100" y="109" text-anchor="middle" fill="#ffffff" font-family="Inter,sans-serif" font-size="24" font-weight="800">{escape((company_name or "O")[:1].upper())}</text>'
        )

        footer_text = " · ".join(part for part in [safe_web, safe_contact] if part) or safe_company

        svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 800">'
            f'<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">'
            f'<stop offset="0%" stop-color="{p_col}"/>'
            f'<stop offset="100%" stop-color="{a_col}"/>'
            f"</linearGradient></defs>"
            f'<rect width="800" height="800" fill="url(#bg)"/>'
            f"{motif}"
            f'<rect x="44" y="44" width="712" height="712" rx="28" fill="none" stroke="#ffffff" stroke-opacity="0.28" stroke-width="2.5"/>'
            f"{logo_block}"
            f'<text x="148" y="108" fill="#ffffff" font-family="Inter,sans-serif" font-size="28" font-weight="700">{safe_company}</text>'
            f'<rect x="72" y="250" width="210" height="34" rx="17" fill="#ffffff" fill-opacity="0.2"/>'
            f'<text x="177" y="272" text-anchor="middle" fill="#ffffff" font-family="Inter,sans-serif" font-size="13" font-weight="700" letter-spacing="1.5">{badge}</text>'
            f'<text x="72" y="355" fill="#ffffff" font-family="Inter,sans-serif" font-size="38" font-weight="800">{safe_headline[:30]}</text>'
            f'<text x="72" y="405" fill="#ffffff" font-family="Inter,sans-serif" font-size="34" font-weight="700">{safe_headline[30:62]}</text>'
            f'<text x="72" y="470" fill="#ffffff" fill-opacity="0.9" font-family="Inter,sans-serif" font-size="20">{safe_prompt[:55]}</text>'
            f'<text x="72" y="502" fill="#ffffff" fill-opacity="0.9" font-family="Inter,sans-serif" font-size="20">{safe_prompt[55:110]}</text>'
            f'<rect x="72" y="555" width="220" height="54" rx="27" fill="#ffffff"/>'
            f'<text x="182" y="589" text-anchor="middle" fill="{p_col}" font-family="Inter,sans-serif" font-size="18" font-weight="700">{safe_cta}</text>'
            f'<rect x="44" y="676" width="712" height="80" rx="0" fill="#000000" fill-opacity="0.25"/>'
            f'<text x="72" y="724" fill="#ffffff" fill-opacity="0.92" font-family="Inter,sans-serif" font-size="17" font-weight="500">{footer_text}</text>'
            f"</svg>"
        )
        return {"svg": svg, "is_simulated": False, "template": template}

    async def generate_variation(
        self, asset_id: str, aspect_ratio: str
    ) -> dict[str, Any]:
        return {"asset_id": asset_id, "aspect_ratio": aspect_ratio, "is_simulated": False}


# Backwards-compatible alias
MockImageGenerationProvider = BrandedTemplateImageProvider


class SocialPublishingProvider(ABC):
    """Provider-independent interface for social media publishing."""

    @abstractmethod
    async def publish_post(self, platform: str, caption: str) -> dict[str, Any]:
        """Publish a post to a social platform."""


class MockSocialPublishingProvider(SocialPublishingProvider):
    """Simulated social publisher used when official OAuth tokens are not connected."""

    async def publish_post(self, platform: str, caption: str) -> dict[str, Any]:
        return {
            "platform": platform,
            "external_post_id": f"sim_{platform}_post_001",
            "status": "published_simulated",
            "is_simulated": True,
        }
