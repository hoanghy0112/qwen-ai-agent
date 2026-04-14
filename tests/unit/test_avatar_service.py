import pytest

from app.schemas import AvatarContext, AvatarRequest, PolishScriptOutput
from app.services.avatar_service import AvatarService


class StubLLM:
    async def invoke_json_with_retry(self, **_kwargs):
        return PolishScriptOutput(polished_script="This is your personalized update.")


class FailingLLM:
    async def invoke_json_with_retry(self, **_kwargs):
        raise RuntimeError("LLM service unavailable")


@pytest.mark.asyncio
async def test_polish_script_success():
    """Test that AvatarService successfully polishes a script via LLM."""
    service = AvatarService(llm_service=StubLLM())
    payload = AvatarRequest(
        script_text="hello world", context=AvatarContext(product_id="PROD_01")
    )

    result = await service.generate_avatar_payload(payload)

    assert result.polished_script == "This is your personalized update."


@pytest.mark.asyncio
async def test_polish_script_llm_failure_fallback():
    """Test that AvatarService falls back to sanitize when LLM fails."""
    service = AvatarService(llm_service=FailingLLM())
    payload = AvatarRequest(
        script_text="hello world", context=AvatarContext(product_id="PROD_02")
    )

    result = await service.generate_avatar_payload(payload)

    # Should fallback to sanitized input
    assert result.polished_script is not None
    assert len(result.polished_script) > 0
