"""
Flow 1: Product & Investor Classifiers
Combined Flow 1A (Product Classifier) and Flow 1B (Investor Classifier)

Fix 3: Request Coalescing — cache asyncio.Future thay vì result.
Khi nhiều request cùng user_token đến đồng thời, chỉ 1 LLM call được tạo,
các request còn lại await cùng Future đó → triệt tiêu duplicate calls.
"""

import asyncio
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

# Fix 3: TTL cache lưu asyncio.Future (request coalescing)
# — Khi request đầu tiên đến: tạo Future, đặt vào cache, chạy LLM, set result vào Future
# — Khi request thứ 2 đến (cùng key, Future chưa done): await cùng Future đó
# — Khi Future done: các request tiếp theo await sẽ nhận result ngay lập tức (cache hit)
# — TTL 5 phút: sau 5 phút cache tự xóa, request mới sẽ tạo LLM call mới
_flow1a_cache: TTLCache = TTLCache(maxsize=1000, ttl=300)  # 5 phút
_flow1b_cache: TTLCache = TTLCache(maxsize=1000, ttl=300)  # 5 phút

# ==========================================
# Schemas
# ==========================================


class Flow1ARequest(BaseModel):
    user_token: str = Field(min_length=1)
    aggregation_data: list[dict] = []


class Flow1AResponse(BaseModel):
    spending_segment: Literal["travel_spender", "tech_buyer", "foodie", "bill_payer", "general"]
    confidence: float = Field(ge=0.0, le=1.0)


class Flow1BRequest(BaseModel):
    user_token: str = Field(min_length=1)
    saving_balance_history: list[dict] = []


class Flow1BResponse(BaseModel):
    investor_segment: Literal["idle_cash_holder", "active_investor", "low_balance"]
    risk_profile: Literal["conservative", "moderate", "aggressive"]
    idle_cash_vnd: int
    confidence: float = Field(ge=0.0, le=1.0)


# ==========================================
# System Prompts
# ==========================================

FLOW1A_SYSTEM_PROMPT = """You are a consumer behavior analysis AI for Shinhan Bank.
Based on transaction sector aggregation data, classify the customer into one group:
[travel_spender, tech_buyer, foodie, bill_payer, general].

YOU MUST RETURN JSON format with exactly 2 keys:
{
  "spending_segment": "string (one of the 5 categories above)",
  "confidence": 0.85 (float from 0.0 to 1.0)
}
"""

FLOW1B_SYSTEM_PROMPT = """You are a Shinhan Bank Wealth Management Director.
Task: Read customer saving account history and classify according to the following rules.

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
        """
        Flow 1A: Classify customer spending behavior.
        
        Fix 3: Request Coalescing — nếu đã có Future đang chạy cho cùng user_token,
        await cùng Future đó thay vì tạo LLM call mới.
        """
        cache_key = request.user_token

        # Check cache: có thể là Future (đang chạy) hoặc đã bị evict (hết TTL)
        if cache_key in _flow1a_cache:
            cached = _flow1a_cache[cache_key]
            if isinstance(cached, asyncio.Future):
                if cached.done():
                    # Future đã hoàn thành — trả result ngay (tương đương cache hit cũ)
                    logger.info(f"Flow 1A cache hit (completed): user={cache_key}")
                    return cached.result()  # raise nếu Future failed
                else:
                    # Future đang chạy — request khác đang gọi LLM, ta chờ nó
                    logger.info(f"Flow 1A coalescing (waiting for in-flight request): user={cache_key}")
                    return await cached

        # Cache miss — tạo Future mới, đặt vào cache TRƯỚC khi gọi LLM
        loop = asyncio.get_running_loop()
        future: asyncio.Future[Flow1AResponse] = loop.create_future()
        _flow1a_cache[cache_key] = future
        user_prompt = f"Transaction sector aggregation: {request.aggregation_data}"

        try:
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

            future.set_result(result)
            return result

        except Exception as e:
            # LLM call thất bại — xóa Future khỏi cache để request tiếp theo retry
            _flow1a_cache.pop(cache_key, None)
            if not future.done():
                future.set_exception(e)
            raise

    async def classify_investor(self, request: Flow1BRequest) -> Flow1BResponse:
        """
        Flow 1B: Classify investor risk profile.
        
        Fix 3: Request Coalescing — tương tự Flow 1A.
        """
        cache_key = request.user_token

        # Check cache: có thể là Future (đang chạy) hoặc đã bị evict
        if cache_key in _flow1b_cache:
            cached = _flow1b_cache[cache_key]
            if isinstance(cached, asyncio.Future):
                if cached.done():
                    logger.info(f"Flow 1B cache hit (completed): user={cache_key}")
                    return cached.result()
                else:
                    logger.info(f"Flow 1B coalescing (waiting for in-flight request): user={cache_key}")
                    return await cached

        # Cache miss — tạo Future, đặt vào cache TRƯỚC khi gọi LLM
        loop = asyncio.get_running_loop()
        future: asyncio.Future[Flow1BResponse] = loop.create_future()
        _flow1b_cache[cache_key] = future
        user_prompt = f"Saving account history: {request.saving_balance_history}"

        try:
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

            future.set_result(result)
            return result

        except Exception as e:
            _flow1b_cache.pop(cache_key, None)
            if not future.done():
                future.set_exception(e)
            raise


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
