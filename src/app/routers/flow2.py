"""
Flow 2: Product Recommendation (Next Best Action)

New contract (called by the CRM API's BullMQ `recommendations` worker):

    POST /api/flows/recommend
    {
      "session_id":           str,
      "account_id":           str   (optional),
      "customer_type":        str   (optional, e.g. "INDIVIDUAL"),
      "transaction":          { ... current transaction ... },
      "recent_transactions":  [ ... last ~10 transactions ... ]   (optional),
      "aggregated_sectors":   [ { sector, totalAmount, transactionCount } ] (optional)
    }

Pipeline:
    1. Build a short natural-language query describing the customer +
       current transaction.
    2. Call the CRM product search endpoint (pgvector + qwen embeddings)
       to retrieve the top-K candidate products.
    3. Ask the NBA agent to pick one product and draft a 2-sentence
       cross-sell script.
    4. Polish the script through the Avatar service.
    5. Return `{ session_id, product_id, script, cta, latency_ms }`.
"""

from __future__ import annotations

import time
from functools import lru_cache
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.logging_config import get_logger
from app.services.avatar_service import AvatarService
from app.services.crm_client import CRMClient
from app.services.llm_service import LLMService
from app.schemas import AvatarContext, AvatarRequest
from app.utils.debug_log import log_step

logger = get_logger("flow2")
router = APIRouter()


# ==========================================
# Schemas
# ==========================================


class Flow2Request(BaseModel):
    session_id: str = Field(min_length=1)
    # New context from the CRM BullMQ job:
    account_id: str | None = None
    customer_type: str | None = None
    transaction: dict[str, Any]
    recent_transactions: list[dict[str, Any]] = Field(default_factory=list)
    aggregated_sectors: list[dict[str, Any]] = Field(default_factory=list)
    # All products from the CRM catalog (to let the LLM decide)
    all_products: list[dict[str, Any]] = Field(default_factory=list)
    # Legacy field kept for backwards compatibility with old callers (e.g.
    # direct calls from the frontend) — unused in the new pipeline.
    user_token: str | None = None


class Flow2Response(BaseModel):
    session_id: str
    product_id: str
    product_name: str | None = None
    product_description: str | None = None
    product_content: str | None = None
    product_condition: str | None = None
    product_attributes: Any | None = None
    script: str
    cta: str
    latency_ms: int


# ==========================================
# System Prompt (NBA Agent)
# ==========================================

NBA_SYSTEM_PROMPT = """You are a Shinhan Bank Cross-sell Advisor (Next Best Action).

You will receive:
  - The customer's current transaction
  - Recent transactions (aggregated + detail)
  - Customer type (e.g. INDIVIDUAL, CORPORATE, SME)
  - A shortlist of candidate products retrieved from our catalog

Task: Pick the single best product from the candidates that complements the
customer's transaction and segment, then write a concise cross-sell script.

Rules:
- You MUST pick one product_id from the candidate list (use the candidate's
  "id" field — NOT the product code or name). Do not invent product ids.
- Script MUST be exactly 2 short sentences. STRICTLY under 30 words total.
  Be concise and punchy.
- cta_action is a short button label (<=4 words) for the call to action.

Return JSON with exactly 3 keys:
{
  "product_id": "string (id of the chosen candidate)",
  "script": "string (MAXIMUM 2 short sentences, under 30 words total)",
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
        avatar_service: AvatarService | None = None,
        crm_client: CRMClient | None = None,
    ) -> None:
        self._llm_service = llm_service or LLMService()
        self._avatar_service = avatar_service or AvatarService()
        self._crm_client = crm_client or CRMClient()

    async def recommend(self, request: Flow2Request) -> Flow2Response:
        start_time = time.time()

        # [LOG 1/3] What was sent to Flow 2
        log_step(
            logger,
            "flow2.request",
            "input",
            request.model_dump(),
        )

        try:
            # Step 1: Use all products sent from CRM as candidates
            candidates = request.all_products

            # [LOG 2/3] Candidates received from CRM
            log_step(
                logger,
                "flow2.candidates",
                "input",
                {
                    "count": len(candidates),
                    "candidates_summary": [
                        {
                            "id": c.get("id"),
                            "productCode": c.get("productCode"),
                            "name": c.get("name"),
                            "category": c.get("category"),
                        }
                        for c in candidates
                    ],
                },
            )

            if not candidates:
                # Graceful degradation: no catalog available.
                return Flow2Response(
                    session_id=request.session_id,
                    product_id="",
                    script=(
                        "We don't have a matching product right now, "
                        "but our advisor will follow up soon."
                    ),
                    cta="Explore products",
                    latency_ms=int((time.time() - start_time) * 1000),
                )

            # Step 3: NBA agent — pick a product + draft a short script
            user_prompt = self._build_nba_prompt(request, candidates)
            nba_result = await self._llm_service.invoke_json_with_retry(
                system_prompt=NBA_SYSTEM_PROMPT,
                user_prompt=user_prompt,
                output_model=self._create_nba_output_model(),
                run_name="flow2_nba_agent",
                metadata={
                    "session_id": request.session_id,
                    "account_id": request.account_id,
                    "customer_type": request.customer_type,
                    "candidate_count": len(candidates),
                },
            )

            product_id = nba_result.product_id
            raw_script = nba_result.script
            cta_action = nba_result.cta_action

            # Defensive: make sure the product_id is one we offered.
            valid_ids = {c.get("id") for c in candidates if c.get("id")}
            if product_id not in valid_ids and candidates:
                fallback = candidates[0].get("id", "")
                logger.warning(
                    "NBA returned unknown product_id=%s — falling back to %s",
                    product_id,
                    fallback,
                )
                product_id = fallback

            # Step 4: Avatar polish
            avatar_request = AvatarRequest(
                script_text=raw_script,
                context=AvatarContext(product_id=product_id),
            )
            polished = await self._avatar_service.generate_avatar_payload(avatar_request)

            latency_ms = int((time.time() - start_time) * 1000)

            # Resolve the chosen product's human-readable fields so the log
            # is useful at a glance (not just an opaque id).
            chosen = next(
                (c for c in candidates if c.get("id") == product_id),
                None,
            )

            response = Flow2Response(
                session_id=request.session_id,
                product_id=product_id,
                product_name=chosen.get("name") if chosen else None,
                product_description=chosen.get("description") if chosen else None,
                product_content=chosen.get("content") if chosen else None,
                product_condition=chosen.get("condition") if chosen else None,
                product_attributes=chosen.get("attributes") if chosen else None,
                script=polished.polished_script,
                cta=cta_action,
                latency_ms=latency_ms,
            )

            # [LOG 3/3] What product Flow 2 recommended
            log_step(
                logger,
                "flow2.recommendation",
                "output",
                {
                    "product_id": product_id,
                    "product_name": response.product_name,
                    "product_code": chosen.get("productCode") if chosen else None,
                    "product_description": response.product_description,
                    "product_content": response.product_content,
                    "product_condition": response.product_condition,
                    "product_attributes": response.product_attributes,
                    "category": chosen.get("category") if chosen else None,
                    "script": response.script,
                    "cta": response.cta,
                    "latency_ms": response.latency_ms,
                },
            )

            return response

        except Exception as exc:
            latency_ms = int((time.time() - start_time) * 1000)
            logger.error(
                "Flow 2 failed: session=%s latency=%dms error=%r",
                request.session_id,
                latency_ms,
                exc,
                exc_info=True,
            )
            raise

    # ----- helpers -------------------------------------------------------



    @staticmethod
    def _build_nba_prompt(
        request: Flow2Request, candidates: list[dict[str, Any]]
    ) -> str:
        def _candidate_line(c: dict[str, Any]) -> str:
            desc = (c.get("description") or c.get("content") or "").strip()
            if len(desc) > 200:
                desc = desc[:200] + "…"
            return (
                f"- id={c.get('id')} | code={c.get('productCode')} "
                f"| category={c.get('category')} | name={c.get('name')}"
                + (f" | desc={desc}" if desc else "")
            )

        candidates_block = "\n".join(_candidate_line(c) for c in candidates)

        recent_block = (
            "\n".join(
                f"- {t.get('merchantName') or t.get('merchantCategory') or t.get('description') or 'tx'}"
                f" amount={t.get('amount')}"
                for t in (request.recent_transactions or [])[:5]
            )
            or "(none)"
        )

        sector_block = (
            "\n".join(
                f"- {s.get('sector')}: total={s.get('totalAmount')} count={s.get('transactionCount')}"
                for s in (request.aggregated_sectors or [])[:5]
            )
            or "(none)"
        )

        return (
            f"Customer type: {request.customer_type or 'UNKNOWN'}\n"
            f"Current transaction: {request.transaction}\n\n"
            f"Recent transactions:\n{recent_block}\n\n"
            f"Spend by sector:\n{sector_block}\n\n"
            f"Candidate products (choose exactly one by `id`):\n"
            f"{candidates_block}\n\n"
            "Return the JSON object described in the system prompt."
        )

    @staticmethod
    def _create_nba_output_model() -> type[BaseModel]:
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
    """Flow 2: Product Recommendation with CRM product search + NBA + Avatar."""
    try:
        return await flow2_service.recommend(request)
    except Exception as exc:
        logger.error("Flow 2 error: %s", exc, exc_info=True)
        raise HTTPException(status_code=500, detail="Flow 2 failed") from exc
