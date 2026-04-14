@echo off
echo ====================================
echo Starting TTS Adapter Service
echo ====================================
echo.

REM Check if .env file exists
if not exist ".env" (
    echo ERROR: .env file not found!
    echo Please create .env file with DASHSCOPE_API_KEY
    pause
    exit /b 1
)

echo Installing dependencies...
pip install -q -r requirements.txt

echo.
echo Starting server on http://localhost:8000
echo Press CTRL+C to stop
echo.
echo Health check: http://localhost:8000/health
echo API docs: http://localhost:8000/docs
echo.

python main.py

pause
