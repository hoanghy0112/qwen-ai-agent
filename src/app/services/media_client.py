from typing import Any

import httpx

from app.config import get_settings
from app.services.observability import timed_step, traceable


class MediaClient:
    def __init__(self) -> None:
        settings = get_settings()
        self._tts_url = settings.tts_service_url
        self._viseme_url = settings.viseme_service_url
        # Shared HTTP client with connection pooling
        self._http_client = httpx.AsyncClient(
            timeout=8.0,
            limits=httpx.Limits(max_connections=50, max_keepalive_connections=10),
        )

    async def close(self) -> None:
        """Close the shared HTTP client."""
        await self._http_client.aclose()

    @traceable(name="tts_call")
    async def synthesize_tts(
        self, polished_script: str, metadata: dict[str, Any]
    ) -> dict[str, Any]:
        payload = {"text": polished_script}
        with timed_step("tts_call", metadata):
            try:
                response = await self._http_client.post(self._tts_url, json=payload)
                response.raise_for_status()
                data = response.json()
                return {
                    "audio_url": data.get("audio_url"),
                    "duration_ms": int(data.get("duration_ms", 0)),
                }
            except Exception:
                return {"audio_url": None, "duration_ms": 0}

    @traceable(name="viseme_call")
    async def generate_visemes(
        self, polished_script: str, metadata: dict[str, Any]
    ) -> dict[str, Any]:
        payload = {"text": polished_script}
        with timed_step("viseme_call", metadata):
            try:
                response = await self._http_client.post(self._viseme_url, json=payload)
                response.raise_for_status()
                data = response.json()
                return {
                    "timestamps": data.get("timestamps", []),
                    "mouth_shapes": data.get("mouth_shapes", []),
                }
            except Exception:
                return {"timestamps": [], "mouth_shapes": []}
