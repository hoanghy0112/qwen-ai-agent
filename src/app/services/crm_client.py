"""HTTP client for the Gaussora CRM API (NestJS) used by Flow 2.

Currently only wraps the `POST /products/search` endpoint that performs a
pgvector semantic search against the product catalogue.
"""

from __future__ import annotations

import logging
from typing import Any

import httpx

from app.config import get_settings

logger = logging.getLogger(__name__)


class CRMClient:
    """Thin async HTTP client for the CRM API."""

    def __init__(self, base_url: str | None = None, timeout: float = 15.0) -> None:
        settings = get_settings()
        self._base_url = (base_url or settings.crm_api_url).rstrip("/")
        self._timeout = timeout

    async def search_products(
        self,
        *,
        query: str,
        customer_type: str | None = None,
        category: str | None = None,
        limit: int = 5,
    ) -> list[dict[str, Any]]:
        """Call `POST {CRM_API_URL}/products/search`.

        Returns a list of candidate products (id, productCode, name,
        category, description, content, similarity). On any failure we
        return an empty list so Flow 2 can degrade gracefully.
        """
        url = f"{self._base_url}/products/search"
        payload = {
            "query": query,
            "customerType": customer_type,
            "category": category,
            "limit": limit,
        }

        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                res = await client.post(url, json=payload)
                res.raise_for_status()
                data = res.json()
                if isinstance(data, list):
                    return data
                logger.warning(
                    "Unexpected CRM /products/search response shape: %s", type(data)
                )
                return []
        except httpx.HTTPError as exc:
            logger.warning("CRM product search failed: %s", exc)
            return []
