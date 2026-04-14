"""
Flow 3: Investment Advisory
Integrates Flow 1B (Investor Classifier) + Market Agents + Flow 4 (Avatar)
"""

import time
import asyncio
import logging
from functools import lru_cache

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.logging_config import get_logger
from app.routers.flow1 import Flow1BRequest, Flow1BResponse, Flow1Service
from app.services.llm_service import LLMService
from app.services.avatar_service import AvatarService
from app.schemas import AvatarRequest, AvatarContext

logger = get_logger("flow3")
router = APIRouter()

# ==========================================
# Schemas
# ==========================================


class Flow3Request(BaseModel):
    session_id: str = Field(min_length=1)
    user_token: str = Field(min_length=1)
    stock_code: str = Field(min_length=1, max_length=10)
    investment_amount: int = Field(gt=0)


class Flow3Response(BaseModel):
    session_id: str
    stock_code: str
    action: str
    allocation_vnd: int
    reasoning: str
    script: str
    audio_url: str | None
    duration_ms: int
    latency_ms: int


# ==========================================
# System Prompts
# ==========================================

INVESTMENT_DECISION_PROMPT = """You are a Shinhan Bank Investment Advisor.

Task: Decide whether to BUY, SELL, or HOLD a stock based on risk profile and market analysis.

Allocation rules:
- conservative: max 10% of budget, no aggressive buys
- aggressive: 50-80% if signals are strong
- moderate: 20-50% balanced approach
- NEVER exceed idle cash limit

Return JSON with exactly 5 keys:
{
  "action": "BUY or SELL or HOLD (string)",
  "allocation_vnd": 50000000 (integer, amount to invest),
  "reasoning": "string (brief explanation)",
  "script": "string (max 3 sentences, conversational Vietnamese or English)",
  "confidence": 0.85 (float from 0.0 to 1.0)
}
"""


# ==========================================
# Market Data Agents (Mock for Hackathon)
# ==========================================

async def agent_market_news(stock_code: str) -> dict:
    """Mock Market News Agent - Fetches news and sentiment."""
    logger.info(f"[News Agent] Scraping news for {stock_code}")
    await asyncio.sleep(0.5)  # Simulate API call
    
    return {
        "source": "CafeF, Vietstock",
        "sentiment": "Positive",
        "headline": f"{stock_code} reported strong quarterly results, announcing expansion plans."
    }


async def agent_technical_analysis(stock_code: str) -> dict:
    """Mock Technical Analysis Agent - Analyzes charts and indicators."""
    logger.info(f"[Tech Agent] Analyzing charts for {stock_code}")
    await asyncio.sleep(0.5)  # Simulate API call
    
    return {
        "RSI": 65,
        "MACD": "Bullish crossover",
        "Trend": "Short-term uptrend",
        "support_zone": 28.5,
        "resistance_zone": 32.0
    }


async def agent_fundamental_analysis(stock_code: str) -> dict:
    """Mock Fundamental Analysis Agent - Analyzes financial reports."""
    logger.info(f"[Fundamental Agent] Scanning reports for {stock_code}")
    await asyncio.sleep(0.5)  # Simulate API call
    
    return {
        "PE_ratio": 12.5,
        "ROE": "18%",
        "Debt_to_Equity": 0.4,
        "Health": "Strong financials, low debt"
    }


# ==========================================
# Flow 3 Service
# ==========================================

class Flow3Service:
    def __init__(
        self,
        llm_service: LLMService | None = None,
        flow1_service: Flow1Service | None = None,
        avatar_service: AvatarService | None = None,
    ) -> None:
        self._llm_service = llm_service or LLMService()
        self._flow1_service = flow1_service or Flow1Service()
        self._avatar_service = avatar_service or AvatarService()

    async def invest_advisory(self, request: Flow3Request) -> Flow3Response:
        """
        Execute Flow 3: Investment Advisory
        
        Pipeline:
        1. Call Flow 1B to get investor profile
        2. Run 3 market agents in parallel (News, Technical, Fundamental)
        3. Call Investment Agent (qwen3.6-plus) to generate decision + script
        4. Call Flow 4 to polish script and generate audio/visemes
        5. Return complete response
        """
        start_time = time.time()
        logger.info(
            f"Flow 3 started: session={request.session_id}, "
            f"user={request.user_token}, "
            f"stock={request.stock_code}, "
            f"amount={request.investment_amount}"
        )

        try:
            # Step 1: Call Flow 1B (Investor Classifier)
            flow1b_request = Flow1BRequest(user_token=request.user_token)
            investor_profile = await self._flow1_service.classify_investor(flow1b_request)
            
            risk_profile = investor_profile.risk_profile
            idle_cash = investor_profile.idle_cash_vnd
            
            logger.info(
                f"Flow 1B result: risk={risk_profile}, "
                f"segment={investor_profile.investor_segment}, "
                f"idle_cash={idle_cash} VND"
            )

            # Step 2: Run 3 market agents in parallel
            logger.info(f"Dispatching 3 market data agents in parallel")
            
            news_data, tech_data, fund_data = await asyncio.gather(
                agent_market_news(request.stock_code),
                agent_technical_analysis(request.stock_code),
                agent_fundamental_analysis(request.stock_code),
            )

            logger.info(f"Market data gathered successfully")

            # Step 3: Call Investment Agent (Generate decision + script)
            logger.info(f"Generating investment decision")
            
            user_prompt = (
                f"Risk Profile: {risk_profile} | "
                f"Budget: {request.investment_amount} VND | "
                f"Idle cash: {idle_cash} VND | "
                f"Stock: {request.stock_code} | "
                f"News: {news_data} | "
                f"Technical: {tech_data} | "
                f"Fundamental: {fund_data}"
            )

            invest_decision = await self._llm_service.invoke_json(
                system_prompt=INVESTMENT_DECISION_PROMPT,
                user_prompt=user_prompt,
                output_model=self._create_invest_output_model(),
                run_name="flow3_investment_decision",
                metadata={
                    "session_id": request.session_id,
                    "stock_code": request.stock_code,
                    "risk_profile": risk_profile,
                },
            )

            action = invest_decision.action
            allocation_vnd = invest_decision.allocation_vnd
            reasoning = invest_decision.reasoning
            raw_script = invest_decision.script
            
            logger.info(
                f"Investment decision: action={action}, "
                f"allocation={allocation_vnd} VND"
            )

            # Step 4: Call Flow 4 (Polish script + generate audio/visemes)
            logger.info(f"Calling Flow 4 to polish script and generate media")
            
            avatar_request = AvatarRequest(
                script_text=raw_script,
                context=AvatarContext(product_id=request.stock_code),
            )
            flow4_result = await self._avatar_service.generate_avatar_payload(avatar_request)

            polished_script = flow4_result.polished_script
            audio_url = flow4_result.audio_url
            duration_ms = flow4_result.duration_ms

            # Calculate latency
            latency_ms = int((time.time() - start_time) * 1000)

            logger.info(
                f"Flow 3 completed: session={request.session_id}, "
                f"action={action}, "
                f"latency={latency_ms}ms, "
                f"audio_url={audio_url}"
            )

            return Flow3Response(
                session_id=request.session_id,
                stock_code=request.stock_code,
                action=action,
                allocation_vnd=allocation_vnd,
                reasoning=reasoning,
                script=polished_script,
                audio_url=audio_url,
                duration_ms=duration_ms,
                latency_ms=latency_ms,
            )

        except Exception as e:
            latency_ms = int((time.time() - start_time) * 1000)
            logger.error(
                f"Flow 3 failed: session={request.session_id}, "
                f"latency={latency_ms}ms, "
                f"error={str(e)}",
                exc_info=True,
            )
            raise

    def _create_invest_output_model(self):
        """Create Pydantic model for investment decision output."""
        from pydantic import BaseModel

        class InvestOutput(BaseModel):
            action: str
            allocation_vnd: int
            reasoning: str
            script: str
            confidence: float

        return InvestOutput


# ==========================================
# Service Factory
# ==========================================

@lru_cache(maxsize=1)
def get_flow3_service() -> Flow3Service:
    return Flow3Service()


# ==========================================
# API Endpoint
# ==========================================

@router.post("/api/flows/invest", response_model=Flow3Response)
async def invest_advisory(
    request: Flow3Request,
    flow3_service: Flow3Service = Depends(get_flow3_service),
):
    """Flow 3: Investment Advisory with Avatar integration."""
    try:
        return await flow3_service.invest_advisory(request)
    except Exception as e:
        logger.error(f"Flow 3 error: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Flow 3 failed") from e
