from __future__ import annotations

import re
import time
from typing import Any

from app.logging_config import get_logger
from app.schemas import (
    AvatarRequest,
    AvatarResponse,
    PolishScriptOutput,
)
from app.services.observability import traceable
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
    def __init__(self) -> None:
        pass

    @staticmethod
    def _polish_script_rule_based(script_text: str) -> str:
        """Rule-based polish: sanitize PII + truncate to max 3 sentences (~0ms vs ~800ms LLM)."""
        sanitized = sanitize_script_text(script_text)
        # Split on sentence boundaries, keep max 3
        sentences = re.split(r'(?<=[.!?])\s+', sanitized.strip())
        truncated = ' '.join(sentences[:3]).strip()
        return truncated if truncated else sanitized

    @staticmethod
    def _is_valid_polished_script(script: str) -> bool:
        if not script.strip():
            return False
        return 1 <= sentence_count(script) <= 3 and not has_pii_pattern(script)

    async def generate_avatar_payload(self, payload: AvatarRequest) -> AvatarResponse:
        total_start = time.perf_counter()
        context = payload.context
        metadata = {
            "session_id": "unknown",
            "product_id": context.product_id,
        }

        # Fix 1: Rule-based polish (~0ms) thay cho LLM polish (~800ms)
        polished_script = self._polish_script_rule_based(payload.script_text)

        if not self._is_valid_polished_script(polished_script):
            polished_script = sanitize_script_text(payload.script_text)

        total_latency_ms = int((time.perf_counter() - total_start) * 1000)
        logger.info(
            "Avatar flow completed (rule-based polish)",
            extra={"extra": {**metadata, "total_latency_ms": total_latency_ms}},
        )
        return AvatarResponse(polished_script=polished_script)
