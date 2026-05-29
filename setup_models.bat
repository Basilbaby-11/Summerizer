@echo off
REM Pull all free local AI models for the chatbot (requires Ollama installed)
echo Installing local AI models — this is 100%% free, no API keys needed.
echo.

where ollama >nul 2>&1
if errorlevel 1 (
    echo ERROR: Ollama is not installed.
    echo Download it free from https://ollama.com
    exit /b 1
)

echo [1/3] Pulling chat model (llama3.2)...
ollama pull llama3.2

echo [2/3] Pulling embedding model (nomic-embed-text)...
ollama pull nomic-embed-text

echo [3/3] Pulling vision model (llava) — optional for image analysis...
ollama pull llava

echo.
echo Done! Start the backend with:
echo   cd backend
echo   venv\Scripts\activate
echo   uvicorn app.main:app --reload --port 8000
