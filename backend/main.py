"""BHARAT AI FILM STUDIO unified production API."""
from datetime import datetime, timezone
import hmac
import os
from uuid import uuid4
from fastapi import BackgroundTasks, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field
from production_pipeline import make_pipeline, worker_coverage
from orchestrator import run_job

app = FastAPI(title="BHARAT AI FILM STUDIO", version="0.3.0")
JOBS: dict[str, dict] = {}
WORKERS: dict[str, dict] = {}

class JobRequest(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    script: str = Field(min_length=20, max_length=200_000)
    target_minutes: int = Field(default=20, ge=1, le=120)
    style: str = "live_action"
    language: str = "hi"
    character_notes: str = Field(default="", max_length=20_000)
    visual_notes: str = Field(default="", max_length=20_000)

@app.get("/health")
def health():
    return {"ok": True, "service": "bharat-ai-film-studio", "registered_workers": len(WORKERS)}

@app.get("/v1/capabilities")
def capabilities():
    coverage = worker_coverage(WORKERS)
    full_film_ready = any("full_film" in w.get("capabilities", []) for w in WORKERS.values())
    return {
        "single_app": True,
        "integrated_pipeline": True,
        "video_generation_ready": not coverage["missing_capabilities"],
        "execution_mode": "local_full_film_engine" if full_film_ready else "stage_workers",
        "registered_workers": list(WORKERS.keys()),
        **coverage,
        "pipeline_stages": 11,
        "note": "Readiness requires a registered GPU engine and installed model weights; API keys are not used by the local engine bridge."
    }

@app.post("/v1/workers/register")
def register_worker(payload: dict, x_worker_registration_token: str = Header(default="")):
    expected_token = os.getenv("WORKER_REGISTRATION_TOKEN", "")
    if not expected_token or not hmac.compare_digest(x_worker_registration_token, expected_token):
        raise HTTPException(401, "Valid worker registration token required")
    name = str(payload.get("name", "")).strip()
    endpoint = str(payload.get("endpoint", "")).strip()
    capabilities = payload.get("capabilities", [])
    if not name or not endpoint.startswith("https://"):
        raise HTTPException(400, "Worker name and HTTPS endpoint are required")
    allowed = {"director", "continuity", "image", "video", "audio", "lipsync", "editor", "quality", "full_film"}
    if not isinstance(capabilities, list) or not capabilities or not all(isinstance(x, str) and x in allowed for x in capabilities):
        raise HTTPException(400, "Worker capabilities must be a non-empty string array")
    WORKERS[name] = {
        "endpoint": endpoint,
        "capabilities": sorted(set(capabilities)),
        "registered_at": datetime.now(timezone.utc).isoformat()
    }
    return {"registered": True, "name": name, "capabilities": WORKERS[name]["capabilities"]}

@app.post("/v1/jobs", status_code=202)
def create_job(request: JobRequest, background_tasks: BackgroundTasks):
    job_id = str(uuid4())
    pipeline = make_pipeline(request.target_minutes)
    coverage = worker_coverage(WORKERS)
    ready = not coverage["missing_capabilities"]
    JOBS[job_id] = {
        "job_id": job_id,
        "title": request.title,
        "target_minutes": request.target_minutes,
        "style": request.style,
        "language": request.language,
        "script": request.script,
        "character_notes": request.character_notes,
        "visual_notes": request.visual_notes,
        "status": "queued" if ready else "waiting_for_gpu_workers",
        "progress": 0,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "message": "एकीकृत प्रोडक्शन जॉब बन गया।" if ready else "Generation के लिए GPU worker अभी register नहीं है।",
        "pipeline": pipeline,
        "worker_coverage": coverage,
    }
    if ready:
        background_tasks.add_task(run_job, job_id, JOBS, WORKERS)
    return {k: v for k, v in JOBS[job_id].items() if k not in ("script", "character_notes", "visual_notes")}

@app.get("/v1/jobs/{job_id}")
def get_job(job_id: str):
    if job_id not in JOBS:
        raise HTTPException(404, "Job not found")
    job = JOBS[job_id]
    return {k: v for k, v in job.items() if k not in ("script", "character_notes", "visual_notes")}

@app.get("/v1/jobs/{job_id}/pipeline")
def get_job_pipeline(job_id: str):
    if job_id not in JOBS:
        raise HTTPException(404, "Job not found")
    job = JOBS[job_id]
    return {"job_id": job_id, **job["pipeline"], "worker_coverage": job["worker_coverage"]}

@app.get("/v1/jobs")
def list_jobs():
    return [
        {"job_id": j["job_id"], "title": j["title"], "status": j["status"], "progress": j["progress"]}
        for j in JOBS.values()
    ]
