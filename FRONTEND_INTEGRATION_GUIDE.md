# Shinhan AI Advisor - Frontend Integration Guide

## Quick Start

**Base URL**: `http://localhost:7999`  
**API Documentation (Swagger UI)**: `http://localhost:7999/docs`  
**Content-Type**: `application/json` (all endpoints)

---

## Available Endpoints

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/health` | GET | Check if API is running |
| `/api/flows/classify-product` | POST | Flow 1A: Classify customer spending behavior |
| `/api/flows/classify-investor` | POST | Flow 1B: Classify investor risk profile |
| `/api/flows/recommend` | POST | Flow 2: Product recommendation with polished script |
| `/api/flows/invest` | POST | Flow 3: Investment advisory with polished script |
| `/api/flows/avatar` | POST | Flow 4: Polish script text (no audio generation) |
| `/api/chat` | POST | FAQ: Ask follow-up questions |

---

## 1. Health Check

**Endpoint**: `GET /health`

**Purpose**: Verify the API is running and all services are operational.

**Response** (200 OK):
```json
{
  "status": "ok",
  "services": ["flow1", "flow2", "flow3", "flow4", "faq"],
  "message": "All services operational"
}
```

**Frontend Usage**: Call this on app startup to confirm backend is ready.

---

## 2. Flow 1A - Product Classification

**Endpoint**: `POST /api/flows/classify-product`

**Purpose**: Analyze customer transaction history to classify spending behavior.

**Request**:
```json
{
  "user_token": "user_12345"
}
```

**Response** (200 OK):
```json
{
  "spending_segment": "travel_spender",
  "confidence": 0.85
}
```

**Possible `spending_segment` values**:
- `travel_spender`
- `tech_buyer`
- `foodie`
- `bill_payer`
- `general`

**Frontend Usage**: Use this to display customer segmentation badges or filter personalized offers.

---

## 3. Flow 1B - Investor Classification

**Endpoint**: `POST /api/flows/classify-investor`

**Purpose**: Analyze customer asset structure to classify investor risk profile.

**Request**:
```json
{
  "user_token": "user_12345"
}
```

**Response** (200 OK):
```json
{
  "investor_segment": "idle_cash_holder",
  "risk_profile": "moderate",
  "idle_cash_vnd": 50000000,
  "confidence": 0.92
}
```

**Possible `investor_segment` values**:
- `idle_cash_holder`
- `active_investor`
- `low_balance`

**Possible `risk_profile` values**:
- `conservative`
- `moderate`
- `aggressive`

**Frontend Usage**: Use this to determine investment product recommendations and risk warnings.

---

## 4. Flow 2 - Product Recommendation

**Endpoint**: `POST /api/flows/recommend`

**Purpose**: Generate Next Best Action (NBA) product recommendation with polished script.

**Request**:
```json
{
  "session_id": "session_abc123",
  "user_token": "user_12345",
  "transaction": {
    "amount": 5000000,
    "merchant": "Vietnam Airlines",
    "category": "travel"
  }
}
```

**Response** (200 OK):
```json
{
  "session_id": "session_abc123",
  "product_id": "travel_insurance_premium",
  "script": "We noticed you frequently book flights. Our travel insurance covers medical emergencies and trip cancellations starting from just 150,000 VND. Would you like to learn more?",
  "cta": "Learn More",
  "latency_ms": 3200
}
```

**Response Fields Explained**:
| Field | Type | Description |
|-------|------|-------------|
| `session_id` | string | Echo back of your session ID |
| `product_id` | string | Recommended product identifier |
| `script` | string | Polished text to display (max 3 sentences) |
| `cta` | string | Call-to-action button text |
| `latency_ms` | integer | Total processing time |

**Frontend Integration Steps**:
1. Send request with user's transaction data
2. Display `script` text in chat/dialogue UI
3. Show CTA button with text from `cta` field
4. **(FE Responsibility)**: Use `script` text to generate audio via your TTS service
5. **(FE Responsibility)**: Generate viseme/lip-sync data for avatar animation

---

## 5. Flow 3 - Investment Advisory

**Endpoint**: `POST /api/flows/invest`

**Purpose**: Generate investment advice with polished script.

**Request**:
```json
{
  "session_id": "session_xyz789",
  "user_token": "user_12345",
  "stock_code": "HPG",
  "investment_amount": 50000000
}
```

**Response** (200 OK):
```json
{
  "session_id": "session_xyz789",
  "stock_code": "HPG",
  "action": "BUY",
  "allocation_vnd": 30000000,
  "reasoning": "Strong quarterly results and positive market sentiment support a moderate buy position.",
  "script": "Based on your moderate risk profile, I recommend investing 30 million VND in HPG. The stock shows strong fundamentals and an upward trend. Would you like to proceed with this allocation?",
  "latency_ms": 4100
}
```

**Response Fields Explained**:
| Field | Type | Description |
|-------|------|-------------|
| `session_id` | string | Echo back of your session ID |
| `stock_code` | string | Stock ticker symbol |
| `action` | string | BUY, SELL, or HOLD |
| `allocation_vnd` | integer | Recommended investment amount (VND) |
| `reasoning` | string | Detailed explanation of the decision |
| `script` | string | Conversational text to display |
| `latency_ms` | integer | Total processing time |

**Frontend Integration Steps**:
1. Display `action` as a badge (BUY=green, SELL=red, HOLD=yellow)
2. Show `allocation_vnd` formatted as currency
3. Display `reasoning` in expandable details section
4. **(FE Responsibility)**: Use `script` text to generate audio via your TTS service
5. **(FE Responsibility)**: Generate viseme/lip-sync data for avatar animation

---

## 6. Flow 4 - Avatar Script Polishing

**Endpoint**: `POST /api/flows/avatar`

**Purpose**: Polish and sanitize script text (max 3 sentences, PII removal, conversational tone).

**Request**:
```json
{
  "script_text": "Hello, I'm your AI advisor. How can I help you today?",
  "context": {
    "product_id": "travel_insurance"
  }
}
```

**Response** (200 OK):
```json
{
  "polished_script": "Hello! I'm your AI advisor. How can I help you today?"
}
```

**Response Fields Explained**:
| Field | Type | Description |
|-------|------|-------------|
| `polished_script` | string | LLM-polished version of input text |

**Frontend Usage**: 
- Use this endpoint to get polished script text
- **(FE Responsibility)**: Generate audio from `polished_script` using your TTS service
- **(FE Responsibility)**: Generate viseme/lip-sync data for avatar animation

**Note**: Flow 2 and Flow 3 already call Flow 4 internally and return the `script` field. You typically don't need to call this endpoint directly unless you want to polish custom scripts.

---

## 7. FAQ Chat

**Endpoint**: `POST /api/chat`

**Purpose**: Answer follow-up questions with context awareness.

**Request**:
```json
{
  "session_id": "session_abc123",
  "question": "What does travel insurance cover?",
  "context": {
    "flow_type": "recommend",
    "last_script": "We noticed you frequently book flights. Our travel insurance covers medical emergencies...",
    "product_id": "travel_insurance_premium"
  }
}
```

**Response** (200 OK):
```json
{
  "answer": "Travel insurance covers medical emergencies, trip cancellations, lost luggage, and flight delays. Coverage starts from 150,000 VND per trip.",
  "disclaimer": "This is AI-generated advice. Please consult with a human advisor for detailed policy information.",
  "confidence": "high",
  "suggested_next_action": "View Policy Details"
}
```

**Response Fields Explained**:
| Field | Type | Description |
|-------|------|-------------|
| `answer` | string | AI-generated answer text |
| `disclaimer` | string | Mandatory disclaimer text |
| `confidence` | string | `high`, `medium`, or `low` |
| `suggested_next_action` | string/null | Suggested button text |

**Frontend Integration Steps**:
1. Display answer in chat bubble
2. Show disclaimer in smaller/gray text below
3. Use `confidence` to color-code answer (high=green, low=orange)
4. Show suggested next action button if not null

**Rate Limiting**: Maximum 20 requests per minute per `session_id`. Returns HTTP 429 if exceeded.

---

## Error Handling

All endpoints return structured error responses:

**Validation Error** (400 Bad Request):
```json
{
  "detail": [
    {
      "loc": ["body", "user_token"],
      "msg": "field required",
      "type": "value_error.missing"
    }
  ]
}
```

**Server Error** (500 Internal Server Error):
```json
{
  "detail": "Flow 2 failed"
}
```

**Rate Limit Error** (429 Too Many Requests - FAQ only):
```json
{
  "detail": "Rate limit exceeded. Please wait before asking more questions."
}
```

**Frontend Error Handling**:
```javascript
try {
  const response = await fetch('http://localhost:7999/api/flows/recommend', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(requestBody)
  });
  
  if (!response.ok) {
    const error = await response.json();
    console.error('API Error:', error.detail);
    // Show error message to user
    return;
  }
  
  const data = await response.json();
  // Process successful response
} catch (err) {
  console.error('Network Error:', err);
  // Show network error message
}
```

---

## Example: Complete Frontend Flow

### Scenario: User makes a transaction → Get recommendation → Display + generate audio

```javascript
// Step 1: Call Flow 2 (Product Recommendation)
const response = await fetch('http://localhost:7999/api/flows/recommend', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
  },
  body: JSON.stringify({
    session_id: 'session_001',
    user_token: 'user_12345',
    transaction: {
      amount: 5000000,
      merchant: 'Vietnam Airlines',
      category: 'travel'
    }
  })
});

const data = await response.json();

// Step 2: Display script text
document.getElementById('advisor-text').textContent = data.script;

// Step 3: Setup CTA button
document.getElementById('cta-button').textContent = data.cta;

// Step 4: (FE Responsibility) Generate audio from script text
// Use your TTS service with data.script
// generateAudio(data.script);

// Step 5: (FE Responsibility) Generate visemes for avatar
// generateVisemes(data.script);

// Step 6: Log latency
console.log(`Response latency: ${data.latency_ms}ms`);
```

---

## Frontend Audio & Viseme Generation

**Important**: The backend no longer generates audio or viseme data. The frontend is responsible for:

1. **TTS (Text-to-Speech)**: Convert `script` text to audio
   - Use Web Speech API, cloud TTS services, or custom TTS models
   - Audio format: MP3, WAV, or OGG
   - Handle audio playback and progress tracking

2. **Viseme Generation**: Create lip-sync data for avatar animation
   - Use viseme SDK or rule-based phoneme mapping
   - Generate timestamps and mouth shape codes
   - Sync viseme timeline with audio playback

**Suggested FE Architecture**:
```
API Response (script text)
    ↓
FE TTS Service → Audio URL
    ↓
FE Viseme Service → Timestamps + mouth shapes
    ↓
FE Avatar Component → Play audio + animate lips
```

---

## Testing Checklist for Frontend

- [ ] Health check returns `status: "ok"`
- [ ] Flow 1A returns valid spending segment
- [ ] Flow 1B returns valid investor profile
- [ ] Flow 2 returns product recommendation with `script` text (no `audio_url`)
- [ ] Flow 3 returns investment advice with `action`, `allocation_vnd`, and `script`
- [ ] Flow 4 returns `polished_script` only (no audio/visemes)
- [ ] FAQ returns answer with disclaimer
- [ ] Error handling works (invalid input returns 400)
- [ ] Frontend TTS generates audio from `script` text
- [ ] Frontend viseme generation creates lip-sync data
- [ ] Avatar lip-sync synchronized with audio playback
- [ ] Loading spinner shows during API calls (latency 2-5 seconds)

---

## Quick Reference: cURL Commands

```bash
# Health Check
curl http://localhost:7999/health

# Flow 1A - Product Classification
curl -X POST http://localhost:7999/api/flows/classify-product \
  -H "Content-Type: application/json" \
  -d '{"user_token": "user_12345"}'

# Flow 1B - Investor Classification
curl -X POST http://localhost:7999/api/flows/classify-investor \
  -H "Content-Type: application/json" \
  -d '{"user_token": "user_12345"}'

# Flow 2 - Product Recommendation
curl -X POST http://localhost:7999/api/flows/recommend \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "session_001",
    "user_token": "user_12345",
    "transaction": {"amount": 5000000, "merchant": "Vietnam Airlines", "category": "travel"}
  }'

# Flow 3 - Investment Advisory
curl -X POST http://localhost:7999/api/flows/invest \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "session_002",
    "user_token": "user_12345",
    "stock_code": "HPG",
    "investment_amount": 50000000
  }'

# FAQ Chat
curl -X POST http://localhost:7999/api/chat \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "session_001",
    "question": "What does travel insurance cover?",
    "context": {
      "flow_type": "recommend",
      "last_script": "We offer travel insurance...",
      "product_id": "travel_insurance"
    }
  }'
```

---

## Interactive API Documentation

FastAPI provides auto-generated Swagger UI at:
- **URL**: `http://localhost:7999/docs`
- **Features**: Try endpoints directly in browser, see request/response schemas

---

## Support

- **Project Root**: `D:\Project\Hackathon\Qwen-AI-Build-Day`
- **Logs**: Check console output from `start-all.bat`
- **Test Data**: Use mock data in `src/app/routers/flow1.py` (search for `TODO: Replace with actual database query`)
