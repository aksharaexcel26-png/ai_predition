# EduPredict AI — Student Performance Prediction Platform

Full-stack AI web application for predicting student academic performance, identifying at-risk learners early, and simulating study habit interventions.

## Tech Stack
- **Backend:** Python, FastAPI, scikit-learn, pandas, numpy, joblib
- **Database:** SQLite (`backend/data/student_performance.db`)
- **Frontend:** React JS, Vite, Recharts, Lucide Icons

## Run Locally as One Endpoint (`http://127.0.0.1:8000`)

Run a single command from the project root to serve the **React UI + FastAPI Backend + SQLite** from one unified endpoint:

```powershell
python run.py
```

Open **http://127.0.0.1:8000** in your browser.
- To force-rebuild the React frontend before starting: `python run.py --build`
- All API routes are served under `http://127.0.0.1:8000/api/*` on the same origin.

## Deploy to Vercel

The repository is pre-configured for unified deployment on **Vercel** (static React CDN + Python FastAPI serverless function):

- `vercel.json` — builds `frontend/dist`, bundles `backend/**` (including the pre-seeded SQLite DB & trained `.joblib` model), and routes `/api/*` to `api/index.py`.
- `api/index.py` — Vercel ASGI entrypoint exporting the FastAPI `app`.
- `requirements.txt` — production Python dependencies at the repository root.

### Option A: Deploy via Vercel CLI
```powershell
npm i -g vercel
vercel
vercel --prod
```

### Option B: Deploy via GitHub + Vercel Dashboard
1. Push this repository to GitHub/GitLab/Bitbucket (keep `backend/data/student_performance.db` and `backend/ml/artifacts/student_model.joblib` committed so cold starts are instant).
2. Import the project in the Vercel Dashboard with **Framework Preset: Other** (settings are picked up automatically from `vercel.json`).
3. Click **Deploy**.

> **Note on SQLite on Vercel:** Serverless function filesystems are read-only except `/tmp`. On Vercel, the app automatically copies the bundled pre-seeded SQLite database into `/tmp` so reads, creates, edits, deletes, and model retraining all work out of the box—however, writes to `/tmp` are ephemeral across cold starts/instances. For permanent multi-user cloud persistence, swap `backend/app/database.py` to Turso, Neon/Vercel Postgres, or Supabase.

## Running Tests
```powershell
cd backend
python -m pytest -v
```
