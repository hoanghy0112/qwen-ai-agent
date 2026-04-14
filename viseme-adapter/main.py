"""
Viseme Adapter Service
Adpts Avatar SDK viseme generation to internal contract.

Internal Contract:
  POST /api/visemes
  {"text": "Hello world"}
  
  Response:
  {"timestamps": [0.0, 100.0, 250.0], "mouth_shapes": ["A", "E", "I"]}
"""

import os
import re
from typing import Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(title="Viseme Adapter Service", version="1.0.0")


# Configuration
AVATAR_SDK_API_KEY = os.getenv("AVATAR_SDK_API_KEY", "")
AVATAR_SDK_URL = os.getenv(
    "AVATAR_SDK_URL",
    "http://localhost:9000/api/generate-visemes"
)


class VisemeRequest(BaseModel):
    text: str = Field(min_length=1, max_length=5000)


class VisemeResponse(BaseModel):
    timestamps: list[float]
    mouth_shapes: list[str]


@app.post("/api/visemes", response_model=VisemeResponse)
async def generate_visemes(request: VisemeRequest):
    """
    Generate viseme data from text using Avatar SDK or rule-based fallback.
    
    Returns timing and mouth shape data for avatar animation.
    """
    try:
        # Try Avatar SDK if configured
        if AVATAR_SDK_API_KEY and not AVATAR_SDK_URL.startswith("http://localhost:9000"):
            return await _call_avatar_sdk(request.text)
        else:
            # Fallback: Generate rule-based visemes
            return _generate_rule_based_visemes(request.text)
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Viseme generation failed: {str(e)}"
        )


async def _call_avatar_sdk(text: str) -> VisemeResponse:
    """
    Call Avatar SDK API to generate visemes.
    """
    import httpx
    
    headers = {
        "Authorization": f"Bearer {AVATAR_SDK_API_KEY}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "text": text,
        "language": "en"  # Change to "vi" for Vietnamese
    }
    
    async with httpx.AsyncClient(timeout=15.0) as client:
        response = await client.post(
            AVATAR_SDK_URL,
            headers=headers,
            json=payload
        )
        response.raise_for_status()
        
        data = response.json()
        
        return VisemeResponse(
            timestamps=data.get("timestamps", []),
            mouth_shapes=data.get("mouth_shapes", [])
        )


def _generate_rule_based_visemes(text: str) -> VisemeResponse:
    """
    Generate approximate visemes using rule-based phoneme mapping.
    
    This is a fallback when Avatar SDK is not available.
    Maps English phonemes to mouth shapes based on simple rules.
    """
    # Simplified mouth shape mappings
    # Based on common viseme groupings
    PHONEME_TO_MOUTH = {
        'a': 'A', 'e': 'E', 'i': 'I', 'o': 'O', 'u': 'U',
        'b': 'M', 'p': 'M', 'm': 'M',  # Bilabial
        'f': 'F', 'v': 'F',  # Labiodental
        't': 'S', 'd': 'S', 's': 'S', 'z': 'S',  # Alveolar
        'k': 'K', 'g': 'K', 'ng': 'K',  # Velar
        'w': 'W', 'r': 'R', 'l': 'L',
        'y': 'Y', 'h': 'H',
    }
    
    # Clean and normalize text
    text = text.lower()
    text = re.sub(r'[^a-z\s]', '', text)
    words = text.split()
    
    timestamps = []
    mouth_shapes = []
    
    # Estimate timing: ~200ms per word average
    time_ms = 0.0
    
    for word in words:
        # Add viseme for first phoneme of word
        if word and word[0] in PHONEME_TO_MOUTH:
            mouth_shapes.append(PHONEME_TO_MOUTH[word[0]])
            timestamps.append(time_ms)
            time_ms += 150
        
        # Add vowel sounds
        for char in word:
            if char in 'aeiou' and char in PHONEME_TO_MOUTH:
                mouth_shapes.append(PHONEME_TO_MOUTH[char])
                timestamps.append(time_ms)
                time_ms += 100
        
        # Rest position between words
        if len(mouth_shapes) > 0 and mouth_shapes[-1] != '-':
            mouth_shapes.append('-')  # Rest position
            timestamps.append(time_ms)
            time_ms += 50
    
    # Ensure at least one viseme
    if not mouth_shapes:
        mouth_shapes = ['-']
        timestamps = [0.0]
    
    return VisemeResponse(
        timestamps=timestamps,
        mouth_shapes=mouth_shapes
    )


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "sdk_configured": bool(AVATAR_SDK_API_KEY),
        "sdk_url": AVATAR_SDK_URL,
        "fallback_mode": "rule-based"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
