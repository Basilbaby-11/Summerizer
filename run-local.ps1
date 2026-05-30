# Run the app locally from project root
Set-Location "$PSScriptRoot\backend"

if (-not (Test-Path "venv\Scripts\Activate.ps1")) {
    Write-Host "Creating virtual environment..."
    python -m venv venv
}

& "venv\Scripts\Activate.ps1"

if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "Created .env — edit it with your GROQ_API_KEY, then run again."
    exit 1
}

if (-not (Test-Path "data")) { New-Item -ItemType Directory -Path "data" | Out-Null }

Write-Host "Installing dependencies..."
pip install -r requirements-render.txt -q

Write-Host "`nStarting server at http://localhost:8000`n"
uvicorn app.main:app --reload --port 8000
