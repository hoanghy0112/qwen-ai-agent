# 🎯 Shinhan AI Advisor - Complete Integration

An AI-powered financial advisory system using Qwen LLM with digital avatar support.

## 📋 System Architecture

```
┌─────────────────────────────────────────────────────┐
│                  Main API (7999)                     │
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

## 🚀 Quick Start

### Prerequisites

- Python 3.10+
- Alibaba Cloud DashScope API key

### Installation

```bash
# Install main project
pip install -e .

# Install adapter dependencies
pip install -r tts-adapter/requirements.txt
pip install -r viseme-adapter/requirements.txt
```

### Configuration

Create `.env` files:

**1. `src/app/.env`:**
```env
QWEN_API_KEY=sk-your-api-key
QWEN_BASE_URL=https://dashscope-intl.aliyuncs.com/compatible-mode/v1
QWEN_MODEL_FLASH=qwen3.5-flash

TTS_SERVICE_URL=http://localhost:8000/api/synthesize
VISEME_SERVICE_URL=http://localhost:8001/api/visemes
STORAGE_BASE_URL=file:///path/to/storage/audio/

LANGSMITH_TRACING=false
LANGSMITH_API_KEY=your-langsmith-key
LANGSMITH_PROJECT=shinhan-flow4
```

**2. `tts-adapter/.env`:**
```env
DASHSCOPE_API_KEY=sk-your-api-key
DASHSCOPE_WEBSOCKET_URL=wss://dashscope-intl.aliyuncs.com/api-ws/v1/inference
TTS_MODEL=cosyvoice-v3-flash
TTS_VOICE=longanyang
```

### Running the System

**Option 1: Automated (Recommended)**
```bash
start-all.bat
```

**Option 2: Manual (3 terminals)**

Terminal 1 - TTS Adapter:
```bash
cd tts-adapter
python main.py
```

Terminal 2 - Viseme Adapter:
```bash
cd viseme-adapter
python main.py
```

Terminal 3 - Main API:
```bash
cd src
python -m uvicorn app.main:app --reload --port 7999
```

## 📡 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/health` | Health check |
| `POST` | `/api/flows/classify-product` | Flow 1A: Classify customer |
| `POST` | `/api/flows/classify-investor` | Flow 1B: Classify investor |
| `POST` | `/api/flows/recommend` | Flow 2: Product recommendation |
| `POST` | `/api/flows/invest` | Flow 3: Investment advisory |
| `POST` | `/api/flows/avatar` | Flow 4: Avatar generation |
| `POST` | `/api/chat` | FAQ chat |

**API Docs:** http://localhost:7999/docs

## 🧪 Testing

```bash
# Run all tests
python -m pytest tests/ -v

# Run with coverage
python -m pytest tests/ --cov=src/app
```

## 📁 Project Structure

```
├── src/app/
│   ├── main.py                    # FastAPI entry point
│   ├── config.py                  # Configuration
│   ├── schemas.py                 # Pydantic models
│   ├── logging_config.py          # JSON logging
│   ├── .env                       # Environment variables
│   ├── routers/
│   │   ├── flow1.py              # Flow 1A + 1B
│   │   ├── flow2.py              # Flow 2 (calls 1A + 4)
│   │   ├── flow3.py              # Flow 3 (calls 1B + 4)
│   │   ├── avatar.py             # Flow 4
│   │   └── faq.py                # FAQ handler
│   ├── services/
│   │   ├── llm_service.py        # LLM wrapper
│   │   ├── avatar_service.py     # Avatar logic
│   │   ├── faq_service.py        # FAQ logic
│   │   ├── media_client.py       # TTS/Viseme client
│   │   └── flow4_client.py       # Flow 4 client
│   └── utils/
│       ├── text_utils.py         # Text utilities
│       └── rate_limiter.py       # Rate limiting
│
├── tts-adapter/                   # TTS adapter service
├── viseme-adapter/                # Viseme adapter service
├── storage/audio/                 # Generated audio files
├── tests/                         # Test suite
└── docs/                          # Documentation
```

## 📚 Documentation

- **[Complete Integration Guide](docs/INTEGRATION_COMPLETE.md)** - Full system overview
- **[Adapter Setup](docs/ADAPTERS.md)** - TTS/Viseme configuration
- **[Environment Setup](docs/ENV_SETUP.md)** - API key configuration
- **[Server Startup](docs/SERVER_STARTUP.md)** - Troubleshooting guide
- **[Flow Specifications](docs/flow/)** - Detailed flow documentation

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
2. Create service in `src/app/services/`
3. Add schemas to `src/app/schemas.py`
4. Register router in `src/app/main.py`
5. Write tests in `tests/`

## 🎯 Demo Checklist

- [ ] TTS Adapter running (port 8000)
- [ ] Viseme Adapter running (port 8001)
- [ ] Main API running (port 7999)
- [ ] Health check passes: `curl http://localhost:7999/health`
- [ ] Flow 1A returns valid segment
- [ ] Flow 1B returns valid risk profile
- [ ] Flow 2 returns polished script
- [ ] Flow 3 returns BUY/SELL/HOLD
- [ ] FAQ returns answer
- [ ] API docs accessible: http://localhost:7999/docs

## 📝 License

Private project for Shinhan Hackathon.
