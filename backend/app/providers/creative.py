from abc import ABC, abstractmethod
from html import escape
from typing import Any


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
    ) -> dict[str, Any]:
        """Generate a branded image or poster."""

    @abstractmethod
    async def generate_variation(
        self, asset_id: str, aspect_ratio: str
    ) -> dict[str, Any]:
        """Generate a platform-specific visual variation."""


class MockImageGenerationProvider(ImageGenerationProvider):
    """Generates a deterministic branded SVG poster when external image APIs are unavailable."""

    async def generate_image(
        self,
        prompt: str,
        *,
        company_name: str,
        primary_color: str,
        accent_color: str,
    ) -> dict[str, Any]:
        safe_company = escape(company_name[:40])
        safe_prompt = escape(prompt[:72])
        svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 800">'
            f'<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">'
            f'<stop offset="0%" stop-color="{escape(primary_color)}"/>'
            f'<stop offset="100%" stop-color="{escape(accent_color)}"/>'
            f"</linearGradient></defs>"
            f'<rect width="800" height="800" fill="url(#bg)"/>'
            f'<rect x="48" y="48" width="704" height="704" rx="28" fill="none" stroke="#ffffff" stroke-opacity="0.3" stroke-width="3"/>'
            f'<text x="80" y="140" fill="#ffffff" font-family="Inter,sans-serif" font-size="34" font-weight="700">{safe_company}</text>'
            f'<text x="80" y="400" fill="#ffffff" font-family="Inter,sans-serif" font-size="28" font-weight="600">{safe_prompt}</text>'
            f'<text x="80" y="700" fill="#ffffff" fill-opacity="0.8" font-family="Inter,sans-serif" font-size="18">OmniFlow Creative Studio (Simulated Poster)</text>'
            f"</svg>"
        )
        return {"svg": svg, "is_simulated": True}

    async def generate_variation(
        self, asset_id: str, aspect_ratio: str
    ) -> dict[str, Any]:
        return {"asset_id": asset_id, "aspect_ratio": aspect_ratio, "is_simulated": True}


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
