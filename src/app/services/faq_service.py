from __future__ import annotations

import time
from typing import Any

from app.logging_config import get_logger
from app.schemas import FAQModelOutput, FAQRequest, FAQResponse
from app.services.llm_service import LLMService
from app.services.observability import traceable
from app.utils.text_utils import is_suspicious_prompt

logger = get_logger("faq_service")


FAQ_SYSTEM_PROMPT = """You are a financial FAQ assistant for the Shinhan app.

Rules:
- Keep answers concise and easy to understand, max 4 sentences.
- Use only information from the question and provided context.
- Do not invent numbers, do not promise returns, and do not provide absolute financial guarantees.
- If data is missing, clearly say there is not enough information and ask for clarification.
- Keep a polite and friendly tone.

NOTE: Currently processing English questions. Vietnamese language support will be added later.
When Vietnamese support is enabled, answer in Vietnamese.

Return valid JSON only:
{
  "answer": "string",
  "disclaimer": "string",
  "confidence": "high|medium|low",
  "suggested_next_action": "string (optional)"
}
"""


FAQ_FALLBACK_RESPONSE = FAQResponse(
    answer="I do not have enough information to answer accurately right now. Could you clarify what you want to know?",
    disclaimer="This information is for reference only and is not personalized financial advice.",
    confidence="low",
    suggested_next_action="contact_support",
)


FAQ_SAFETY_RESPONSE = FAQResponse(
    answer="I can help with product and investment follow-up questions in this app. Please ask your question directly.",
    disclaimer="This information is for reference only and is not personalized financial advice.",
    confidence="low",
)


class FAQService:
    def __init__(self, llm_service: LLMService | None = None) -> None:
        self._llm_service = llm_service or LLMService()

    @traceable(name="faq_handler_call")
    async def answer(self, payload: FAQRequest) -> FAQResponse:
        start_time = time.perf_counter()
        metadata: dict[str, Any] = {
            "session_id": payload.session_id,
            "flow_type": payload.context.flow_type,
            "question_length": len(payload.question),
        }

        if is_suspicious_prompt(payload.question):
            latency_ms = int((time.perf_counter() - start_time) * 1000)
            logger.info(
                "FAQ safety pre-check triggered",
                extra={
                    "extra": {
                        **metadata,
                        "latency_ms": latency_ms,
                        "fallback_used": True,
                    }
                },
            )
            return FAQ_SAFETY_RESPONSE

        # Build structured context instead of JSON dump
        context_parts = [f"Question: {payload.question}"]
        if payload.context.last_script:
            context_parts.append(f"Previous script: {payload.context.last_script}")
        if payload.context.product_id:
            context_parts.append(f"Product ID: {payload.context.product_id}")
        if payload.context.product_name:
            context_parts.append(f"Product Name: {payload.context.product_name}")
        if payload.context.product_description:
            context_parts.append(f"Product Description: {payload.context.product_description}")
        if payload.context.product_content:
            context_parts.append(f"Product Content: {payload.context.product_content}")
        if payload.context.product_condition:
            context_parts.append(f"Product Condition: {payload.context.product_condition}")
        if payload.context.product_attributes:
            context_parts.append(f"Product Attributes: {payload.context.product_attributes}")
        if payload.context.allocation:
            context_parts.append(f"Allocation: {payload.context.allocation}")
        if payload.context.flow_type:
            context_parts.append(f"Flow type: {payload.context.flow_type}")

        user_prompt = "\n".join(context_parts)

        try:
            llm_output = await self._llm_service.invoke_json_with_retry(
                system_prompt=FAQ_SYSTEM_PROMPT,
                user_prompt=user_prompt,
                output_model=FAQModelOutput,
                run_name="faq_handler_call",
                metadata=metadata,
            )
            response = FAQResponse(**llm_output.model_dump())
            fallback_used = False
            
            # Downgrade confidence to medium if context is minimal but LLM said "high"
            if (
                response.confidence == "high"
                and not payload.context.last_script
                and not payload.context.product_id
            ):
                response.confidence = "medium"
        except Exception as exc:
            logger.error(
                "FAQ LLM call failed; using fallback response",
                extra={"extra": {**metadata, "error": str(exc), "fallback_used": True}},
            )
            response = FAQ_FALLBACK_RESPONSE
            fallback_used = True

        latency_ms = int((time.perf_counter() - start_time) * 1000)
        logger.info(
            "FAQ handler completed",
            extra={
                "extra": {
                    **metadata,
                    "latency_ms": latency_ms,
                    "fallback_used": fallback_used,
                    "answer_length": len(response.answer),
                    "confidence": response.confidence,
                }
            },
        )
        return response
