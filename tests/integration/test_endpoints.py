from fastapi.testclient import TestClient

from app.main import app
from app.routers.avatar import get_avatar_service
from app.routers.faq import get_faq_service
from app.schemas import AvatarResponse, FAQResponse, VisemeResponse


class AvatarHappyService:
    async def generate_avatar_payload(self, _payload):
        return AvatarResponse(
            audio_url="https://cdn.example.com/audio.mp3",
            duration_ms=2200,
            visemes=VisemeResponse(timestamps=[0.0, 100.0], mouth_shapes=["A", "E"]),
            polished_script="This is your polished script text.",
        )


class AvatarDegradedService:
    async def generate_avatar_payload(self, _payload):
        return AvatarResponse(
            audio_url=None,
            duration_ms=0,
            visemes=VisemeResponse(timestamps=[0.0], mouth_shapes=["A"]),
            polished_script="Fallback sanitized script.",
        )


class FAQHappyService:
    async def answer(self, _payload):
        return FAQResponse(
            answer="Based on your context, this option reduces immediate downside risk.",
            disclaimer="This information is for reference only and not personalized financial advice.",
            confidence="high",
            suggested_next_action="Review allocation details in your portfolio screen.",
        )


class FAQFallbackService:
    async def answer(self, _payload):
        return FAQResponse(
            answer="I do not have enough information to answer accurately right now. Could you clarify what you want to know?",
            disclaimer="This information is for reference only and is not personalized financial advice.",
            confidence="low",
        )


def setup_function() -> None:
    app.dependency_overrides.clear()


def test_post_avatar_happy_path():
    app.dependency_overrides[get_avatar_service] = lambda: AvatarHappyService()
    client = TestClient(app)

    response = client.post(
        "/api/flows/avatar",
        json={
            "script_text": "The market is volatile today.",
            "context": {"product_id": "INS_TRAVEL_01"},
        },
    )

    assert response.status_code == 200
    assert response.json()["audio_url"] == "https://cdn.example.com/audio.mp3"


def test_post_avatar_degraded_path_audio_null():
    app.dependency_overrides[get_avatar_service] = lambda: AvatarDegradedService()
    client = TestClient(app)

    response = client.post(
        "/api/flows/avatar",
        json={
            "script_text": "Please review your recommendation.",
            "context": {"product_id": "PROD_01"},
        },
    )

    assert response.status_code == 200
    assert response.json()["audio_url"] is None


def test_post_chat_happy_path():
    app.dependency_overrides[get_faq_service] = lambda: FAQHappyService()
    client = TestClient(app)

    response = client.post(
        "/api/chat",
        json={
            "session_id": "sess-123",
            "question": "Why did you suggest this product?",
            "context": {"flow_type": "recommend", "product_id": "INS_TRAVEL_01"},
        },
    )

    assert response.status_code == 200
    assert response.json()["confidence"] == "high"


def test_post_chat_low_confidence_fallback_path():
    app.dependency_overrides[get_faq_service] = lambda: FAQFallbackService()
    client = TestClient(app)

    response = client.post(
        "/api/chat",
        json={
            "session_id": "sess-456",
            "question": "Can you guarantee profit?",
            "context": {"flow_type": "invest"},
        },
    )

    assert response.status_code == 200
    assert response.json()["confidence"] == "low"
