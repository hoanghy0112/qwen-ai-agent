# 🚀 Quick Start Guide - TTS Adapter

## ✅ Prerequisites Installed
- ✅ dashscope SDK
- ✅ python-dotenv
- ✅ All FastAPI dependencies

---

## 📝 Step-by-Step

### 1. **Verify .env File Exists**
```bash
cd D:\Project\Hackathon\Qwen-AI-Build-Day\tts-adapter
dir .env
```

You should see the `.env` file. If not, copy from `.env.example`:
```bash
copy .env.example .env
```

### 2. **Verify API Key is Set**
Open `.env` and check:
```
DASHSCOPE_API_KEY=sk-54d040cf4da3423585561f6638cc8a37
```

### 3. **Start the Server**

**Option A: Using startup script**
```bash
cd D:\Project\Hackathon\Qwen-AI-Build-Day\tts-adapter
start.bat
```

**Option B: Manual start**
```bash
cd D:\Project\Hackathon\Qwen-AI-Build-Day\tts-adapter
pip install -r requirements.txt
python main.py
```

### 4. **Test Health**

Open browser: http://localhost:8000/health

Or use curl:
```bash
curl http://localhost:8000/health
```

**Expected Response:**
```json
{
  "status": "healthy",
  "api_key_configured": true,
  "model": "cosyvoice-v3-flash",
  "voice": "longanyang",
  "websocket_url": "wss://dashscope-intl.aliyuncs.com/api-ws/v1/inference",
  "storage_path": "D:\\Project\\Hackathon\\Qwen-AI-Build-Day\\storage\\audio",
  "storage_url": "file:///D:/Project/Hackathon/Qwen-AI-Build-Day/storage/audio/"
}
```

### 5. **Test TTS Synthesis**

**Using curl (Git Bash):**
```bash
curl -X POST http://localhost:8000/api/synthesize \
  -H "Content-Type: application/json" \
  -d '{"text": "Hello world"}'
```

**Using PowerShell:**
```powershell
Invoke-RestMethod -Uri http://localhost:8000/api/synthesize `
  -Method POST `
  -ContentType "application/json" `
  -Body '{"text": "Hello world"}'
```

**Using test.bat:**
```bash
test.bat
```

**Expected Response:**
```json
{
  "audio_url": "file:///D:/Project/Hackathon/Qwen-AI-Build-Day/storage/audio/tts_abc123.mp3",
  "duration_ms": 1500
}
```

---

## 🐛 Troubleshooting

### **Error: "DASHSCOPE_API_KEY not configured"**

**Problem:** Server can't find API key

**Solution:**
1. Stop the server (CTRL+C)
2. Check `.env` file has: `DASHSCOPE_API_KEY=sk-...`
3. Restart server in SAME terminal

### **Error: ModuleNotFoundError: No module named 'dashscope'**

**Problem:** SDK not installed

**Solution:**
```bash
pip install dashscope
```

### **Error: Connection refused (curl exit code 7)**

**Problem:** Server not running yet

**Solution:**
1. Wait 2-3 seconds after starting server
2. Check server started successfully (look for "Uvicorn running on...")

---

## 📊 Verification Checklist

- [ ] `.env` file exists with DASHSCOPE_API_KEY
- [ ] dashscope SDK installed (`pip show dashscope`)
- [ ] Server starts without errors
- [ ] Health endpoint returns `"api_key_configured": true`
- [ ] TTS synthesis returns audio_url and duration_ms

---

## 🎯 Next Steps

Once TTS adapter works:
1. Start Viseme adapter (`cd viseme-adapter && python main.py`)
2. Run Flow 4 tests
3. Check LangSmith for tracing

---

**Happy synthesizing! 🎉**
