# AI Chatbot — 100% Free, Fully Local

A full-stack AI chatbot that runs **entirely on your machine** — no API keys, no cloud costs, no usage limits.

Uses **Ollama** for chat/embeddings/vision, **Whisper** for speech-to-text, and **Edge TTS** for voice output.

---

## Features

| Feature | Technology | Cost |
|---------|-----------|------|
| **Chat + streaming** | Ollama (Llama 3.2) | Free |
| **PDF Q&A** | Ollama embeddings + FAISS | Free |
| **Image analysis** | Ollama LLaVA + Tesseract OCR | Free |
| **Speech-to-text** | faster-whisper (local CPU) | Free |
| **Text-to-speech** | Edge TTS | Free |
| **Auth + history** | JWT + MySQL | Free |

---

## Prerequisites

1. **Python 3.10+**
2. **MySQL 8.0+**
3. **Ollama** — [ollama.com](https://ollama.com) (free download)
4. **ffmpeg** — required for voice input ([Windows download](https://ffmpeg.org/download.html))
5. **Tesseract OCR** (optional) — [Windows installer](https://github.com/UB-Mannheim/tesseract/wiki)

---

## Quick Start

### Step 1 — Install Ollama

Download and install from [ollama.com](https://ollama.com), then pull the models:

```powershell
ollama pull llama3.2
ollama pull nomic-embed-text
ollama pull llava
```

> **Low-spec PC?** Use a smaller chat model: `ollama pull llama3.2:1b` and set `OLLAMA_CHAT_MODEL=llama3.2:1b` in `.env`

Ollama runs automatically after install. Verify:

```powershell
ollama list
```

### Step 2 — Backend setup

```powershell
cd backend
copy .env.example .env
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python init_db.py
uvicorn app.main:app --reload --port 8000
```

### Step 3 — Open the app

Go to **http://localhost:8000** — register, log in, and chat.

Check AI status: **http://localhost:8000/api/health**

---

## How It Works (All Local)

```
Browser  →  FastAPI Backend  →  Ollama (localhost:11434)
                              →  faster-whisper (CPU)
                              →  Edge TTS
                              →  MySQL
```

No data leaves your machine except Edge TTS (uses Microsoft's free public endpoint for speech synthesis).

---

## Configuration (.env)

```env
# Database
DB_HOST=localhost
DB_USER=root
DB_PASSWORD=your_password
DB_NAME=ai_chatbot

# Ollama — no API key needed
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_CHAT_MODEL=llama3.2
OLLAMA_EMBED_MODEL=nomic-embed-text
OLLAMA_VISION_MODEL=llava

# Whisper model size: tiny | base | small (smaller = faster)
WHISPER_MODEL=base
```

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/register` | Create account |
| `POST` | `/api/login` | Get JWT token |
| `POST` | `/api/chat` | Stream AI response |
| `GET`  | `/api/chat/sessions` | Chat history |
| `POST` | `/api/upload-pdf` | PDF upload + summarize |
| `POST` | `/api/ask-pdf` | Q&A on PDF |
| `POST` | `/api/upload-image` | Image OCR + analysis |
| `POST` | `/api/voice` | Voice in → AI → speech out |
| `GET`  | `/api/health` | Check Ollama connection |

---

## Troubleshooting

**"Ollama is not running"**
```powershell
ollama serve
ollama pull llama3.2
```

**Slow responses on CPU**
- Use `llama3.2:1b` instead of `llama3.2`
- Use `WHISPER_MODEL=tiny` for faster voice transcription

**Voice not working**
- Install ffmpeg and add it to your PATH
- Allow microphone access in the browser

**Image analysis without LLaVA**
- If `llava` is not installed, the app falls back to OCR text + chat model

**PDF embeddings fail**
```powershell
ollama pull nomic-embed-text
```

---

## Project Structure

```
Summerizer/
├── backend/
│   ├── app/
│   │   ├── services/
│   │   │   ├── ai_service.py       # Ollama (local LLM)
│   │   │   ├── whisper_service.py  # Local speech-to-text
│   │   │   ├── voice_service.py    # Whisper + Edge TTS
│   │   │   ├── pdf_service.py      # PDF + FAISS
│   │   │   └── image_service.py    # OCR + vision
│   │   └── routes/
│   └── requirements.txt
└── frontend/
    ├── index.html
    ├── style.css
    └── script.js
```

---

## Deploy online (Render)

**Full guide:** [RENDER.md](RENDER.md)

Quick steps:
1. Get free Groq key → [console.groq.com/keys](https://console.groq.com/keys)
2. Push repo to GitHub
3. Render → New Web Service → Docker → set `GROQ_API_KEY`
4. Open `https://your-app.onrender.com`

---

## License

MIT
