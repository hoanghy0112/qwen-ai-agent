from __future__ import annotations

import asyncio
import time
from typing import Any

from app.logging_config import get_logger
from app.schemas import (
    AvatarRequest,
    AvatarResponse,
    PolishScriptOutput,
    VisemeResponse,
)
from app.services.llm_service import LLMService
from app.services.media_client import MediaClient
from app.services.observability import timed_step, traceable
from app.utils.text_utils import has_pii_pattern, sanitize_script_text, sentence_count

logger = get_logger("avatar_service")


SCRIPT_POLISH_SYSTEM_PROMPT = """You are a script editor for an avatar financial assistant.

Tasks:
1. Keep the script to a maximum of 3 sentences.
2. Remove PII: full legal names, account numbers, and card numbers.
3. Rewrite in natural, conversational language with a friendly tone.
4. Use spoken/conversational style, not formal written style.

NOTE: Currently processing English scripts. Vietnamese language support will be added later.
When Vietnamese support is enabled, the script should use natural spoken Vietnamese (văn phong nói).

Do not invent financial facts not present in the input.
If the script is already good, keep the original intent and only polish lightly.

Return valid JSON only with this schema:
{
  "polished_script": "string"
}
"""


class AvatarService:
    def __init__(
        self,
        llm_service: LLMService | None = None,
        media_client: MediaClient | None = None,
    ) -> None:
        self._llm_service = llm_service or LLMService()
        self._media_client = media_client or MediaClient()

    @traceable(name="polish_script_call")
    async def _polish_script(self, script_text: str, metadata: dict[str, Any]) -> str:
        output = await self._llm_service.invoke_json_with_retry(
            system_prompt=SCRIPT_POLISH_SYSTEM_PROMPT,
            user_prompt=f"Input script:\n{script_text}",
            output_model=PolishScriptOutput,
            run_name="polish_script_call",
            metadata=metadata,
        )
        return output.polished_script.strip()

    @staticmethod
    def _is_valid_polished_script(script: str) -> bool:
        if not script.strip():
            return False
        return 1 <= sentence_count(script) <= 3 and not has_pii_pattern(script)

    @traceable(name="merge_response")
    async def _generate_media(
        self, polished_script: str, metadata: dict[str, Any]
    ) -> AvatarResponse:
        with timed_step("merge_response", metadata):
            tts_task = self._media_client.synthesize_tts(polished_script, metadata)
            viseme_task = self._media_client.generate_visemes(polished_script, metadata)
            tts_result, viseme_result = await asyncio.gather(
                tts_task, viseme_task, return_exceptions=True
            )

            if isinstance(tts_result, Exception):
                logger.error(
                    "TTS branch failed",
                    extra={
                        "extra": {
                            **metadata,
                            "error": str(tts_result),
                            "fallback_used": True,
                        }
                    },
                )
                tts_result = {"audio_url": None, "duration_ms": 0}

            if isinstance(viseme_result, Exception):
                logger.error(
                    "Viseme branch failed",
                    extra={
                        "extra": {
                            **metadata,
                            "error": str(viseme_result),
                            "fallback_used": True,
                        }
                    },
                )
                viseme_result = {"timestamps": [], "mouth_shapes": []}

            tts_payload = (
                tts_result
                if isinstance(tts_result, dict)
                else {"audio_url": None, "duration_ms": 0}
            )
            viseme_payload = (
                viseme_result
                if isinstance(viseme_result, dict)
                else {"timestamps": [], "mouth_shapes": []}
            )

            # Validate audio URL
            audio_url = tts_payload.get("audio_url")
            if audio_url and not str(audio_url).startswith(("http://", "https://")):
                logger.warning(
                    "Invalid audio URL format, setting to None",
                    extra={"extra": {**metadata, "url": str(audio_url)}},
                )
                audio_url = None

            return AvatarResponse(
                audio_url=audio_url,
                duration_ms=int(tts_payload.get("duration_ms", 0)),
                visemes=VisemeResponse(
                    timestamps=list(viseme_payload.get("timestamps", [])),
                    mouth_shapes=list(viseme_payload.get("mouth_shapes", [])),
                ),
                polished_script=polished_script,
            )

    async def generate_avatar_payload(self, payload: AvatarRequest) -> AvatarResponse:
        total_start = time.perf_counter()
        context = payload.context
        metadata = {
            "session_id": "unknown",  # Flow 2/3 should pass this in their own tracking
            "product_id": context.product_id,
        }

        try:
            polished_script = await self._polish_script(payload.script_text, metadata)
        except Exception as exc:
            logger.error(
                "Polish script failed, using fallback sanitize",
                extra={"extra": {**metadata, "error": str(exc), "fallback_used": True}},
            )
            polished_script = sanitize_script_text(payload.script_text)

        if not self._is_valid_polished_script(polished_script):
            polished_script = sanitize_script_text(payload.script_text)

        response = await self._generate_media(polished_script, metadata)

        total_latency_ms = int((time.perf_counter() - total_start) * 1000)
        logger.info(
            "Avatar flow completed",
            extra={"extra": {**metadata, "total_latency_ms": total_latency_ms}},
        )
        return response
