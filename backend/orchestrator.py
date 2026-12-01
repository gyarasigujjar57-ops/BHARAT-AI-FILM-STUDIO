"""Async orchestration for integrated film jobs and GPU workers."""
from __future__ import annotations

import asyncio
import os
from datetime import datetime, timezone
from typing import Any

import httpx

MAX_SCENE_CONCURRENCY = max(1, int(os.getenv("MAX_SCENE_CONCURRENCY", "4")))
WORKER_TIMEOUT = float(os.getenv("WORKER_TIMEOUT_SECONDS", "900"))
MAX_ATTEMPTS = max(1, int(os.getenv("WORKER_MAX_ATTEMPTS", "3")))
WORKER_ACTIVE: dict[str, int] = {}
WORKER_LOCK = asyncio.Lock()

def _now() -> str:
    return datetime.now(timezone.utc).isoformat()

async def _worker_for(workers: dict[str, dict], capability: str) -> tuple[str, dict] | None:
    candidates = [(name, worker) for name, worker in workers.items() if capability in worker.get("capabilities", [])]
    if not candidates:
        return None
    async with WORKER_LOCK:
        name, worker = min(candidates, key=lambda item: WORKER_ACTIVE.get(item[0], 0))
        WORKER_ACTIVE[name] = WORKER_ACTIVE.get(name, 0) + 1
    return name, worker

async def _call_worker(client: httpx.AsyncClient, job: dict, workers: dict[str, dict],
                       capability: str, payload: dict[str, Any]) -> dict[str, Any]:
    selected = await _worker_for(workers, capability)
    if selected is None:
        raise RuntimeError(f"No worker registered for capability: {capability}")
    worker_name, worker = selected
    url = worker["endpoint"].rstrip("/") + "/v1/execute"
    last_error = "worker did not return a result"
    try:
        for attempt in range(1, MAX_ATTEMPTS + 1):
            try:
                response = await client.post(
                    url,
                    json={
                        "protocol": "bharat-film-worker-v1",
                        "job_id": job["job_id"],
                        "project": {
                            "title": job["title"],
                            "target_minutes": job["target_minutes"],
                            "language": job["language"],
                            "style": job["style"],
                        },
                        **payload,
                    },
                    headers={"X-Bharat-Job-ID": job["job_id"]},
                )
                response.raise_for_status()
                data = response.json()
                if not isinstance(data, dict) or data.get("ok") is False:
                    raise RuntimeError(str(data.get("error", "invalid worker response")))
                return {"worker": worker_name, "attempt": attempt, "result": data}
            except (httpx.HTTPError, ValueError, RuntimeError) as exc:
                last_error = str(exc)
                if attempt < MAX_ATTEMPTS:
                    await asyncio.sleep(min(2 ** (attempt - 1), 8))
        raise RuntimeError(f"{worker_name}: {last_error}")
    finally:
        async with WORKER_LOCK:
            WORKER_ACTIVE[worker_name] = max(0, WORKER_ACTIVE.get(worker_name, 1) - 1)

async def run_job(job_id: str, jobs: dict, workers: dict) -> None:
    job = jobs.get(job_id)
    if not job:
        return
    job["status"] = "running"
    job["started_at"] = _now()
    job["message"] = "एकीकृत प्रोडक्शन शुरू हुआ।"
    outputs: dict[str, Any] = {}
    stages = job["pipeline"]["stages"]
    try:
        timeout = httpx.Timeout(WORKER_TIMEOUT, connect=20.0)
        limits = httpx.Limits(max_connections=MAX_SCENE_CONCURRENCY * 2)
        async with httpx.AsyncClient(timeout=timeout, limits=limits) as client:
            # Preferred path: one local no-key engine handles its own full pipeline.
            if any("full_film" in w.get("capabilities", []) for w in workers.values()):
                for stage in stages:
                    stage["status"] = "running"
                    stage["message"] = "Local AI Video Studio पूरी फिल्म बना रहा है।"
                response = await _call_worker(
                    client, job, workers, "full_film",
                    {"stage": "full_film", "script": job["script"],
                     "character_notes": job["character_notes"],
                     "visual_notes": job["visual_notes"]},
                )
                result = response["result"]
                final_url = result.get("video_url") or result.get("artifact_url")
                if not isinstance(final_url, str) or not final_url.startswith("https://"):
                    raise RuntimeError("Local engine ने final HTTPS video URL नहीं लौटाया।")
                outputs["full_film"] = result
                for stage in stages:
                    stage["status"] = "completed"
                    stage["progress"] = 100
                    stage["message"] = "Local engine में पूरा"
            else:
                for index, stage in enumerate(stages):
                    key = stage["key"]
                    capability = stage["worker_type"]
                    stage["status"] = "running"
                    stage["message"] = "Worker काम कर रहा है।"
                    job["message"] = stage["label"] + " चल रहा है।"
                    if key == "video_generation":
                        scenes = outputs.get("scene_breakdown", {}).get("scenes", [])
                        if not isinstance(scenes, list) or not scenes:
                            raise RuntimeError("Scene planner ने scenes की सूची नहीं लौटाई; video generation रोकी गई।")
                        semaphore = asyncio.Semaphore(MAX_SCENE_CONCURRENCY)
                        async def render_one(scene: dict, scene_index: int) -> dict:
                            async with semaphore:
                                return await _call_worker(
                                    client, job, workers, capability,
                                    {"stage": key, "scene_index": scene_index, "scene": scene,
                                     "continuity_bible": outputs.get("continuity_bible", {}),
                                     "reference_frames": outputs.get("keyframes", {})},
                                )
                        rendered = await asyncio.gather(
                            *(render_one(scene, i) for i, scene in enumerate(scenes)),
                            return_exceptions=True,
                        )
                        failures = [str(x) for x in rendered if isinstance(x, Exception)]
                        if failures:
                            raise RuntimeError(f"{len(failures)} scene(s) failed; first error: {failures[0]}")
                        outputs[key] = {"scene_results": rendered, "scene_count": len(rendered)}
                    else:
                        response = await _call_worker(
                            client, job, workers, capability,
                            {"stage": key, "script": job["script"],
                             "character_notes": job["character_notes"],
                             "visual_notes": job["visual_notes"],
                             "previous_outputs": outputs},
                        )
                        outputs[key] = response["result"]
                    stage["status"] = "completed"
                    stage["progress"] = 100
                    stage["message"] = "पूरा"
                    job["progress"] = int(((index + 1) / len(stages)) * 100)
                    job["updated_at"] = _now()

        final_output = outputs.get("full_film", outputs.get("final_export", {}))
        final_url = final_output.get("video_url") or final_output.get("artifact_url")
        if not isinstance(final_url, str) or not final_url.startswith("https://"):
            raise RuntimeError("Editor worker ने final HTTPS video_url या artifact_url नहीं दिया।")
        job["status"] = "completed"
        job["progress"] = 100
        job["message"] = "फिल्म export उपलब्ध है।"
        job["video_url"] = final_url
        job["outputs"] = outputs
        job["completed_at"] = _now()
    except Exception as exc:
        for stage in stages:
            if stage["status"] == "running":
                stage["status"] = "failed"
                stage["message"] = str(exc)[:500]
                break
        job["status"] = "failed"
        job["message"] = str(exc)[:1000]
        job["error"] = str(exc)[:1000]
        job["updated_at"] = _now()
