from functools import lru_cache

from fastapi import APIRouter, Depends, HTTPException

from app.logging_config import get_logger
from app.schemas import FAQRequest, FAQResponse
from app.services.faq_service import FAQService
from app.utils.rate_limiter import faq_rate_limiter

router = APIRouter()
logger = get_logger("faq_router")


@lru_cache(maxsize=1)
def get_faq_service() -> FAQService:
    return FAQService()


@router.post("/api/chat", response_model=FAQResponse)
async def chat(
    payload: FAQRequest, faq_service: FAQService = Depends(get_faq_service)
) -> FAQResponse:
    # Rate limiting per session
    if not faq_rate_limiter.is_allowed(payload.session_id):
        raise HTTPException(
            status_code=429,
            detail="Rate limit exceeded. Please wait before asking more questions.",
        )

    try:
        return await faq_service.answer(payload)
    except Exception as exc:
        logger.error(
            "FAQ endpoint unexpected error", extra={"extra": {"error": str(exc)}}
        )
        raise HTTPException(status_code=500, detail="Internal server error") from exc
