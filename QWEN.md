# QWEN.md - Shinhan AI Advisor

## Project Overview

**Shinhan AI Advisor** is an AI-powered financial advisory system built for the Shinhan Hackathon. It uses **Qwen LLM** (via Alibaba Cloud DashScope) and **FastAPI** to provide intelligent customer classification, product recommendations, investment advisory, and digital avatar generation with text-to-speech capabilities.

### Key Features

- **Customer Classification** (Flow 1A/1B): Analyzes transaction history and asset structure to classify customers
- **Product Recommendation** (Flow 2): Next Best Action (NBA) cross-sell recommendations with avatar generation
- **Investment Advisory** (Flow 3): Multi-agent parallel execution for investment decisions with avatar generation
- **Avatar Media Generation** (Flow 4): Script polishing, TTS audio synthesis, and viseme (lip sync) data generation
- **FAQ Chat** (FAQ): Follow-up question handling with safety checks and rate limiting

### System Architecture

```
┌─────────────────────────────────────────────────────┐
│                  Main API (Port 7999)                │
│                                                      │
│  Flow 1A ──→ Flow 2 (Recommend) ──→ Flow 4 (Avatar)│
│  Flow 1B ──→ Flow 3 (Invest)    ──→ Flow 4 (Avatar)│
│  FAQ Chat Handler                                    │
└──────────────────────┬──────────────────────────────┘
                       │
            ┌──────────┴──────────┐
            ▼                     ▼
    TTS Adapter            Viseme Adapter
    (Port 8000)            (Port 8001)
```

### Tech Stack

- **Backend**: FastAPI, Python 3.10+
- **LLM**: Qwen (qwen3.5-flash, qwen3.6-plus) via Alibaba Cloud DashScope
- **TTS**: CosyVoice v3 (WebSocket-based, real-time synthesis)
- **Framework**: LangChain, LangSmith (observability)
- **Validation**: Pydantic v2
- **HTTP Client**: httpx (async)
- **Testing**: pytest, pytest-asyncio

---

## Project Structure

```
D:\Project\Hackathon\Qwen-AI-Build-Day\
│
├── src/app/                          # Main FastAPI application
│   ├── main.py                       # Entry point, router registration
│   ├── config.py                     # Pydantic settings, env loading
│   ├── schemas.py                    # Request/response models
│   ├── logging_config.py             # JSON structured logging
│   ├── .env                          # Environment variables (NOT committed)
│   │
│   ├── routers/
│   │   ├── flow1.py                 # Flow 1A (Product) + 1B (Investor) classifiers
│   │   ├── flow2.py                 # Flow 2: Product recommendation (calls 1A + 4)
│   │   ├── flow3.py                 # Flow 3: Investment advisory (calls 1B + 4)
│   │   ├── avatar.py                # Flow 4: Avatar generation
│   │   └── faq.py                   # FAQ chat handler
│   │
│   ├── services/
│   │   ├── llm_service.py           # LLM wrapper with JSON retry logic
│   │   ├── avatar_service.py        # Avatar orchestration, script polishing
│   │   ├── faq_service.py           # FAQ answer generation
│   │   ├── media_client.py          # HTTP client for TTS/Viseme adapters
│   │   ├── flow4_client.py          # Flow 4 HTTP client (reference)
│   │   └── observability.py         # LangSmith tracing, timing utilities
│   │
│   └── utils/
│       ├── text_utils.py            # PII sanitization, prompt safety checks
│       └── rate_limiter.py          # In-memory rate limiter (FAQ)
│
├── tts-adapter/                      # TTS adapter service (Port 8000)
│   ├── main.py                      # FastAPI app, CosyVoice integration
│   ├── .env                         # TTS config (NOT committed)
│   └── requirements.txt
│
├── viseme-adapter/                   # Viseme adapter service (Port 8001)
│   ├── main.py                      # FastAPI app, rule-based viseme generation
│   ├── .env                         # Viseme config (NOT committed)
│   └── requirements.txt
│
├── storage/audio/                    # Generated audio files (NOT committed)
│
├── tests/
│   ├── integration/
│   │   ├── test_endpoints.py        # Original endpoint tests
│   │   └── test_full_pipeline.py    # Full pipeline integration tests
│   └── unit/
│       ├── test_avatar_service.py   # Avatar service unit tests
│       ├── test_faq_service.py      # FAQ service unit tests
│       └── test_llm_service.py      # LLM service unit tests
│
├── docs/                             # Documentation (NOT committed to public repos)
├── pyproject.toml                    # Python dependencies, build config
├── start-all.bat                     # Unified startup script
├── README.md                         # Project overview
└── .gitignore                        # Git ignore rules
```

---

## Building and Running

### Prerequisites

- Python 3.10+
- Alibaba Cloud DashScope API key ([Get one](https://dashscope.console.aliyun.com/))
- (Optional) LangSmith API key for observability

### Installation

```bash
# Install main project (editable mode)
pip install -e .

# Install development dependencies
pip install -e ".[dev]"

# Install adapter dependencies
pip install -r tts-adapter/requirements.txt
pip install -r viseme-adapter/requirements.txt
```

### Configuration

Create `.env` files in the following locations:

**1. `src/app/.env` (Main API):**
```env
QWEN_API_KEY=sk-your-api-key
QWEN_BASE_URL=https://dashscope-intl.aliyuncs.com/compatible-mode/v1
QWEN_MODEL_FLASH=qwen3.5-flash

TTS_SERVICE_URL=http://localhost:8000/api/synthesize
VISEME_SERVICE_URL=http://localhost:8001/api/visemes
STORAGE_BASE_URL=file:///D:/Project/Hackathon/Qwen-AI-Build-Day/storage/audio/

LANGSMITH_TRACING=false
LANGSMITH_API_KEY=your-langsmith-key
LANGSMITH_PROJECT=shinhan-flow4
```

**2. `tts-adapter/.env` (TTS Adapter):**
```env
DASHSCOPE_API_KEY=sk-your-api-key
DASHSCOPE_WEBSOCKET_URL=wss://dashscope-intl.aliyuncs.com/api-ws/v1/inference
TTS_MODEL=cosyvoice-v3-flash
TTS_VOICE=longanyang
STORAGE_BASE_PATH=D:/Project/Hackathon/Qwen-AI-Build-Day/storage/audio
STORAGE_BASE_URL=file:///D:/Project/Hackathon/Qwen-AI-Build-Day/storage/audio/
```

### Running the System

**Option 1: Automated (Recommended on Windows)**
```bash
start-all.bat
```

**Option 2: Manual (3 separate terminals)**

Terminal 1 - TTS Adapter (Port 8000):
```bash
cd tts-adapter
python main.py
```

Terminal 2 - Viseme Adapter (Port 8001):
```bash
cd viseme-adapter
python main.py
```

Terminal 3 - Main API (Port 7999):
```bash
cd src
python -m uvicorn app.main:app --reload --port 7999
```

### Verification

```bash
# Health check
curl http://localhost:7999/health

# Expected: {"status":"ok","services":["flow1","flow2","flow3","flow4","faq"]}

# API Documentation
# Open browser: http://localhost:7999/docs
```

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/health` | Health check for all services |
| `POST` | `/api/flows/classify-product` | Flow 1A: Classify customer spending behavior |
| `POST` | `/api/flows/classify-investor` | Flow 1B: Classify investor risk profile |
| `POST` | `/api/flows/recommend` | Flow 2: Product recommendation with avatar |
| `POST` | `/api/flows/invest` | Flow 3: Investment advisory with avatar |
| `POST` | `/api/flows/avatar` | Flow 4: Avatar media generation |
| `POST` | `/api/chat` | FAQ: Follow-up questions |

---

## Testing

```bash
# Run all tests
python -m pytest tests/ -v

# Run with verbose output
python -m pytest tests/ -v --tb=short

# Run specific test file
python -m pytest tests/integration/test_full_pipeline.py -v

# Run with coverage (requires pytest-cov)
python -m pytest tests/ --cov=src/app --cov-report=html
```

**Test Results:** 18 tests pass (11 unit + 7 integration)

### Testing Strategy

- **Unit Tests**: Test individual services with mock dependencies
- **Integration Tests**: Test full API endpoints with mock services (avoid real LLM calls)
- **Graceful Degradation**: Tests verify system handles TTS/Viseme failures gracefully

---

## Development Conventions

### Architecture Patterns

1. **Service Layer Pattern**: Routers delegate to service classes with dependency injection
2. **Pydantic Validation**: All request/response models use Pydantic v2 with Field constraints
3. **Graceful Degradation**: System never crashes; returns partial data on failure
4. **Parallel Execution**: Uses `asyncio.gather()` for concurrent operations (Flow 3 agents, Flow 4 media)
5. **Internal Service Calls**: Flow 2/3 call Flow 4 directly via service objects (no HTTP loops)

### Coding Style

- **Type Hints**: All functions use Python 3.10+ type hints
- **Async/Await**: All I/O operations are async
- **Error Handling**: Catch exceptions at router level, return HTTP 500
- **Logging**: Structured JSON logging via `app.logging_config.get_logger()`

### Adding New Features

1. Create router in `src/app/routers/` (use `APIRouter`)
2. Create service class in `src/app/services/`
3. Add Pydantic models to `src/app/schemas.py`
4. Register router in `src/app/main.py`
5. Write tests in `tests/`
6. Update `.env.example` if new config needed

### Code Quality Tools

```bash
# Format code
black src/ tests/

# Lint
ruff check src/ tests/

# Type check
mypy src/
```

---

## Key Implementation Details

### Flow 2 (Recommend) Integration

Flow 2 internally calls Flow 1A and Flow 4 as service objects (no HTTP):

```python
# Step 1: Call Flow 1A
flow1a_result = await self._flow1_service.classify_product(flow1a_request)

# Step 2: Generate NBA recommendation via LLM
nba_result = await self._llm_service.invoke_json(...)

# Step 3: Call Flow 4 directly
avatar_request = AvatarRequest(script_text=raw_script, context=...)
flow4_result = await self._avatar_service.generate_avatar_payload(avatar_request)
```

### Flow 4 (Avatar) Pipeline

1. **Script Polishing**: LLM enforces max 3 sentences, PII removal, friendly tone
2. **Parallel Media Generation**: `asyncio.gather(TTS, Viseme)`
3. **TTS**: Calls CosyVoice via WebSocket, saves MP3 to storage
4. **Viseme**: Rule-based fallback or Avatar SDK
5. **Graceful Degradation**: Returns `audio_url=null` on TTS failure

### Safety Features

- **PII Detection**: Removes account numbers, full names from scripts
- **Prompt Injection Detection**: FAQ blocks "ignore previous instructions" patterns
- **Rate Limiting**: FAQ limited to 20 requests/minute per session
- **Input Validation**: Pydantic Field constraints on all inputs

---

## Port Assignments

| Service | Port | Purpose |
|---------|------|---------|
| Main API | 7999 | All flows (1-4) + FAQ |
| TTS Adapter | 8000 | Text-to-Speech (CosyVoice) |
| Viseme Adapter | 8001 | Lip sync data generation |

**No port conflicts!**

---

## Environment Variables

### Required (Main App)

| Variable | Description | Example |
|----------|-------------|---------|
| `QWEN_API_KEY` | Alibaba Cloud API key | `sk-54d040cf...` |
| `QWEN_BASE_URL` | DashScope endpoint | `https://dashscope-intl.aliyuncs.com/...` |
| `TTS_SERVICE_URL` | TTS adapter URL | `http://localhost:8000/api/synthesize` |
| `VISEME_SERVICE_URL` | Viseme adapter URL | `http://localhost:8001/api/visemes` |
| `STORAGE_BASE_URL` | Audio storage URL | `file:///path/to/storage/audio/` |

### Optional

| Variable | Default | Description |
|----------|---------|-------------|
| `QWEN_MODEL_FLASH` | `qwen3.5-flash` | Fast model for simple tasks |
| `LANGSMITH_TRACING` | `false` | Enable LangSmith tracing |
| `LANGSMITH_API_KEY` | - | LangSmith API key |
| `LANGSMITH_PROJECT` | `shinhan-flow4` | LangSmith project name |

---

## Git Safety

**`.gitignore` excludes:**
- ✅ All `.env` files (secrets)
- ✅ `docs/` folder (internal documentation)
- ✅ `storage/audio/*.mp3` (generated files)
- ✅ `__pycache__/`, `.pytest_cache/` (cache)
- ✅ `.venv/` (virtual environments)

**Safe to push to public repositories!**

---

## Troubleshooting

### Common Issues

**1. `.env` file not found:**
```
RuntimeError: Invalid environment configuration
```
**Solution**: Ensure `.env` exists in `src/app/` directory. The config uses `Path(__file__).parent / ".env"` to locate it.

**2. Port already in use:**
```
ERROR: [Errno 10048] error while attempting to bind on address
```
**Solution**: Find and kill the process:
```bash
netstat -ano | findstr :8000
taskkill /F /PID <PID>
```

**3. TTS/Viseme adapter connection errors:**
```
httpx.ConnectError: [SSL: CERTIFICATE_VERIFY_FAILED]
```
**Solution**: Expected if adapters aren't running. System gracefully degrades with `audio_url: null`.

**4. LLM connection errors:**
```
openai.APIConnectionError: Connection error
```
**Solution**: Verify `QWEN_API_KEY` is valid and network allows outbound HTTPS to `dashscope-intl.aliyuncs.com`.

---

## Future Enhancements (Post-Hackathon)

1. **Real Database Integration**: Replace mock transaction/asset data with actual DB queries
2. **WebSocket Support**: Stream avatar audio in real-time to frontend
3. **Feedback Loop**: Collect user clicks/dismissals for self-improvement
4. **Authentication**: Add JWT tokens and rate limiting per user
5. **Production Deployment**: Docker containers, CI/CD pipeline, cloud storage
6. **Vietnamese Language Support**: Update prompts for Vietnamese script polishing and TTS
7. **RAG Integration**: Add vector database for FAQ knowledge base

---

## References

- [Alibaba Cloud DashScope Documentation](https://www.alibabacloud.com/help/en/model-studio/)
- [CosyVoice GitHub](https://github.com/FunAudioLLM/CosyVoice)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [LangChain Documentation](https://python.langchain.com/)
- [Pydantic v2 Documentation](https://docs.pydantic.dev/latest/)

---

**Last Updated**: April 13, 2026
**Project Status**: Complete integration, ready for hackathon demo
**Test Coverage**: 18/18 tests passing
