# AI Cloud Cost Detective

An AI-powered tool that investigates GCP cloud costs automatically. It scans resources in a GCP Project, detects cost issues like over-provisioning and misconfigurations, and provides actionable suggestions with fixes.

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | React (Vite + TypeScript + Tailwind) |
| Backend | Python (FastAPI) |
| Auth | Custom JWT Auth (bcrypt + PyJWT) |
| Cloud Data | GCP CLI (gcloud asset search-all-resources) |
| Cloud | Google Cloud Platform (GCP) |
| AI Analysis | OpenRouter API (nvidia/nemotron-3-ultra-550b-a55b) |
| Database | PostgreSQL (Docker) |
| Live Updates | FastAPI WebSocket |
| Containerisation | Docker + Docker Compose |

## Architecture

```
                              ┌──────────────┐
                              │     USER     │
                              └──────┬───────┘
                                     │
                                     ▼
                           ┌───────────────────┐
                           │  REACT FRONTEND   │
                           │  (Vite + TS +     │
                           │   Tailwind)       │
                           └────────┬──────────┘
                                    :
                                    : Login / Signup
                                    ▼
                           ┌───────────────────┐
                           │  PYTHON BACKEND   │
                           │    (FastAPI)      │
                           │  · JWT Auth       │
                           │  · WebSocket      │
                           └───┬───────┬───┬───┘
                               :       :   :
                ┌──────────────┘       :   └──────────────┐
                :                      :                  :
                ▼                      ▼                  ▼
         ┌─────────────┐     ┌──────────────┐    ┌──────────────┐
         │   GCP CLI   │     │   FASTAPI    │    │  OPENROUTER  │
         │  gcloud     │     │  WEBSOCKET   │    │     API      │
         │ asset search│     │  (Progress)  │    │  (Nemotron   │
         └──────┬──────┘     └──────┬───────┘    │  550B-A55B)  │
                :                   : Live        └──────┬───────┘
                ▼                   ▼ updates            :
         ┌─────────────┐   ┌───────────────┐            :
         │    GCP      │   │    REACT      │            :
         │  Resources  │   │  (Progress    │            :
         │  (Project)  │   │   Tracker)    │            :
         └─────────────┘   └───────────────┘            :
                                                        ▼
                                                 ┌──────────────┐
                                                 │  POSTGRESQL  │
                                                 │   (Docker)   │
                                                 │              │
                                                 │ · users      │
                                                 │ · analyses   │
                                                 └──────┬───────┘
                                                        :
                                                        : Stored results
                                                        ▼
                                                 ┌───────────────┐
                                                 │    REACT      │
                                                 │ (Final Report │
                                                 │  + Suggestions│
                                                 │  + Fixes)     │
                                                 └───────────────┘
```

## Request Flow

```
①  User ─·─·─► React ─·─·─► FastAPI Auth ─·─·─► JWT (PostgreSQL)

②  User selects GCP Project ─·─·─► Python Backend

③  Python ─·─·─► GCP CLI (gcloud asset search-all-resources) ─·─·─► Fetches all resources

④  Python ─·─·─► FastAPI WebSocket ─·─·─► React (live progress)

⑤  Python ─·─·─► OpenRouter API (Nemotron 550B) ─·─·─► Cost analysis

⑥  Python ─·─·─► PostgreSQL ─·─·─► Stores analysis history

⑦  React ◄·─·─·─ Final report with suggestions & gcloud fix commands
```

## What It Detects

- **Over-provisioned resources** — VMs, Cloud SQL, or GKE nodes sized larger than needed
- **Unused resources** — Orphaned persistent disks, unattached static IPs, idle load balancers
- **Misconfigurations** — Wrong machine types, missing committed-use discounts, no auto-scaling
- **Storage & logging costs** — Excessive log retention, no lifecycle policies on GCS buckets

## Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) installed and running
- [GCP CLI](https://cloud.google.com/sdk/docs/install) installed and authenticated (`gcloud auth login`)
- An active GCP account with at least one project
- Cloud Asset API enabled on the target project (`gcloud services enable cloudasset.googleapis.com --project <PROJECT_ID>`)
- An [OpenRouter](https://openrouter.ai) API key

## How to Run

### Docker Compose (recommended — one command, runs everything)

Brings up PostgreSQL, the FastAPI backend (with gcloud CLI baked in), and the React frontend.

```bash
# 1. Clone the repo
git clone <repo-url> && cd AI_Cloud_Cost_Detection

# 2. Create your env file and fill in credentials
cp .env.example .env

# 3. Authenticate gcloud on your host machine
gcloud auth login

# 4. Start the stack
docker compose up --build
```

| Service | URL |
|---|---|
| Frontend | http://localhost:5173 |
| Backend API | http://localhost:8000 |
| API Docs | http://localhost:8000/docs |

Stop with `docker compose down`. Add `-v` to also wipe the database volume.

### Manual (without Docker)

#### Backend

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # fill in credentials
uvicorn main:app --reload
```

#### Frontend

```bash
cd frontend
npm install
npm run dev
```

> Requires a running PostgreSQL instance. Set `DATABASE_URL` in `backend/.env` accordingly.

## Environment Variables

Copy `.env.example` to `.env` at the repo root and fill in:

| Variable | Description |
|---|---|
| `OPENROUTER_API_KEY` | Your OpenRouter API key (get one at https://openrouter.ai/keys) |
| `JWT_SECRET` | Random secret string for signing JWTs (min 32 chars) |
| `POSTGRES_USER` | PostgreSQL username (default: `detective`) |
| `POSTGRES_PASSWORD` | PostgreSQL password |
| `POSTGRES_DB` | Database name (default: `cloud_cost_detective`) |
| `GCLOUD_CONFIG_DIR` | Path to gcloud config dir (default: `~/.config/gcloud`) |

## Project Structure

```
.
├── backend/
│   ├── main.py           # FastAPI app, routes, WebSocket
│   ├── ai_analyzer.py    # OpenRouter cost analysis (Nemotron 550B)
│   ├── gcp_scanner.py    # gcloud asset search subprocess wrapper
│   ├── auth.py           # JWT signup/login
│   ├── db.py             # PostgreSQL (psycopg2) — users & analyses
│   ├── progress.py       # WebSocket progress manager
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── pages/        # Dashboard, Login, Signup, Report, History
│   │   ├── components/   # Navbar, ProgressTracker
│   │   ├── context/      # AuthContext (JWT storage)
│   │   ├── lib/api.ts    # fetch wrapper + WebSocket URL helper
│   │   └── types.ts      # TypeScript interfaces
│   ├── Dockerfile
│   └── nginx.conf        # SPA fallback for React Router
├── docker-compose.yml
├── .env.example
├── Architecture.md
└── RequestFlow.md
```

## How It Works

1. User signs up / logs in — credentials stored in PostgreSQL, JWT issued
2. Selects a GCP project from the dropdown (populated via `gcloud projects list`)
3. Backend scans all resources using `gcloud asset search-all-resources`
4. Live progress is streamed to the UI via FastAPI WebSocket
5. Resource data is sent to OpenRouter (Nemotron 550B) for cost analysis
6. Analysis result is stored in PostgreSQL with issue count and estimated savings
7. Final report shows per-issue severity badges, explanations, and copyable `gcloud` fix commands
8. History page lists all past analyses for the logged-in user
