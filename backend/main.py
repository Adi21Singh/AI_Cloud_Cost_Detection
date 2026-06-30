import asyncio
from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr

from ai_analyzer import AIAnalyzerError, analyze_resources
from auth import create_access_token, get_current_user, hash_password, verify_password
from db import DatabaseError, create_user, get_analyses_for_user, get_user_by_email, init_db, save_analysis
from gcp_scanner import GCPError, list_projects, scan_project_resources
from progress import ProgressManager

_backend_dir = Path(__file__).resolve().parent
load_dotenv(_backend_dir / ".env")
load_dotenv(_backend_dir.parent / ".env")

progress_manager = ProgressManager()


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="AI Cloud Cost Detective", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class SignupRequest(BaseModel):
    email: EmailStr
    password: str


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class AnalyzeRequest(BaseModel):
    project_id: str
    analysis_id: str


@app.post("/api/auth/signup")
def signup(body: SignupRequest):
    if len(body.password) < 8:
        raise HTTPException(
            status_code=400,
            detail={"error": "INVALID_INPUT", "message": "Password must be at least 8 characters."},
        )
    if get_user_by_email(body.email):
        raise HTTPException(
            status_code=409,
            detail={"error": "EMAIL_EXISTS", "message": "An account with this email already exists."},
        )
    try:
        user = create_user(body.email, hash_password(body.password))
    except DatabaseError as e:
        raise HTTPException(status_code=_status_for(e.error_code), detail={"error": e.error_code, "message": str(e)})

    token = create_access_token(user["id"], user["email"])
    return {"token": token, "user": {"id": user["id"], "email": user["email"]}}


@app.post("/api/auth/login")
def login(body: LoginRequest):
    user = get_user_by_email(body.email)
    if not user or not verify_password(body.password, user["password_hash"]):
        raise HTTPException(
            status_code=401,
            detail={"error": "INVALID_CREDENTIALS", "message": "Invalid email or password."},
        )

    token = create_access_token(user["id"], user["email"])
    return {"token": token, "user": {"id": user["id"], "email": user["email"]}}


@app.get("/api/projects")
def get_projects(user: dict = Depends(get_current_user)):
    try:
        projects = list_projects()
        return {"projects": projects}
    except GCPError as e:
        raise HTTPException(status_code=_status_for(e.error_code), detail={"error": e.error_code, "message": str(e)})


@app.get("/api/history")
def get_history(user: dict = Depends(get_current_user)):
    try:
        analyses = get_analyses_for_user(user["id"])
        return {"analyses": analyses}
    except DatabaseError as e:
        raise HTTPException(status_code=_status_for(e.error_code), detail={"error": e.error_code, "message": str(e)})


@app.post("/api/analyze")
async def analyze_project(body: AnalyzeRequest, user: dict = Depends(get_current_user)):
    if not body.project_id or not body.project_id.strip():
        raise HTTPException(status_code=400, detail={"error": "INVALID_INPUT", "message": "project_id is required."})
    if not body.analysis_id or not body.analysis_id.strip():
        raise HTTPException(status_code=400, detail={"error": "INVALID_INPUT", "message": "analysis_id is required."})

    project_id = body.project_id.strip()
    analysis_id = body.analysis_id.strip()

    await progress_manager.send(analysis_id, "Fetching projects...")
    await progress_manager.send(analysis_id, f"Scanning resources in {project_id}...")

    try:
        resources = await asyncio.to_thread(scan_project_resources, project_id)
    except GCPError as e:
        await progress_manager.send(analysis_id, f"Error: {e}")
        raise HTTPException(status_code=_status_for(e.error_code), detail={"error": e.error_code, "message": str(e)})

    await progress_manager.send(analysis_id, "Analyzing costs with AI...")

    try:
        analysis = await asyncio.to_thread(analyze_resources, project_id, resources)
    except AIAnalyzerError as e:
        await progress_manager.send(analysis_id, f"Error: {e}")
        raise HTTPException(status_code=_status_for(e.error_code), detail={"error": e.error_code, "message": str(e)})

    await progress_manager.send(analysis_id, "Storing results...")

    issues = analysis.get("issues", [])
    try:
        record = await asyncio.to_thread(
            save_analysis,
            analysis_id,
            user["id"],
            project_id,
            len(resources),
            len(issues),
            analysis.get("estimated_total_savings", "Unknown"),
            analysis,
            "complete",
        )
    except DatabaseError as e:
        await progress_manager.send(analysis_id, f"Error: {e}")
        raise HTTPException(status_code=_status_for(e.error_code), detail={"error": e.error_code, "message": str(e)})

    await progress_manager.send(analysis_id, "Analysis complete")

    return {
        "analysis_id": str(record["id"]),
        "project_id": project_id,
        "resource_count": len(resources),
        "analysis": analysis,
    }


@app.websocket("/ws/progress/{analysis_id}")
async def progress_websocket(websocket: WebSocket, analysis_id: str):
    await progress_manager.connect(analysis_id, websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        await progress_manager.disconnect(analysis_id, websocket)


def _status_for(error_code: str) -> int:
    return {
        "GCLOUD_NOT_INSTALLED": 503,
        "NOT_AUTHENTICATED": 401,
        "PERMISSION_DENIED": 403,
        "API_NOT_ENABLED": 422,
        "PROJECT_NOT_FOUND": 404,
        "TIMEOUT": 504,
        "OPENAI_API_KEY_MISSING": 503,
        "OPENAI_API_ERROR": 502,
        "OPENAI_EMPTY_RESPONSE": 502,
        "OPENAI_PARSE_ERROR": 502,
        "DATABASE_URL_MISSING": 503,
        "DATABASE_ERROR": 500,
    }.get(error_code, 500)
