@echo off
title Shinhan AI Advisor - All Services
color 0A

echo.
echo ========================================
echo  Shinhan AI Advisor - Complete System
echo ========================================
echo.
echo Starting all services...
echo.

REM Check if .env files exist
if not exist "src\app\.env" (
    echo [ERROR] src\app\.env not found!
    echo Please create the .env file with your API keys.
    echo.
    pause
    exit /b 1
)

if not exist "tts-adapter\.env" (
    echo [WARNING] tts-adapter\.env not found
    echo TTS adapter will use environment variables or fail
    echo.
)

if not exist "viseme-adapter\.env" (
    echo [WARNING] viseme-adapter\.env not found
    echo Viseme adapter will use rule-based fallback
    echo.
)

echo [1/3] Starting TTS Adapter on port 8000...
start "TTS Adapter (Port 8000)" cmd /k "cd /d tts-adapter && python main.py"
timeout /t 2 /nobreak >nul

echo [2/3] Starting Viseme Adapter on port 8001...
start "Viseme Adapter (Port 8001)" cmd /k "cd /d viseme-adapter && python main.py"
timeout /t 2 /nobreak >nul

echo [3/3] Starting Main API on port 7999...
start "Main API (Port 7999)" cmd /k "cd /d src && python -m uvicorn app.main:app --reload --port 7999"
timeout /t 3 /nobreak >nul

echo.
echo ========================================
echo  All Services Started!
echo ========================================
echo.
echo Services:
echo   - TTS Adapter:        http://localhost:8000
echo   - Viseme Adapter:     http://localhost:8001
echo   - Main API:           http://localhost:7999
echo.
echo API Documentation:
echo   - Swagger UI:         http://localhost:7999/docs
echo   - ReDoc:              http://localhost:7999/redoc
echo.
echo Health Checks:
echo   - Main API Health:    http://localhost:7999/health
echo   - TTS Health:         http://localhost:8000/health
echo   - Viseme Health:      http://localhost:8001/health
echo.
echo Available Endpoints:
echo   - POST /api/flows/classify-product   (Flow 1A)
echo   - POST /api/flows/classify-investor  (Flow 1B)
echo   - POST /api/flows/recommend          (Flow 2)
echo   - POST /api/flows/invest             (Flow 3)
echo   - POST /api/flows/avatar             (Flow 4)
echo   - POST /api/chat                     (FAQ)
echo   - GET  /health                       (Health Check)
echo.
echo Press any key to test health endpoint...
pause >nul

echo.
echo Testing Main API health...
curl -s http://localhost:7999/health
echo.
echo.
echo Testing TTS Adapter health...
curl -s http://localhost:8000/health
echo.
echo.
echo Testing Viseme Adapter health...
curl -s http://localhost:8001/health
echo.
echo.
echo ========================================
echo  System is ready!
echo ========================================
echo.
echo To stop all services:
echo   1. Close each service window
echo   2. Or press Ctrl+C in each window
echo.
echo To test Flow 2 (Recommend):
echo   curl -X POST http://localhost:7999/api/flows/recommend ^
echo     -H "Content-Type: application/json" ^
echo     -d "{\"session_id\":\"sess_001\",\"user_token\":\"user_001\",\"transaction\":{\"amount\":5000000,\"mcc\":\"Airlines\"}}"
echo.

pause
