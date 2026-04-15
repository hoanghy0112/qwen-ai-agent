"""
Flow 1: Product & Investor Classifiers
Combined Flow 1A (Product Classifier) and Flow 1B (Investor Classifier)
"""

import logging
from typing import Literal
from functools import lru_cache

from cachetools import TTLCache

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.services.llm_service import LLMService
from app.logging_config import get_logger

logger = get_logger("flow1")
router = APIRouter()

# Fix 2: TTL cache cho Flow 1A/1B — tránh LLM call lặp lại cho cùng user_token
_flow1a_cache: TTLCache = TTLCache(maxsize=1000, ttl=300)  # 5 phút
_flow1b_cache: TTLCache = TTLCache(maxsize=1000, ttl=300)  # 5 phút

# ==========================================
# Schemas
# ==========================================


class Flow1ARequest(BaseModel):
    user_token: str = Field(min_length=1)


class Flow1AResponse(BaseModel):
    spending_segment: Literal["travel_spender", "tech_buyer", "foodie", "bill_payer", "general"]
    confidence: float = Field(ge=0.0, le=1.0)


class Flow1BRequest(BaseModel):
    user_token: str = Field(min_length=1)


class Flow1BResponse(BaseModel):
    investor_segment: Literal["idle_cash_holder", "active_investor", "low_balance"]
    risk_profile: Literal["conservative", "moderate", "aggressive"]
    idle_cash_vnd: int
    confidence: float = Field(ge=0.0, le=1.0)


# ==========================================
# System Prompts
# ==========================================

FLOW1A_SYSTEM_PROMPT = """You are a consumer behavior analysis AI for Shinhan Bank.
Based on transaction history, classify the customer into one group:
[travel_spender, tech_buyer, foodie, bill_payer, general].

YOU MUST RETURN JSON format with exactly 2 keys:
{
  "spending_segment": "string (one of the 5 categories above)",
  "confidence": 0.85 (float from 0.0 to 1.0)
}
"""

FLOW1B_SYSTEM_PROMPT = """You are a Shinhan Bank Wealth Management Director.
Task: Read customer asset structure and classify according to the following rules.

[RISK PROFILE CLASSIFICATION]
- "conservative": Savings > 80% of total assets.
- "aggressive": Stocks > 40% of total assets.
- "moderate": Between the two thresholds above.

[INVESTOR SEGMENT CLASSIFICATION]
- "idle_cash_holder": checking_account balance > 20 million VND.
- "active_investor": Total stock portfolio > 100 million VND.
- "low_balance": Total assets < 10 million VND.
(Note: If both apply, prioritize 'active_investor')

YOU MUST RETURN JSON with exactly 4 keys:
{
  "investor_segment": "string (one of the 3 segments above)",
  "risk_profile": "string (one of the 3 profiles above)",
  "idle_cash_vnd": 50000000 (integer, exact amount from checking_account),
  "confidence": 0.85 (float from 0.0 to 1.0)
}
"""


# ==========================================
# Service Factory
# ==========================================

@lru_cache(maxsize=1)
def get_flow1_service() -> "Flow1Service":
    return Flow1Service()


# ==========================================
# Flow Service Class
# ==========================================

class Flow1Service:
    def __init__(self, llm_service: LLMService | None = None) -> None:
        self._llm_service = llm_service or LLMService()

    async def classify_product(self, request: Flow1ARequest) -> Flow1AResponse:
        """Flow 1A: Classify customer spending behavior."""
        cache_key = request.user_token
        if cache_key in _flow1a_cache:
            logger.info(f"Flow 1A cache hit: user={cache_key}")
            return _flow1a_cache[cache_key]

        logger.info(f"Flow 1A: Analyzing transactions for user: {request.user_token}")

        # TODO: Replace with actual database query
        mock_transactions = [
            {"date": "2026-04-10", "amount": 5000000, "mcc": "Airlines", "merchant": "Vietnam Airlines"},
            {"date": "2026-04-05", "amount": 1200000, "mcc": "Hotels", "merchant": "Agoda"}
        ]

        user_prompt = f"Transaction history: {mock_transactions}"

        result = await self._llm_service.invoke_json(
            system_prompt=FLOW1A_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            output_model=Flow1AResponse,
            run_name="flow1a_classify",
            metadata={"user_token": request.user_token},
        )

        # Fallback if confidence is low
        if result.confidence < 0.6:
            logger.warning(f"Flow 1A low confidence ({result.confidence}), falling back to 'general'")
            result.spending_segment = "general"

        _flow1a_cache[cache_key] = result
        return result

    async def classify_investor(self, request: Flow1BRequest) -> Flow1BResponse:
        """Flow 1B: Classify investor risk profile."""
        cache_key = request.user_token
        if cache_key in _flow1b_cache:
            logger.info(f"Flow 1B cache hit: user={cache_key}")
            return _flow1b_cache[cache_key]

        logger.info(f"Flow 1B: Analyzing assets for user: {request.user_token}")

        # TODO: Replace with actual database query
        mock_assets = {
            "checking_account": {"balance_vnd": 50000000},
            "savings_account": {"balance_vnd": 200000000, "term": "6_months"},
            "stock_portfolio": {"total_value_vnd": 300000000, "top_holdings": ["HPG", "FPT"]}
        }

        user_prompt = f"Asset structure: {mock_assets}"

        result = await self._llm_service.invoke_json(
            system_prompt=FLOW1B_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            output_model=Flow1BResponse,
            run_name="flow1b_classify",
            metadata={"user_token": request.user_token},
        )

        # Fallback if confidence is low
        if result.confidence < 0.7:
            logger.warning(f"Flow 1B low confidence ({result.confidence}), falling back to conservative")
            result.risk_profile = "conservative"
            result.investor_segment = "low_balance"

        _flow1b_cache[cache_key] = result
        return result


# ==========================================
# API Endpoints
# ==========================================

@router.post("/api/flows/classify-product", response_model=Flow1AResponse)
async def classify_product(
    request: Flow1ARequest,
    flow1_service: Flow1Service = Depends(get_flow1_service),
):
    """Flow 1A: Classify customer spending behavior."""
    try:
        return await flow1_service.classify_product(request)
    except Exception as e:
        logger.error(f"Flow 1A error: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Flow 1A failed") from e


@router.post("/api/flows/classify-investor", response_model=Flow1BResponse)
async def classify_investor(
    request: Flow1BRequest,
    flow1_service: Flow1Service = Depends(get_flow1_service),
):
    """Flow 1B: Classify investor risk profile."""
    try:
        return await flow1_service.classify_investor(request)
    except Exception as e:
        logger.error(f"Flow 1B error: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Flow 1B failed") from e
