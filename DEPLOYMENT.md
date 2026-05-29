# Deploying Online (Free Cloud Hosting)

Your app is **too heavy** to run with Ollama on most free PaaS (Render, Railway free tier = ~512 MB RAM).  
Use one of the two paths below.

---

## Option A — Recommended: Lightweight cloud deploy (Groq)

**Best for:** Render, Railway, Fly.io, PythonAnywhere  
**Server size:** ~200–400 MB (no AI models on your server)  
**Cost:** $0 — Groq API is free ([console.groq.com/keys](https://console.groq.com/keys))

AI runs on Groq's servers. Your app only runs FastAPI + a small embedding model for PDF search.

### Step 1 — Get a free Groq API key

1. Go to [console.groq.com](https://console.groq.com)
2. Sign up (free)
3. Create an API key

### Step 2 — Deploy to Render (free)

1. Push this project to **GitHub**
2. Go to [render.com](https://render.com) → **New → Web Service**
3. Connect your repo
4. Settings:
   - **Runtime:** Docker
   - **Dockerfile path:** `./Dockerfile`
5. Environment variables:

| Key | Value |
|-----|-------|
| `AI_PROVIDER` | `groq` |
| `GROQ_API_KEY` | your Groq key |
| `SECRET_KEY` | long random string |
| `DATABASE_URL` | `sqlite:///./data/chatbot.db` |
| `FRONTEND_DIR` | `/frontend` |
| `CORS_ORIGINS` | `https://YOUR-APP.onrender.com` |

6. Click **Deploy**

Or use the included `render.yaml` blueprint (one-click deploy from repo).

### Step 3 — Verify

Open `https://YOUR-APP.onrender.com/api/health` — should show `"provider": "groq", "ok": true`.

---

## Option B — Full local AI on a free VPS (Oracle Cloud)

**Best for:** Running Ollama online without Groq  
**Server size:** Needs **8 GB+ RAM** (Oracle free tier gives **24 GB**)  
**Cost:** $0 forever on Oracle Always Free

| Platform | Free tier | Can run Ollama? |
|----------|-----------|-----------------|
| **Oracle Cloud** | 4 ARM CPUs, 24 GB RAM | ✅ Yes |
| Render free | 512 MB RAM | ❌ No |
| Railway free | ~512 MB, limited credits | ❌ No |
| Fly.io free | 256 MB shared | ❌ No |
| Hugging Face Spaces | CPU, 16 GB disk | ⚠️ Slow, limited |
| Google Colab | GPU sessions | ❌ Not for hosting |

### Oracle Cloud setup (summary)

1. Create free account at [oracle.com/cloud/free](https://www.oracle.com/cloud/free/)
2. Create an **Ampere A1** VM (Ubuntu 22.04, 4 OCPU, 24 GB RAM)
3. Open ports 22, 80, 8000 in security list
4. SSH in and run:

```bash
# Install Ollama
curl -fsSL https://ollama.com/install.sh | sh
ollama pull llama3.2
ollama pull nomic-embed-text
ollama pull llava

# Install app
sudo apt update && sudo apt install -y python3-pip mysql-server tesseract-ocr ffmpeg
git clone YOUR_REPO_URL && cd Summerizer/backend
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env: AI_PROVIDER=ollama, DB settings

python init_db.py
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

5. Use **nginx** + free **Let's Encrypt** SSL for HTTPS.

---

## Database options (free)

| Service | Free? | Notes |
|---------|-------|-------|
| **SQLite** (built-in) | ✅ | Easiest for Render; data resets on redeploy unless you add a disk |
| **Aiven MySQL** | ✅ trial | Hosted MySQL |
| **TiDB Serverless** | ✅ | MySQL-compatible |
| **Local MySQL** | ✅ | Use on Oracle VPS |

For production on Render, set:

```env
DATABASE_URL=sqlite:///./data/chatbot.db
```

For persistent MySQL, use a free hosted MySQL and set:

```env
DATABASE_URL=mysql+pymysql://user:pass@host:3306/dbname
```

---

## Compare modes

| | Local (Ollama) | Cloud (Groq) |
|--|----------------|--------------|
| API key needed | No | Yes (free Groq) |
| Server RAM | 8 GB+ recommended | 512 MB OK |
| Model download | ~5 GB on your PC | None on server |
| Best hosting | Your PC / Oracle VPS | Render / Railway |
| Offline | ✅ | ❌ |

---

## Switch modes in `.env`

**Local (heavy, no API key):**
```env
AI_PROVIDER=ollama
```

**Cloud (lightweight, free Groq key):**
```env
AI_PROVIDER=groq
GROQ_API_KEY=gsk_...
DATABASE_URL=sqlite:///./data/chatbot.db
```

Copy `backend/.env.cloud.example` as a starting point.

---

## Render free tier notes

- App **sleeps after 15 min** of inactivity (cold start ~30s)
- **750 hours/month** free
- Disk is **ephemeral** — SQLite data may be lost on redeploy; use external MySQL for persistence

---

## Troubleshooting

**Build fails on Render (out of memory)**  
→ Use Docker deploy with `requirements-cloud.txt` (already configured in `Dockerfile`)

**CORS errors in browser**  
→ Set `CORS_ORIGINS` to your exact Render URL (include `https://`)

**Groq rate limit (429)**  
→ Free tier has limits; wait 1 minute and retry

**Ollama on Oracle VM slow**  
→ Use `llama3.2:1b` instead of full `llama3.2`
