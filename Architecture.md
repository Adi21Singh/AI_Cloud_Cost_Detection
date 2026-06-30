## AI Cloud Cost Detective - Architecture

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

### Container Layout (Docker Compose)

```
┌─────────────────────────────────────────────────────┐
│                  docker-compose.yml                 │
│                                                     │
│  ┌─────────────┐  ┌─────────────┐  ┌────────────┐  │
│  │  frontend   │  │   backend   │  │     db     │  │
│  │  :5173→80  │  │  :8000→8000 │  │   :5432    │  │
│  │  nginx      │  │  uvicorn    │  │  postgres  │  │
│  │  (React SPA)│  │  (FastAPI)  │  │  :16-alpine│  │
│  └─────────────┘  └──────┬──────┘  └────────────┘  │
│                           │  gcloud credentials     │
│                    ~/.config/gcloud (host mount)    │
└─────────────────────────────────────────────────────┘
```
