# Deploy to Render — Step by Step

Deploy your chatbot online for **free** using Render + Groq.

**What you need (5 minutes):**
- A [GitHub](https://github.com) account
- A free [Groq API key](https://console.groq.com/keys)
- A free [Render](https://render.com) account

---

## Step 1 — Get a free Groq API key

1. Go to [console.groq.com](https://console.groq.com)
2. Sign up (free, no credit card)
3. Click **API Keys → Create API Key**
4. Copy the key (starts with `gsk_`)

---

## Step 2 — Push code to GitHub

Open PowerShell in your project folder:

```powershell
cd e:\22AD025\Summerizer

git init
git add .
git commit -m "Prepare for Render deployment"

# Create a new repo on github.com, then:
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO.git
git branch -M main
git push -u origin main
```

---

## Step 3 — Create Render web service

1. Go to [dashboard.render.com](https://dashboard.render.com)
2. Click **New +** → **Web Service**
3. Connect your GitHub account and select your repo
4. Configure:

| Setting | Value |
|---------|-------|
| **Name** | `ai-chatbot` (or any name) |
| **Region** | Choose nearest to you |
| **Branch** | `main` |
| **Runtime** | **Docker** |
| **Dockerfile Path** | `./Dockerfile` |
| **Instance Type** | **Free** |

5. Click **Advanced** and add environment variables:

| Key | Value |
|-----|-------|
| `AI_PROVIDER` | `groq` |
| `GROQ_API_KEY` | `gsk_your_key_here` |
| `SECRET_KEY` | any long random string |
| `DATABASE_URL` | `sqlite:///./data/chatbot.db` |
| `FRONTEND_DIR` | `/frontend` |

> `CORS_ORIGINS` is set automatically from Render's URL — no need to add it.

6. Click **Create Web Service**

Render will build and deploy (takes ~5–10 minutes on first build).

---

## Step 4 — Open your live app

When deploy shows **Live**, open:

```
https://YOUR-SERVICE-NAME.onrender.com
```

Health check:

```
https://YOUR-SERVICE-NAME.onrender.com/api/health
```

Expected response:

```json
{
  "status": "ok",
  "ai_provider": "groq",
  "ai": { "ok": true, "provider": "groq" }
}
```

Register an account and start chatting.

---

## Alternative: One-click Blueprint

If your repo includes `render.yaml`, you can use:

1. Render Dashboard → **New +** → **Blueprint**
2. Connect repo
3. Enter `GROQ_API_KEY` when prompted
4. Deploy

---

## Render free tier behavior

| Behavior | Detail |
|----------|--------|
| **Sleep** | App sleeps after 15 min with no visitors |
| **Cold start** | First visit after sleep takes ~30–60 seconds |
| **Build time** | ~5–10 min (downloads Python packages) |
| **Data** | SQLite resets if service is redeployed |

---

## Troubleshooting

**Build failed / out of memory**  
The project uses `requirements-render.txt` (lightweight, no PyTorch). Make sure **Runtime = Docker** and Dockerfile path is `./Dockerfile`.

**502 Bad Gateway on first visit**  
Wait 30–60 seconds — free tier is waking up.

**AI not responding / health shows degraded**  
Check `GROQ_API_KEY` is set correctly in Render → Environment.

**Register/login works but chat fails**  
Open browser DevTools → Network tab → check `/api/chat` error message.

**PDF upload works but Q&A is weak**  
Cloud mode uses BM25 keyword search (not embeddings) — works well for most PDFs.

---

## Update after code changes

```powershell
git add .
git commit -m "Update app"
git push
```

Render auto-redeploys on every push to `main`.

---

## Custom domain (optional)

Render Dashboard → your service → **Settings → Custom Domains** → add your domain.
