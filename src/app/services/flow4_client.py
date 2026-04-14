"""
Flow 4 Client Utility
HTTP client to call Flow 4 (Avatar) from Flow 2 and Flow 3.

This allows Flow 2/3 to send scripts to Flow 4 for:
- Script polishing (PII removal, max 3 sentences)
- TTS audio generation
- Viseme (lip sync) data generation
"""

import httpx
from pydantic import BaseModel, Field

from app.config import get_settings
from app.logging_config import get_logger

logger = get_logger("flow4_client")


# ==========================================
# Schemas (matching Flow 4 internal contract)
# ==========================================

class Flow4Context(BaseModel):
    product_id: str | None = Field(default=None, max_length=50)


class Flow4Request(BaseModel):
    script_text: str = Field(min_length=1, max_length=500)
    context: Flow4Context = Field(default_factory=Flow4Context)


class Flow4VisemeResponse(BaseModel):
    timestamps: list[float]
    mouth_shapes: list[str]


class Flow4Response(BaseModel):
    audio_url: str | None
    visemes: Flow4VisemeResponse
    duration_ms: int
    polished_script: str


# ==========================================
# Flow 4 Client
# ==========================================

class Flow4Client:
    """HTTP client to call Flow 4 Avatar API."""

    def __init__(self) -> None:
        settings = get_settings()
        self._flow4_url = settings.flow4_service_url
        self._timeout = 15.0  # Flow 4 may take longer due to TTS

    async def generate_avatar(
        self,
        script_text: str,
        product_id: str | None = None,
    ) -> Flow4Response:
        """
        Call Flow 4 to polish script and generate audio/visemes.
        
        Args:
            script_text: Raw script from Flow 2 or Flow 3
            product_id: Product identifier for context
            
        Returns:
            Flow4Response with polished_script, audio_url, visemes, duration_ms
            
        Raises:
            httpx.HTTPError: If Flow 4 call fails
        """
        payload = Flow4Request(
            script_text=script_text,
            context=Flow4Context(product_id=product_id),
        )

        logger.info(
            f"Calling Flow 4: script_length={len(script_text)}, product_id={product_id}"
        )

        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                response = await client.post(
                    self._flow4_url,
                    json=payload.model_dump(),
                )
                response.raise_for_status()
                
                result = Flow4Response(**response.json())
                
                logger.info(
                    f"Flow 4 success: audio_url={result.audio_url}, "
                    f"duration_ms={result.duration_ms}, "
                    f"viseme_count={len(result.visemes.timestamps)}"
                )
                
                return result
                
        except httpx.ConnectError as e:
            logger.error(f"Flow 4 connection failed: {e}")
            raise
        except httpx.HTTPStatusError as e:
            logger.error(f"Flow 4 HTTP error: {e.response.status_code} - {e.response.text}")
            raise
        except Exception as e:
            logger.error(f"Flow 4 unexpected error: {e}")
            raise
