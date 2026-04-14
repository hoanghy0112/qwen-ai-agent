@echo off
echo ====================================
echo Testing TTS Adapter
echo ====================================
echo.

echo Testing health endpoint...
curl -s http://localhost:8000/health | python -m json.tool
echo.

echo Testing TTS synthesis...
curl -s -X POST http://localhost:8000/api/synthesize ^
  -H "Content-Type: application/json" ^
  -d "{\"text\": \"Hello world, this is a test. Export your API key as an environment variable to avoid hardcoding it in code and reduce leak risk. This topic describes the export method\"}" | python -m json.tool
echo.

pause
