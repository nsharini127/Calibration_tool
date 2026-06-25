# Calibration Journal

A full-stack web app for tracking predictions and measuring how well-calibrated you are.
Make a prediction, set a confidence level, then resolve it later — and watch your reliability
diagram tell you whether you're over- or under-confident.

## What it does

- **Log predictions** with a statement, category, confidence (1–99 %), and deadline
- **Resolve predictions** when you know the outcome (happened / didn't)
- **Dashboard** — summary stat cards and an interactive reliability diagram
- **Per-category breakdown** — see where your judgement is sharp and where it isn't

## Metrics

| Metric | One-line explanation |
|--------|----------------------|
| **Brier Score** | Mean squared error between your probability and the outcome (0 = perfect, 0.25 = random 50 % guesser). Lower is better. |
| **Brier Skill Score (BSS)** | How much better you are than always guessing 50 %. Positive = skill; negative = worse than guessing. |
| **Overconfidence** | Mean confidence minus mean accuracy. Positive = you overestimate your certainty; negative = too cautious. |
| **ECE** | Expected Calibration Error — sample-weighted average gap between confidence and accuracy across bins. |
| **Reliability Diagram** | Predicted confidence vs. actual accuracy per bin. A perfectly-calibrated forecaster lies on the diagonal y = x. Points below = overconfident. |

## Screenshots

<!-- Replace with real screenshots after first deploy -->
| Journal view | Dashboard |
|---|---|
| ![Journal](docs/screenshot-journal.png) | ![Dashboard](docs/screenshot-dashboard.png) |

## Stack

| Layer | Tech |
|-------|------|
| Backend | Python 3.11+, FastAPI, SQLModel, SQLite |
| Frontend | React 18, Vite 5, Recharts |
| Deployment | Render (backend) · Vercel (frontend) |

---

## Running locally

### Prerequisites

- Python 3.11+
- Node.js 18+

### 1. Start the backend

```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload
# API: http://127.0.0.1:8000
# Swagger docs: http://127.0.0.1:8000/docs
```

Optionally seed 30 demo predictions:

```bash
python seed.py           # safe — skips if data already exists
python seed.py --force   # wipes and re-seeds
```

### 2. Start the frontend

```bash
cd frontend
npm install
npm run dev
# App: http://localhost:5173
```

> **Windows note:** Chrome resolves `localhost` → `::1` (IPv6) while uvicorn binds
> to `127.0.0.1` (IPv4). The API client defaults to `http://127.0.0.1:8000` to avoid
> this mismatch.

### Environment variables (optional for local dev)

Create `frontend/.env.local` to override the API base:

```
VITE_API_URL=http://127.0.0.1:8000
```

---

## Deploy checklist

### Prerequisites

- [ ] Code pushed to a GitHub repository

---

### Backend → Render

1. Go to [render.com](https://render.com) → **New → Web Service**
2. Connect your GitHub repo
3. Set **Root Directory** to `backend`
4. Set **Runtime** to **Python 3**
5. Set **Build Command** to:
   ```
   pip install -r requirements.txt
   ```
6. Set **Start Command** to:
   ```
   uvicorn main:app --host 0.0.0.0 --port $PORT
   ```
7. Under **Environment Variables**, add:
   - `FRONTEND_URL` → `https://<your-app>.vercel.app` *(fill in after step 3 below)*
8. Click **Deploy**

> **SQLite persistence caveat**
>
> Render's free-tier web services use an **ephemeral filesystem** — `calibration.db`
> is wiped on every redeploy or restart. For a production app, choose one of:
>
> - **Render Persistent Disk** (paid add-on): mount a disk at `/data` and change
>   `DATABASE_URL` in `backend/database.py` to `sqlite:////data/calibration.db`
> - **PostgreSQL**: Render provides a free 90-day managed Postgres instance;
>   swap the engine URL and add `psycopg2-binary` to `requirements.txt`
>
> For a demo or prototype, ephemeral SQLite is fine — just re-run
> `python seed.py --force` after each deploy (via the Render shell or a
> startup script).

---

### Frontend → Vercel

1. Go to [vercel.com](https://vercel.com) → **Add New → Project**
2. Import your GitHub repo
3. Set **Root Directory** to `frontend`
4. Framework preset auto-detects as **Vite** — leave it
5. Under **Environment Variables**, add:
   - `VITE_API_URL` → `https://<your-render-service>.onrender.com`
6. Click **Deploy**
7. Copy the Vercel URL (`https://<your-app>.vercel.app`) and paste it into the
   `FRONTEND_URL` env var on Render, then trigger a **Manual Deploy** on Render

---

### Verify the deploy

- [ ] `https://<render>.onrender.com/docs` — FastAPI Swagger loads
- [ ] `https://<render>.onrender.com/analytics` — returns JSON (may be empty on first deploy; run seed if needed)
- [ ] `https://<vercel>.vercel.app` — app loads
- [ ] Creating a prediction from the Vercel app succeeds (check browser Network tab — the POST should go to the Render URL)
- [ ] Dashboard tab shows analytics data
