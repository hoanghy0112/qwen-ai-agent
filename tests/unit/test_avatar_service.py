import pytest

from app.schemas import AvatarContext, AvatarRequest, PolishScriptOutput
from app.services.avatar_service import AvatarService


class StubLLM:
    async def invoke_json_with_retry(self, **_kwargs):
        return PolishScriptOutput(polished_script="This is your personalized update.")


class TimeoutTTSMedia:
    async def synthesize_tts(self, *_args, **_kwargs):
        raise TimeoutError("TTS timeout")

    async def generate_visemes(self, *_args, **_kwargs):
        return {"timestamps": [0.0, 100.0], "mouth_shapes": ["A", "E"]}


class TimeoutVisemeMedia:
    async def synthesize_tts(self, *_args, **_kwargs):
        return {"audio_url": "https://cdn.example.com/a.mp3", "duration_ms": 1200}

    async def generate_visemes(self, *_args, **_kwargs):
        raise TimeoutError("viseme timeout")


@pytest.mark.asyncio
async def test_flow4_fallback_when_tts_timeout():
    service = AvatarService(llm_service=StubLLM(), media_client=TimeoutTTSMedia())
    payload = AvatarRequest(
        script_text="hello", context=AvatarContext(product_id="PROD_01")
    )

    result = await service.generate_avatar_payload(payload)

    assert result.audio_url is None
    assert result.duration_ms == 0
    assert result.visemes.timestamps == [0.0, 100.0]


@pytest.mark.asyncio
async def test_flow4_fallback_when_viseme_timeout():
    service = AvatarService(llm_service=StubLLM(), media_client=TimeoutVisemeMedia())
    payload = AvatarRequest(
        script_text="hello", context=AvatarContext(product_id="PROD_02")
    )

    result = await service.generate_avatar_payload(payload)

    assert result.audio_url == "https://cdn.example.com/a.mp3"
    assert result.duration_ms == 1200
    assert result.visemes.timestamps == []
    assert result.visemes.mouth_shapes == []
