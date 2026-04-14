import json

import pytest
from pydantic import BaseModel

from app.services.llm_service import LLMService


class DummyOutput(BaseModel):
    polished_script: str


@pytest.mark.asyncio
async def test_invoke_json_with_retry_success_on_first_try(
    monkeypatch: pytest.MonkeyPatch,
):
    service = LLMService.__new__(LLMService)

    async def fake_invoke_json(**_kwargs):
        return DummyOutput(polished_script="Hello from avatar.")

    monkeypatch.setattr(service, "invoke_json", fake_invoke_json)

    result = await service.invoke_json_with_retry(
        system_prompt="sys",
        user_prompt="user",
        output_model=DummyOutput,
        run_name="polish_script_call",
        metadata={},
    )

    assert result.polished_script == "Hello from avatar."


@pytest.mark.asyncio
async def test_invoke_json_with_retry_after_parse_error(
    monkeypatch: pytest.MonkeyPatch,
):
    service = LLMService.__new__(LLMService)
    call_count = 0

    async def fake_invoke_json(**_kwargs):
        nonlocal call_count
        call_count += 1
        if call_count == 1:
            raise json.JSONDecodeError("bad json", doc="", pos=0)
        return DummyOutput(polished_script="Retry succeeded.")

    monkeypatch.setattr(service, "invoke_json", fake_invoke_json)

    result = await service.invoke_json_with_retry(
        system_prompt="sys",
        user_prompt="user",
        output_model=DummyOutput,
        run_name="polish_script_call",
        metadata={},
    )

    assert call_count == 2
    assert result.polished_script == "Retry succeeded."
