from abc import ABC, abstractmethod
from typing import Any

import httpx


class AdvertisingProvider(ABC):
    """Provider-independent interface for advertising platforms (Meta, Google, TikTok, etc.)."""

    @abstractmethod
    async def get_accounts(self, access_token: str) -> list[dict[str, Any]]:
        """List accessible advertising accounts."""

    @abstractmethod
    async def get_campaigns(self, access_token: str, account_id: str) -> list[dict[str, Any]]:
        """Retrieve campaigns for an ad account."""

    @abstractmethod
    async def create_campaign(
        self, access_token: str, account_id: str, payload: dict[str, Any]
    ) -> dict[str, Any]:
        """Create a campaign on the external platform."""

    @abstractmethod
    async def pause_campaign(self, access_token: str, campaign_id: str) -> dict[str, Any]:
        """Pause an active campaign."""

    @abstractmethod
    async def resume_campaign(self, access_token: str, campaign_id: str) -> dict[str, Any]:
        """Resume a paused campaign."""

    @abstractmethod
    async def get_insights(self, access_token: str, campaign_id: str) -> dict[str, Any]:
        """Retrieve campaign performance insights."""


class MockAdvertisingProvider(AdvertisingProvider):
    """Simulated advertising provider for testing and demo mode without real ad spend."""

    async def get_accounts(self, access_token: str) -> list[dict[str, Any]]:
        return [
            {
                "id": "act_demo_001",
                "name": "OmniFlow Demo Ad Account",
                "currency": "INR",
                "is_simulated": True,
            }
        ]

    async def get_campaigns(self, access_token: str, account_id: str) -> list[dict[str, Any]]:
        return []

    async def create_campaign(
        self, access_token: str, account_id: str, payload: dict[str, Any]
    ) -> dict[str, Any]:
        return {
            "external_campaign_id": f"sim_cmp_{payload.get('name', '001')[:12]}",
            "status": "active",
            "is_simulated": True,
            "payload": payload,
        }

    async def pause_campaign(self, access_token: str, campaign_id: str) -> dict[str, Any]:
        return {"external_campaign_id": campaign_id, "status": "paused", "is_simulated": True}

    async def resume_campaign(self, access_token: str, campaign_id: str) -> dict[str, Any]:
        return {"external_campaign_id": campaign_id, "status": "active", "is_simulated": True}

    async def get_insights(self, access_token: str, campaign_id: str) -> dict[str, Any]:
        return {
            "spend": 450.0,
            "impressions": 6200,
            "clicks": 155,
            "conversions": 9,
            "platform_reported_revenue": 1800.0,
            "is_simulated": True,
        }


class MetaAdvertisingProvider(AdvertisingProvider):
    """Official Meta Marketing API (Graph API v21.0) adapter."""

    BASE_URL = "https://graph.facebook.com/v21.0"

    async def get_accounts(self, access_token: str) -> list[dict[str, Any]]:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.get(
                f"{self.BASE_URL}/me/adaccounts",
                params={"fields": "id,name,currency,account_status", "access_token": access_token},
            )
            resp.raise_for_status()
            return resp.json().get("data", [])

    async def get_campaigns(self, access_token: str, account_id: str) -> list[dict[str, Any]]:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.get(
                f"{self.BASE_URL}/{account_id}/campaigns",
                params={"fields": "id,name,objective,status,daily_budget", "access_token": access_token},
            )
            resp.raise_for_status()
            return resp.json().get("data", [])

    async def create_campaign(
        self, access_token: str, account_id: str, payload: dict[str, Any]
    ) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(
                f"{self.BASE_URL}/{account_id}/campaigns",
                data={
                    "name": payload["name"],
                    "objective": payload.get("objective", "OUTCOME_SALES"),
                    "status": "PAUSED",
                    "special_ad_categories": "[]",
                    "access_token": access_token,
                },
            )
            resp.raise_for_status()
            data = resp.json()
            return {
                "external_campaign_id": data["id"],
                "status": "paused",
                "is_simulated": False,
            }

    async def pause_campaign(self, access_token: str, campaign_id: str) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(
                f"{self.BASE_URL}/{campaign_id}",
                data={"status": "PAUSED", "access_token": access_token},
            )
            resp.raise_for_status()
            return {"external_campaign_id": campaign_id, "status": "paused", "is_simulated": False}

    async def resume_campaign(self, access_token: str, campaign_id: str) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(
                f"{self.BASE_URL}/{campaign_id}",
                data={"status": "ACTIVE", "access_token": access_token},
            )
            resp.raise_for_status()
            return {"external_campaign_id": campaign_id, "status": "active", "is_simulated": False}

    async def get_insights(self, access_token: str, campaign_id: str) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.get(
                f"{self.BASE_URL}/{campaign_id}/insights",
                params={"fields": "spend,impressions,clicks", "access_token": access_token},
            )
            resp.raise_for_status()
            rows = resp.json().get("data", [])
            row = rows[0] if rows else {}
            return {
                "spend": float(row.get("spend", 0.0)),
                "impressions": int(row.get("impressions", 0)),
                "clicks": int(row.get("clicks", 0)),
                "conversions": 0,
                "platform_reported_revenue": 0.0,
                "is_simulated": False,
            }


def get_advertising_provider(is_demo: bool = True) -> AdvertisingProvider:
    return MockAdvertisingProvider() if is_demo else MetaAdvertisingProvider()
