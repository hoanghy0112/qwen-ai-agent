from functools import lru_cache

from fastapi import APIRouter, Depends, HTTPException

from app.logging_config import get_logger
from app.schemas import AvatarRequest, AvatarResponse
from app.services.avatar_service import AvatarService

router = APIRouter()
logger = get_logger("avatar_router")


@lru_cache(maxsize=1)
def get_avatar_service() -> AvatarService:
    return AvatarService()


@router.post("/api/flows/avatar", response_model=AvatarResponse)
async def generate_avatar(
    payload: AvatarRequest,
    avatar_service: AvatarService = Depends(get_avatar_service),
) -> AvatarResponse:
    try:
        return await avatar_service.generate_avatar_payload(payload)
    except Exception as exc:
        logger.error(
            "Avatar endpoint unexpected error", extra={"extra": {"error": str(exc)}}
        )
        raise HTTPException(status_code=500, detail="Internal server error") from exc
