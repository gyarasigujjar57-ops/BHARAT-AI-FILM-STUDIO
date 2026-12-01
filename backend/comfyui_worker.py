"""ComfyUI-backed worker adapter.

Run this service beside a ComfyUI server on a GPU host. Export ComfyUI API
workflows as JSON templates and configure one template per capability. Templates
must contain the placeholder strings documented in WORKER_PROTOCOL.md.
"""
from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path
from urllib.parse import urlencode
from typing import Any

import httpx
from fastapi import FastAPI, HTTPException

COMFYUI_URL = os.getenv("COMFYUI_URL", "http://127.0.0.1:8188").rstrip("/")
COMFYUI_PUBLIC_URL = os.getenv("COMFYUI_PUBLIC_URL", "").rstrip("/")
WORKFLOW_DIR = Path(os.getenv("BHARAT_WORKFLOW_DIR", "./workflows"))
CAPABILITY_FILES = json.loads(os.getenv("BHARAT_CAPABILITY_WORKFLOWS", "{}"))
WORKER_NAME = os.getenv("BHARAT_WORKER_NAME", "comfyui-gpu-worker")
POLL_SECONDS = float(os.getenv("COMFYUI_POLL_SECONDS", "2"))
MAX_WAIT_SECONDS = int(os.getenv("COMFYUI_MAX_WAIT_SECONDS", "1800"))

app = FastAPI(title="BHARAT AI ComfyUI Worker", version="1.0.0")


def _replace(value: Any, replacements: dict[str, str]) -> Any:
    if isinstance(value, dict):
        return {k: _replace(v, replacements) for k, v in value.items()}
    if isinstance(value, list):
        return [_replace(v, replacements) for v in value]
    if isinstance(value, str):
        for token, replacement in replacements.items():
            value = value.replace(token, replacement)
    return value


STAGE_CAPABILITY = {
    "script_analysis": "director", "scene_breakdown": "director",
    "continuity_bible": "continuity", "keyframes": "image",
    "video_generation": "video", "dialogue_audio": "audio",
    "lip_sync": "lipsync", "sound_design": "audio",
    "assembly": "editor", "quality_check": "quality", "final_export": "editor",
}


def _prompt_text(payload: dict) -> str:
    scene = payload.get("scene", {})
    return chr(10).join([
        str(payload.get("script", "")),
        str(payload.get("character_notes", "")),
        str(payload.get("visual_notes", "")),
        json.dumps(scene, ensure_ascii=False),
        json.dumps(payload.get("previous_outputs", {}), ensure_ascii=False),
        json.dumps(payload.get("continuity_bible", {}), ensure_ascii=False),
        json.dumps(payload.get("reference_frames", {}), ensure_ascii=False),
    ]).strip()

@app.get("/health")
async def health():
    return {"ok": True, "worker": WORKER_NAME, "comfyui": COMFYUI_URL}


@app.get("/capabilities")
async def capabilities():
    return {"worker": WORKER_NAME, "capabilities": sorted({STAGE_CAPABILITY[s] for s in CAPABILITY_FILES if s in STAGE_CAPABILITY}), "configured_stages": sorted(CAPABILITY_FILES.keys())}


@app.post("/v1/execute")
async def execute(payload: dict):
    stage = str(payload.get("stage", ""))
    workflow_name = CAPABILITY_FILES.get(stage)
    if not workflow_name:
        raise HTTPException(400, f"No workflow configured for stage: {stage}")
    workflow_path = (WORKFLOW_DIR / workflow_name).resolve()
    if WORKFLOW_DIR.resolve() not in workflow_path.parents:
        raise HTTPException(400, "Invalid workflow path")
    if not workflow_path.is_file():
        raise HTTPException(404, f"Workflow template not found: {workflow_name}")

    try:
        workflow = json.loads(workflow_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise HTTPException(500, f"Cannot load workflow template: {exc}")
    prompt_text = _prompt_text(payload)
    replacements = {
        "__BHARAT_PROMPT__": prompt_text,
        "__BHARAT_SCENE__": json.dumps(payload.get("scene", {}), ensure_ascii=False),
        "__BHARAT_JOB_ID__": str(payload.get("job_id", "")),
        "__BHARAT_SCENE_INDEX__": str(payload.get("scene_index", "")),
        "__BHARAT_NEGATIVE_PROMPT__": "blurry, distorted, inconsistent character, duplicate limbs, text artifacts",
    }
    workflow = _replace(workflow, replacements)

    async with httpx.AsyncClient(timeout=30) as client:
        try:
            queued = await client.post(f"{COMFYUI_URL}/prompt", json={"prompt": workflow})
            queued.raise_for_status()
            prompt_id = queued.json().get("prompt_id")
            if not prompt_id:
                raise RuntimeError("ComfyUI did not return prompt_id")
            deadline = asyncio.get_running_loop().time() + MAX_WAIT_SECONDS
            while asyncio.get_running_loop().time() < deadline:
                await asyncio.sleep(POLL_SECONDS)
                history_response = await client.get(f"{COMFYUI_URL}/history/{prompt_id}")
                history_response.raise_for_status()
                history = history_response.json().get(prompt_id)
                if history:
                    status = history.get("status", {})
                    if status.get("status_str") == "error":
                        raise RuntimeError("ComfyUI workflow failed; inspect ComfyUI server logs")
                    if status.get("completed") or status.get("status_str") == "success":
                        outputs = history.get("outputs", {})
                        media_url = None
                        if COMFYUI_PUBLIC_URL:
                            for media_key in ("videos", "gifs", "images"):
                                found = None
                                for node_output in outputs.values():
                                    files = node_output.get(media_key, []) if isinstance(node_output, dict) else []
                                    if files:
                                        found = files[0]
                                        break
                                if found:
                                    query = urlencode({
                                        "filename": found.get("filename", ""),
                                        "subfolder": found.get("subfolder", ""),
                                        "type": found.get("type", "output"),
                                    })
                                    media_url = f"{COMFYUI_PUBLIC_URL}/view?{query}"
                                    break
                        result = {
                            "ok": True,
                            "worker": WORKER_NAME,
                            "stage": stage,
                            "prompt_id": prompt_id,
                            "comfyui_outputs": outputs,
                        }
                        if media_url:
                            result["asset_url"] = media_url
                            if stage == "final_export" and media_key == "videos":
                                result["artifact_url"] = media_url
                        return result
            raise TimeoutError(f"ComfyUI task timed out after {MAX_WAIT_SECONDS} seconds")
        except (httpx.HTTPError, ValueError, RuntimeError, TimeoutError) as exc:
            raise HTTPException(502, str(exc))
