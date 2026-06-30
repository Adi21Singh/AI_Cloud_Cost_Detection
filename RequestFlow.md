## AI Cloud Cost Detective - Request Flow

```
①  User ─·─·─► React ─·─·─► FastAPI Auth ─·─·─► JWT (PostgreSQL)

②  User selects GCP Project ─·─·─► Python Backend

③  Python ─·─·─► GCP CLI (gcloud asset search-all-resources) ─·─·─► Fetches all resources in project

④  Python ─·─·─► FastAPI WebSocket ─·─·─► React (live progress tracker)

⑤  Python ─·─·─► OpenRouter API (nvidia/nemotron-3-ultra-550b-a55b) ─·─·─► Cost analysis

⑥  Python ─·─·─► PostgreSQL (Docker) ─·─·─► Stores analysis history

⑦  React ◄·─·─·─ Final report with severity badges, savings estimate & gcloud fix commands
```

### Step Detail

| Step | Component | What Happens |
|---|---|---|
| ① | React + FastAPI + PostgreSQL | User signs up or logs in. bcrypt hashes the password, PyJWT issues a 7-day token stored in localStorage. |
| ② | React → FastAPI | User picks a GCP project from a dropdown populated by `gcloud projects list`. |
| ③ | FastAPI → gcloud CLI | `gcloud asset search-all-resources --scope=projects/<id>` runs as a subprocess inside the backend container. Returns all resource types (VMs, disks, buckets, GKE, Cloud SQL, etc.). |
| ④ | FastAPI WebSocket → React | Each pipeline stage ("Scanning resources…", "Analysing with AI…", "Storing results…") is pushed over a WebSocket. The React `ProgressTracker` component renders an animated step list in real time. |
| ⑤ | FastAPI → OpenRouter | Resource list (compact JSON, up to 150 resources) is sent to `nvidia/nemotron-3-ultra-550b-a55b` via the OpenRouter API. The model returns structured JSON: summary, issues (severity/resource/fix_command), estimated_total_savings. |
| ⑥ | FastAPI → PostgreSQL | Analysis record is written to the `analyses` table with issue count, savings estimate, full JSON result, and status. |
| ⑦ | React Report page | Displays summary card, per-issue severity badges (high/medium/low), explanations, and copyable `gcloud` fix commands. History page lists all past analyses for the account. |
