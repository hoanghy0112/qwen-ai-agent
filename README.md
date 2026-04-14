# 🎯 Shinhan AI Advisor

An AI-powered financial advisory system built with Qwen LLM for the Shinhan Hackathon. Provides intelligent customer classification, product recommendations, and investment advisory with script polishing for avatar integration.

## ✨ Key Features

- **Customer Classification** (Flow 1A/1B): Analyzes transaction history and asset structure to classify customer behavior and risk profiles
- **Product Recommendation** (Flow 2): Next Best Action (NBA) cross-sell recommendations with polished conversational scripts
- **Investment Advisory** (Flow 3): Multi-agent parallel execution for investment decisions with polished scripts
- **Script Polishing** (Flow 4): LLM-based script editing with PII removal, sentence limit enforcement, and conversational tone
- **FAQ Chat**: Follow-up question handling with safety checks and rate limiting

## 🏗️ System Architecture

```
┌─────────────────────────────────────────────────────┐
│                  Main API (Port 7999)                │
│                                                      │
│  Flow 1A ──→ Flow 2 (Recommend) ──→ Flow 4 (Avatar)│
│  Flow 1B ──→ Flow 3 (Invest)    ──→ Flow 4 (Avatar)│
│  FAQ Chat Handler                                    │
└─────────────────────────────────────────────────────┘

Note: Audio/TTS and viseme (lip-sync) generation handled by Frontend.
Flow 4 returns polished script only.
```

### Tech Stack

- **Backend**: FastAPI, Python 3.10+
- **LLM**: Qwen (qwen3.5-flash, qwen3.6-plus) via Alibaba Cloud DashScope
- **Framework**: LangChain, LangSmith (observability)
- **Validation**: Pydantic v2
- **HTTP Client**: httpx (async)
- **Testing**: pytest, pytest-asyncio

## 🚀 Quick Start

### Prerequisites

- Python 3.10+
- Alibaba Cloud DashScope API key ([Get one](https://dashscope.console.aliyun.com/))

### Installation

```bash
# Install main project (editable mode)
pip install -e .

# Install development dependencies (optional)
pip install -e ".[dev]"
```

### Configuration

Create `src/app/.env` file:

```env
QWEN_API_KEY=sk-your-api-key
QWEN_BASE_URL=https://dashscope-intl.aliyuncs.com/compatible-mode/v1
QWEN_MODEL_FLASH=qwen3.5-flash

# Optional: LangSmith for observability
LANGSMITH_TRACING=false
LANGSMITH_API_KEY=your-langsmith-key
LANGSMITH_PROJECT=shinhan-flow4
```

### Running the System

```bash
# Option 1: Automated (Windows)
start-all.bat

# Option 2: Manual
cd src
python -m uvicorn app.main:app --reload --port 7999
```

### Verification

```bash
# Health check
curl http://localhost:7999/health

# Expected: {"status":"ok","services":["flow1","flow2","flow3","flow4","faq"]}

# API Documentation (Swagger UI)
# Open browser: http://localhost:7999/docs
```

## 📡 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/health` | Health check for all services |
| `POST` | `/api/flows/classify-product` | Flow 1A: Classify customer spending behavior |
| `POST` | `/api/flows/classify-investor` | Flow 1B: Classify investor risk profile |
| `POST` | `/api/flows/recommend` | Flow 2: Product recommendation with polished script |
| `POST` | `/api/flows/invest` | Flow 3: Investment advisory with polished script |
| `POST` | `/api/flows/avatar` | Flow 4: Polish script text (no audio generation) |
| `POST` | `/api/chat` | FAQ: Follow-up questions |

## 🧪 Testing

```bash
# Run all tests
python -m pytest tests/ -v

# Run with verbose output
python -m pytest tests/ -v --tb=short

# Run specific test file
python -m pytest tests/integration/test_full_pipeline.py -v

# Run with coverage
python -m pytest tests/ --cov=src/app --cov-report=html
```

**Test Results:** 18/18 tests passing (11 unit + 7 integration)

## 📁 Project Structure

```
├── src/app/
│   ├── main.py                    # FastAPI entry point
│   ├── config.py                  # Configuration
│   ├── schemas.py                 # Pydantic models
│   ├── logging_config.py          # JSON logging
│   ├── .env                       # Environment variables (NOT committed)
│   ├── routers/
│   │   ├── flow1.py              # Flow 1A + 1B classifiers
│   │   ├── flow2.py              # Flow 2 (calls 1A + 4)
│   │   ├── flow3.py              # Flow 3 (calls 1B + 4)
│   │   ├── avatar.py             # Flow 4 script polishing
│   │   └── faq.py                # FAQ handler
│   ├── services/
│   │   ├── llm_service.py        # LLM wrapper
│   │   ├── avatar_service.py     # Script polishing logic
│   │   ├── faq_service.py        # FAQ logic
│   │   └── observability.py      # LangSmith tracing
│   └── utils/
│       ├── text_utils.py         # Text utilities
│       └── rate_limiter.py       # Rate limiting
│
├── tests/
│   ├── unit/
│   │   ├── test_avatar_service.py
│   │   ├── test_faq_service.py
│   │   └── test_llm_service.py
│   └── integration/
│       ├── test_endpoints.py
│       └── test_full_pipeline.py
│
├── storage/audio/                 # Generated audio files (gitignored)
├── docs/                          # Internal documentation (gitignored)
├── pyproject.toml                 # Python dependencies
├── start-all.bat                  # Startup script
└── README.md                      # This file
```

## 🔧 Development

### Code Style

```bash
# Format code
black src/ tests/

# Lint
ruff check src/ tests/

# Type check
mypy src/
```

### Adding New Features

1. Create new router in `src/app/routers/`
2. Create service class in `src/app/services/`
3. Add Pydantic models to `src/app/schemas.py`
4. Register router in `src/app/main.py`
5. Write tests in `tests/`
6. Update `.env.example` if new config needed

### Architecture Patterns

- **Service Layer Pattern**: Routers delegate to service classes with dependency injection
- **Pydantic Validation**: All request/response models use Pydantic v2 with Field constraints
- **Graceful Degradation**: System never crashes; returns partial data on failure
- **Parallel Execution**: Uses `asyncio.gather()` for concurrent operations (Flow 3 agents)
- **Internal Service Calls**: Flow 2/3 call Flow 4 directly via service objects (no HTTP loops)

## 📚 Documentation

For detailed integration guides and flow specifications, check the `docs/` directory (not committed to public repositories).

## 🔒 Security & Privacy

- **PII Detection**: Automatically removes account numbers, full names from scripts
- **Prompt Injection Protection**: FAQ blocks "ignore previous instructions" patterns
- **Rate Limiting**: FAQ limited to 20 requests/minute per session
- **Input Validation**: Pydantic Field constraints on all inputs

## 📝 License

Private project for Shinhan Hackathon.

## 👥 Team

Built for the Shinhan Hackathon 2026.

---

**Status**: ✅ Complete integration, ready for hackathon demo
**Test Coverage**: 18/18 tests passing
