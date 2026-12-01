"""BHARAT AI FILM STUDIO API starter.
This API validates and records production requests. It does not pretend to generate
video until a real GPU worker adapter is installed and registered.
"""
from datetime import datetime, timezone
from uuid import uuid4
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(title="BHARAT AI FILM STUDIO API", version="0.1.0")
JOBS: dict[str, dict] = {}
WORKERS: dict[str, dict] = {}

class JobRequest(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    script: str = Field(min_length=20, max_length=200_000)
    target_minutes: int = Field(default=20, ge=1, le=120)
    style: str = "live_action"
    language: str = "hi"

@app.get("/health")
def health():
    return {"ok": True, "service": "bharat-film-studio-api", "gpu_workers": len(WORKERS)}

@app.get("/v1/capabilities")
def capabilities():
    return {
        "video_generation_ready": bool(WORKERS),
        "registered_workers": list(WORKERS.keys()),
        "supported_target_minutes": [5, 10, 20, 60],
        "note": "No generation provider is active until a real worker registers."
    }

@app.post("/v1/workers/register")
def register_worker(payload: dict):
    name = str(payload.get("name", "")).strip()
    endpoint = str(payload.get("endpoint", "")).strip()
    if not name or not endpoint.startswith("https://"):
        raise HTTPException(400, "Worker name and HTTPS endpoint are required")
    WORKERS[name] = {"endpoint": endpoint, "registered_at": datetime.now(timezone.utc).isoformat()}
    return {"registered": True, "name": name}

@app.post("/v1/jobs", status_code=202)
def create_job(request: JobRequest):
    job_id = str(uuid4())
    ready = bool(WORKERS)
    JOBS[job_id] = {
        "job_id": job_id, "title": request.title, "target_minutes": request.target_minutes,
        "style": request.style, "language": request.language,
        "status": "waiting_for_gpu_worker" if not ready else "queued",
        "progress": 0, "created_at": datetime.now(timezone.utc).isoformat(),
        "message": "Request saved. No GPU worker is registered yet." if not ready else "Queued for registered worker."
    }
    return JOBS[job_id]

@app.get("/v1/jobs/{job_id}")
def get_job(job_id: str):
    if job_id not in JOBS:
        raise HTTPException(404, "Job not found")
    return JOBS[job_id]

@app.get("/v1/jobs")
def list_jobs():
    return list(JOBS.values())
