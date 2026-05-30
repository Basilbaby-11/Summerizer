@echo off
REM Run the app locally from project root
cd /d "%~dp0backend"

if not exist "venv\Scripts\activate.bat" (
    echo Creating virtual environment...
    python -m venv venv
)

call venv\Scripts\activate.bat

if not exist ".env" (
    echo Copying .env.example to .env — please edit it before continuing.
    copy .env.example .env
    pause
)

if not exist "data" mkdir data

echo Installing dependencies...
pip install -r requirements-render.txt -q

echo.
echo Starting server at http://localhost:8000
echo Press Ctrl+C to stop.
echo.
uvicorn app.main:app --reload --port 8000
