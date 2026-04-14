"""
TTS Adapter Service
Adapts Alibaba Cloud DashScope CosyVoice TTS to internal contract.

Internal Contract:
  POST /api/synthesize
  {"text": "Hello world"}
  
  Response:
  {"audio_url": "https://...", "duration_ms": 3200}
"""

import os
import uuid
import time
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv

# Load environment variables from .env file
env_path = Path(__file__).parent / ".env"
if env_path.exists():
    load_dotenv(dotenv_path=env_path)
    print(f"✅ Loaded environment variables from: {env_path}")
else:
    print("⚠️  No .env file found, using system environment variables")

import dashscope
from dashscope.audio.tts_v2 import SpeechSynthesizer
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(title="TTS Adapter Service", version="2.0.0")


# Configuration
# API keys for Singapore region (use different URL for Beijing)
dashscope.api_key = os.getenv("DASHSCOPE_API_KEY", "")
DASHSCOPE_WEBSOCKET_URL = os.getenv(
    "DASHSCOPE_WEBSOCKET_URL",
    "wss://dashscope-intl.aliyuncs.com/api-ws/v1/inference"
)

# Model and Voice Configuration
# cosyvoice-v3-flash: Fast, good quality (recommended)
# cosyvoice-v3-plus: Higher quality, slightly slower
# cosyvoice-v2: Previous generation
TTS_MODEL = os.getenv("TTS_MODEL", "cosyvoice-v3-flash")

# Voice options (must match model):
# cosyvoice-v3-flash/v3-plus: longanyang, longxiaochun, etc.
# cosyvoice-v2: longxiaochun_v2, etc.
TTS_VOICE = os.getenv("TTS_VOICE", "longanyang")

STORAGE_BASE_PATH = os.getenv(
    "STORAGE_BASE_PATH",
    str(Path(__file__).parent.parent / "storage" / "audio")
)
STORAGE_BASE_URL = os.getenv(
    "STORAGE_BASE_URL",
    "file:///D:/Project/Hackathon/Qwen-AI-Build-Day/storage/audio/"
)


class SynthesizeRequest(BaseModel):
    text: str = Field(min_length=1, max_length=5000)


class SynthesizeResponse(BaseModel):
    audio_url: str
    duration_ms: int


@app.post("/api/synthesize", response_model=SynthesizeResponse)
async def synthesize_tts(request: SynthesizeRequest):
    """
    Synthesize text to speech using Alibaba Cloud CosyVoice TTS.
    
    Uses WebSocket via official DashScope SDK for real-time synthesis.
    Returns JSON with audio URL and duration instead of binary audio.
    """
    if not dashscope.api_key:
        raise HTTPException(
            status_code=500,
            detail="DASHSCOPE_API_KEY not configured"
        )
    
    try:
        # Set WebSocket URL for Singapore region
        dashscope.base_websocket_api_url = DASHSCOPE_WEBSOCKET_URL
        
        # Call CosyVoice TTS via official SDK
        audio_bytes, duration_ms, request_id, first_packet_delay = await _synthesize_with_cosyvoice(
            text=request.text,
            model=TTS_MODEL,
            voice=TTS_VOICE
        )
        
        # Save audio to storage
        audio_url = await _save_audio(audio_bytes)
        
        return SynthesizeResponse(
            audio_url=audio_url,
            duration_ms=duration_ms
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"TTS synthesis failed: {str(e)}"
        )


async def _synthesize_with_cosyvoice(
    text: str,
    model: str,
    voice: str
) -> tuple[bytes, int, str, float]:
    """
    Synthesize speech using CosyVoice SDK.
    
    Returns:
        tuple: (audio_bytes, duration_ms, request_id, first_packet_delay_ms)
    """
    try:
        # Instantiate SpeechSynthesizer
        synthesizer = SpeechSynthesizer(model=model, voice=voice)
        
        # Send text and get binary audio
        # This is synchronous in the SDK, so we'll run it in a thread
        import asyncio
        loop = asyncio.get_event_loop()
        audio_bytes = await loop.run_in_executor(
            None,
            lambda: synthesizer.call(text)
        )
        
        # Get metrics
        request_id = synthesizer.get_last_request_id()
        first_packet_delay = synthesizer.get_first_package_delay()
        
        # Estimate duration: ~150 bytes per ms for MP3
        # More accurate: audio length from metadata if available
        duration_ms = int(len(audio_bytes) / 150)
        
        return audio_bytes, duration_ms, request_id, first_packet_delay
        
    except Exception as e:
        raise Exception(f"CosyVoice synthesis failed: {str(e)}")


async def _save_audio(audio_bytes: bytes) -> str:
    """
    Save audio bytes to local storage and return URL.
    """
    # Generate unique filename
    filename = f"tts_{uuid.uuid4().hex[:12]}.mp3"
    file_path = Path(STORAGE_BASE_PATH) / filename
    
    # Ensure directory exists
    file_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Save file
    file_path.write_bytes(audio_bytes)
    
    # Build URL
    if STORAGE_BASE_URL.startswith("file:///"):
        # Local file URL
        return f"{STORAGE_BASE_URL}{filename}"
    else:
        # Remote storage URL
        return f"{STORAGE_BASE_URL}/{filename}"


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "api_key_configured": bool(dashscope.api_key),
        "model": TTS_MODEL,
        "voice": TTS_VOICE,
        "websocket_url": DASHSCOPE_WEBSOCKET_URL,
        "storage_path": STORAGE_BASE_PATH,
        "storage_url": STORAGE_BASE_URL
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
