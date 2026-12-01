# BHARAT AI FILM STUDIO — Worker Protocol v1

The Android app remains one APK. Workers are backend services, not separate user-facing apps. A GPU machine can host ComfyUI plus this adapter; multiple machines can register different capability sets.

## Required backend capabilities

The pipeline uses these exact capability names:

- `director`: analyse script and return a structured scene plan.
- `continuity`: create a character/location/wardrobe continuity bible.
- `image`: generate reference frames and keyframes.
- `video`: render each scene. The orchestrator dispatches scene jobs concurrently, bounded by `MAX_SCENE_CONCURRENCY`.
- `audio`: dialogue, voice and sound design.
- `lipsync`: align generated dialogue audio to character video.
- `editor`: assemble, mix and export the final film.
- `quality`: inspect scenes and continuity.

A worker registers with `POST /v1/workers/register`:

```json
{
  "name": "gpu-video-01",
  "endpoint": "https://worker.example.net",
  "capabilities": ["video"]
}
```

Set WORKER_REGISTRATION_TOKEN on the main API and send it as X-Worker-Registration-Token when registering a worker. The endpoint must implement `POST /v1/execute`. Requests include `protocol=bharat-film-worker-v1`, `job_id`, `project`, `stage`, and stage inputs. Return JSON such as:

```json
{"ok": true, "asset_url": "https://files.example.net/scene-001.mp4", "metadata": {}}
```

Return `{"ok": false, "error": "..." }` for a failed task. The orchestrator retries each task up to `WORKER_MAX_ATTEMPTS` and runs scene renders in parallel up to `MAX_SCENE_CONCURRENCY`.

## ComfyUI adapter

Run `python -m pip install -r requirements.txt`, then set:

- `COMFYUI_URL`: ComfyUI server URL reachable from the adapter.
- `BHARAT_WORKFLOW_DIR`: directory containing exported ComfyUI API-format workflow JSON files.
- `BHARAT_CAPABILITY_WORKFLOWS`: JSON object mapping pipeline stage names to workflow filenames, for example `{"video_generation":"wan_video_api.json","keyframes":"image_api.json"}`.
- `BHARAT_WORKER_NAME`: unique worker name.

The API workflow templates can use these text placeholders: `__BHARAT_PROMPT__`, `__BHARAT_SCENE__`, `__BHARAT_JOB_ID__`, `__BHARAT_SCENE_INDEX__`, and `__BHARAT_NEGATIVE_PROMPT__`. Put placeholders in the appropriate text input nodes when exporting the workflow in ComfyUI API format.

Start with `uvicorn comfyui_worker:app --host 0.0.0.0 --port 9000`. Register the HTTPS reverse-proxy URL with the main backend. Configure only capabilities for which valid model workflows and model weights are installed.

## Important limitations

This adapter submits workflows to ComfyUI; it does not download models, create workflow graphs, supply GPU compute, or guarantee a particular rendering speed. The workflow JSON must match installed ComfyUI nodes and model versions. Use separate GPU hosts for parallel scene rendering. Keep worker endpoints private behind HTTPS and firewall rules. Do not expose ComfyUI's port directly to the public internet.

The final `editor` worker must return a durable `video_url` or `artifact_url`. A completed ComfyUI prompt alone is not proof that a finished film is available.
