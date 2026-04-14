"""
Integration Tests for Complete Flow Pipeline
Uses mock services to test routing and validation without real API calls
"""

from fastapi.testclient import TestClient
from app.main import app
from app.routers.flow1 import get_flow1_service, Flow1AResponse, Flow1BResponse
from app.routers.flow2 import get_flow2_service, Flow2Response
from app.routers.flow3 import get_flow3_service, Flow3Response
from app.routers.faq import get_faq_service
from app.schemas import AvatarResponse, VisemeResponse, FAQResponse

client = TestClient(app)


# ==========================================
# Mock Services
# ==========================================

class MockFlow1Service:
    async def classify_product(self, request):
        return Flow1AResponse(spending_segment="travel_spender", confidence=0.85)
    
    async def classify_investor(self, request):
        return Flow1BResponse(
            investor_segment="active_investor",
            risk_profile="aggressive",
            idle_cash_vnd=50000000,
            confidence=0.95
        )


class MockFlow2Service:
    async def recommend(self, request):
        return Flow2Response(
            session_id=request.session_id,
            product_id="test_product",
            script="Test script",
            cta="Click here",
            audio_url="https://cdn.example.com/audio.mp3",
            duration_ms=2000,
            latency_ms=1500,
        )


class MockFlow3Service:
    async def invest_advisory(self, request):
        return Flow3Response(
            session_id=request.session_id,
            stock_code=request.stock_code,
            action="BUY",
            allocation_vnd=30000000,
            reasoning="Strong signals",
            script="Investment script",
            audio_url="https://cdn.example.com/audio.mp3",
            duration_ms=2000,
            latency_ms=2000,
        )


class MockFAQService:
    async def answer(self, payload):
        return FAQResponse(
            answer="This is a test answer.",
            disclaimer="This is for reference only.",
            confidence="high",
            suggested_next_action="Review details",
        )


class MockAvatarService:
    async def generate_avatar_payload(self, payload):
        return AvatarResponse(
            audio_url="https://cdn.example.com/audio.mp3",
            visemes=VisemeResponse(timestamps=[0.0, 100.0], mouth_shapes=["A", "E"]),
            duration_ms=2000,
            polished_script=payload.script_text,
        )


# ==========================================
# Tests with Mock Services
# ==========================================

def test_flow1a_classify_product():
    """Test Flow 1A returns valid segment."""
    app.dependency_overrides[get_flow1_service] = lambda: MockFlow1Service()
    try:
        response = client.post("/api/flows/classify-product", json={"user_token": "user_001"})
        assert response.status_code == 200
        data = response.json()
        assert data["spending_segment"] == "travel_spender"
        assert data["confidence"] == 0.85
    finally:
        app.dependency_overrides.clear()


def test_flow1b_classify_investor():
    """Test Flow 1B returns valid profile."""
    app.dependency_overrides[get_flow1_service] = lambda: MockFlow1Service()
    try:
        response = client.post("/api/flows/classify-investor", json={"user_token": "user_001"})
        assert response.status_code == 200
        data = response.json()
        assert data["risk_profile"] == "aggressive"
        assert data["investor_segment"] == "active_investor"
    finally:
        app.dependency_overrides.clear()


def test_flow2_recommend():
    """Test Flow 2 returns recommendation with all fields."""
    app.dependency_overrides[get_flow2_service] = lambda: MockFlow2Service()
    try:
        response = client.post(
            "/api/flows/recommend",
            json={
                "session_id": "sess_001",
                "user_token": "user_001",
                "transaction": {"amount": 5000000, "mcc": "Airlines"}
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert data["product_id"] == "test_product"
        assert data["script"] == "Test script"
        assert data["audio_url"] == "https://cdn.example.com/audio.mp3"
        assert data["latency_ms"] == 1500
    finally:
        app.dependency_overrides.clear()


def test_flow3_invest():
    """Test Flow 3 returns investment decision."""
    app.dependency_overrides[get_flow3_service] = lambda: MockFlow3Service()
    try:
        response = client.post(
            "/api/flows/invest",
            json={
                "session_id": "sess_001",
                "user_token": "user_001",
                "stock_code": "HPG",
                "investment_amount": 50000000
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert data["action"] == "BUY"
        assert data["allocation_vnd"] == 30000000
        assert data["stock_code"] == "HPG"
    finally:
        app.dependency_overrides.clear()


def test_faq_chat():
    """Test FAQ returns valid response."""
    app.dependency_overrides[get_faq_service] = lambda: MockFAQService()
    try:
        response = client.post(
            "/api/chat",
            json={
                "session_id": "sess_001",
                "question": "What is this?",
                "context": {"flow_type": "recommend"}
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert data["confidence"] == "high"
        assert "test answer" in data["answer"]
    finally:
        app.dependency_overrides.clear()


def test_health_check():
    """Test health endpoint."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert len(data["services"]) == 5


def test_validation_errors():
    """Test that validation errors return 400/422."""
    # Test Flow 2 missing fields
    response = client.post("/api/flows/recommend", json={"session_id": "sess_001"})
    assert response.status_code in [400, 422]
    
    # Test Flow 3 invalid amount
    response = client.post(
        "/api/flows/invest",
        json={
            "session_id": "sess_001",
            "user_token": "user_001",
            "stock_code": "HPG",
            "investment_amount": -1000
        }
    )
    assert response.status_code in [400, 422]
