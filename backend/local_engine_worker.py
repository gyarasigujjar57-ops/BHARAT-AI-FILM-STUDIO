"""Bridge to the vendored AI Video Studio local-GPU backend.

This adapter does not use provider API keys. Run it on the same GPU host as the
vendored AI Video Studio backend. The Android APK continues to talk only to the
BHARAT backend; this worker runs the entire film as one delegated job.
"""
from __future__ import annotations

import os
import asyncio
from pathlib import Path
from typing import AsyncIterator

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse

ENGINE_URL = os.getenv("AI_VIDEO_STUDIO_URL", "http://127.0.0.1:7860").rstrip("/")
PUBLIC_BASE_URL = os.getenv("BHARAT_WORKER_PUBLIC_URL", "").rstrip("/")
WORKER_NAME = os.getenv("BHARAT_WORKER_NAME", "bharat-local-video-studio")
POLL_SECONDS = float(os.getenv("AI_VIDEO_POLL_SECONDS", "5"))
MAX_WAIT_SECONDS = int(os.getenv("AI_VIDEO_MAX_WAIT_SECONDS", "86400"))
ARTIFACTS: dict[str, str] = {}

app = FastAPI(title="BHARAT Local AI Video Studio Bridge", version="1.0.0")


@app.get("/health")
async def health():
    async with httpx.AsyncClient(timeout=10) as client:
        response = await client.get(f"{ENGINE_URL}/system/health")
        response.raise_for_status()
    return {"ok": True, "worker": WORKER_NAME, "engine": "AI Video Studio"}


@app.get("/capabilities")
async def capabilities():
    return {"worker": WORKER_NAME, "capabilities": ["full_film"], "api_keys_required": False}


@app.post("/v1/execute")
async def execute(payload: dict):
    if payload.get("protocol") != "bharat-film-worker-v1" or payload.get("stage") != "full_film":
        raise HTTPException(400, "This bridge accepts only full_film jobs using bharat-film-worker-v1")
    project = payload.get("project") or {}
    script = str(payload.get("script") or "").strip()
    if len(script) < 20:
        raise HTTPException(400, "A script with at least 20 characters is required")
    target_minutes = int(project.get("target_minutes", 20))
    if not 1 <= target_minutes <= 120:
        raise HTTPException(400, "target_minutes must be between 1 and 120")

    # AI Video Studio owns the full local pipeline (script -> scenes -> video,
    # voice, music, captions and final MP4). Do not call separate stage workers.
    num_scenes = max(1, min(1440, target_minutes * 12))
    body = {
        "name": str(project.get("title") or "BHARAT AI Film")[:120],
        "topic": str(project.get("title") or "BHARAT AI Film")[:200],
        "script": script,
        "voice": "af_sarah",
        "num_scenes": num_scenes,
        "skill_id": "cinematic",
    }
    timeout = httpx.Timeout(60, connect=15)
    async with httpx.AsyncClient(timeout=timeout) as client:
        try:
            created = await client.post(f"{ENGINE_URL}/projects/", json=body)
            created.raise_for_status()
            project_id = created.json()["id"]
            started = await client.post(
                f"{ENGINE_URL}/generation/start",
                json={"project_id": project_id, "render_opts": {
                    "subtitles": True, "music": True, "interpolation": True,
                    "upscaling": False, "consistency": "schnell"
                }},
            )
            started.raise_for_status()
            queue_id = started.json()["queue_item_id"]
        except (httpx.HTTPError, KeyError, ValueError) as exc:
            raise HTTPException(502, f"AI Video Studio could not start the render: {exc}")

        deadline = asyncio.get_running_loop().time() + MAX_WAIT_SECONDS
        while asyncio.get_running_loop().time() < deadline:
            await asyncio.sleep(POLL_SECONDS)
            try:
                queue_response = await client.get(f"{ENGINE_URL}/generation/queue")
                queue_response.raise_for_status()
                items = queue_response.json()
                item = next((x for x in items if x.get("id") == queue_id), None)
                if item is not None:
                    continue
                history_response = await client.get(f"{ENGINE_URL}/generation/history", params={"limit": 100})
                history_response.raise_for_status()
                history = history_response.json()
                finished = next((x for x in history if x.get("id") == queue_id), None)
                if finished and finished.get("status") == "error":
                    raise HTTPException(502, f"Local video render failed: {finished.get('error_message') or 'unknown error'}")
                if finished and finished.get("status") == "done":
                    project_response = await client.get(f"{ENGINE_URL}/projects/{project_id}")
                    project_response.raise_for_status()
                    project_data = project_response.json()
                    if not project_data.get("final_path"):
                        raise HTTPException(502, "Render ended but AI Video Studio has no final video path")
                    ARTIFACTS[project_id] = project_id
                    if not PUBLIC_BASE_URL:
                        raise HTTPException(500, "Set BHARAT_WORKER_PUBLIC_URL to this worker's HTTPS base URL")
                    return {
                        "ok": True,
                        "worker": WORKER_NAME,
                        "engine": "AI Video Studio",
                        "engine_project_id": project_id,
                        "artifact_url": f"{PUBLIC_BASE_URL}/v1/artifacts/{project_id}",
                        "video_url": f"{PUBLIC_BASE_URL}/v1/artifacts/{project_id}",
                        "note": "Rendered by local models on the connected GPU host; no model-provider API key used."
                    }
            except httpx.HTTPError as exc:
                raise HTTPException(502, f"Could not read local render status: {exc}")
        raise HTTPException(504, f"Local render exceeded {MAX_WAIT_SECONDS} seconds")


@app.get("/v1/artifacts/{project_id}")
async def artifact(project_id: str):
    if project_id not in ARTIFACTS:
        raise HTTPException(404, "Artifact not found on this worker")
    async def stream() -> AsyncIterator[bytes]:
        async with httpx.AsyncClient(timeout=None) as client:
            async with client.stream("GET", f"{ENGINE_URL}/projects/{project_id}/download") as response:
                response.raise_for_status()
                async for chunk in response.aiter_bytes():
                    yield chunk
    return StreamingResponse(stream(), media_type="video/mp4", headers={
        "Content-Disposition": f'attachment; filename="bharat-film-{project_id}.mp4"'
    })
