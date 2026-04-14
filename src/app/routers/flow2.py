"""
Flow 2: Product Recommendation (Next Best Action)
Integrates Flow 1A (Product Classifier) + NBA Agent + Flow 4 (Avatar)
"""

import time
import logging
from functools import lru_cache

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.logging_config import get_logger
from app.routers.flow1 import Flow1ARequest, Flow1AResponse, Flow1Service
from app.services.llm_service import LLMService
from app.services.avatar_service import AvatarService
from app.schemas import AvatarRequest, AvatarContext

logger = get_logger("flow2")
router = APIRouter()

# ==========================================
# Schemas
# ==========================================


class Flow2Request(BaseModel):
    session_id: str = Field(min_length=1)
    user_token: str = Field(min_length=1)
    transaction: dict


class Flow2Response(BaseModel):
    session_id: str
    product_id: str
    script: str
    cta: str
    audio_url: str | None
    duration_ms: int
    latency_ms: int


# ==========================================
# System Prompts
# ==========================================

NBA_SYSTEM_PROMPT = """You are a Shinhan Bank Cross-sell Advisor (Next Best Action).

Task: Pick the best complementary product based on the customer's transaction and segment.

Rules:
- Match → recommend complementary product
- Mismatch → address transaction need, weave segment for rapport
- Script must be max 3 sentences with friendly, conversational tone

Return JSON with exactly 3 keys:
{
  "product_id": "string (product identifier)",
  "script": "string (max 3 sentences, conversational)",
  "cta_action": "string (call-to-action button text)"
}
"""


# ==========================================
# Flow 2 Service
# ==========================================

class Flow2Service:
    def __init__(
        self,
        llm_service: LLMService | None = None,
        flow1_service: Flow1Service | None = None,
        avatar_service: AvatarService | None = None,
    ) -> None:
        self._llm_service = llm_service or LLMService()
        self._flow1_service = flow1_service or Flow1Service()
        self._avatar_service = avatar_service or AvatarService()

    async def recommend(self, request: Flow2Request) -> Flow2Response:
        """
        Execute Flow 2: Product Recommendation
        
        Pipeline:
        1. Call Flow 1A to get customer segment
        2. Call NBA Agent to generate product recommendation + script
        3. Call Flow 4 to polish script and generate audio/visemes
        4. Return complete response
        """
        start_time = time.time()
        logger.info(
            f"Flow 2 started: session={request.session_id}, "
            f"user={request.user_token}, "
            f"transaction={request.transaction}"
        )

        try:
            # Step 1: Call Flow 1A (Product Classifier)
            flow1a_request = Flow1ARequest(user_token=request.user_token)
            flow1a_result = await self._flow1_service.classify_product(flow1a_request)
            segment = flow1a_result.spending_segment
            
            logger.info(f"Flow 1A result: segment={segment}, confidence={flow1a_result.confidence}")

            # TODO: Check if user has travel insurance (database query)
            has_travel_insurance = False

            # Step 2: Call NBA Agent (Generate product recommendation + script)
            logger.info(f"Generating NBA recommendation for segment: {segment}")
            
            user_prompt = (
                f"Segment: {segment} | "
                f"Travel insurance: {'Yes' if has_travel_insurance else 'No'} | "
                f"Transaction: {request.transaction}"
            )

            nba_result = await self._llm_service.invoke_json(
                system_prompt=NBA_SYSTEM_PROMPT,
                user_prompt=user_prompt,
                output_model=self._create_nba_output_model(),
                run_name="flow2_nba_agent",
                metadata={
                    "session_id": request.session_id,
                    "segment": segment,
                },
            )

            product_id = nba_result.product_id
            raw_script = nba_result.script
            cta_action = nba_result.cta_action
            
            logger.info(f"NBA result: product={product_id}, script_length={len(raw_script)}")

            # Step 3: Call Flow 4 (Polish script + generate audio/visemes)
            logger.info(f"Calling Flow 4 to polish script and generate media")
            
            avatar_request = AvatarRequest(
                script_text=raw_script,
                context=AvatarContext(product_id=product_id),
            )
            flow4_result = await self._avatar_service.generate_avatar_payload(avatar_request)

            polished_script = flow4_result.polished_script
            audio_url = flow4_result.audio_url
            duration_ms = flow4_result.duration_ms

            # Calculate latency
            latency_ms = int((time.time() - start_time) * 1000)

            logger.info(
                f"Flow 2 completed: session={request.session_id}, "
                f"latency={latency_ms}ms, "
                f"audio_url={audio_url}"
            )

            return Flow2Response(
                session_id=request.session_id,
                product_id=product_id,
                script=polished_script,
                cta=cta_action,
                audio_url=audio_url,
                duration_ms=duration_ms,
                latency_ms=latency_ms,
            )

        except Exception as e:
            latency_ms = int((time.time() - start_time) * 1000)
            logger.error(
                f"Flow 2 failed: session={request.session_id}, "
                f"latency={latency_ms}ms, "
                f"error={str(e)}",
                exc_info=True,
            )
            raise

    def _create_nba_output_model(self):
        """Create Pydantic model for NBA output."""
        from pydantic import BaseModel

        class NBAOutput(BaseModel):
            product_id: str
            script: str
            cta_action: str

        return NBAOutput


# ==========================================
# Service Factory
# ==========================================

@lru_cache(maxsize=1)
def get_flow2_service() -> Flow2Service:
    return Flow2Service()


# ==========================================
# API Endpoint
# ==========================================

@router.post("/api/flows/recommend", response_model=Flow2Response)
async def recommend(
    request: Flow2Request,
    flow2_service: Flow2Service = Depends(get_flow2_service),
):
    """Flow 2: Product Recommendation with Avatar integration."""
    try:
        return await flow2_service.recommend(request)
    except Exception as e:
        logger.error(f"Flow 2 error: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Flow 2 failed") from e
