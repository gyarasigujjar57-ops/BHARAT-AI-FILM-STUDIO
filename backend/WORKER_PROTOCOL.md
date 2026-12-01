# BHARAT AI FILM STUDIO — Worker Protocol

The Android app remains one APK. Heavy AI models run on a GPU host, not inside the APK.

## Preferred no-provider-key mode: full_film

The repository includes the AI Video Studio source as a pinned Git submodule at `vendor/ai-video-studio`. Run its local FastAPI engine on the GPU host, then run `local_engine_worker.py` beside it. The bridge exposes `POST /v1/execute` and advertises the single capability `full_film`; the main orchestrator then delegates one complete film job to it instead of expecting eight separately hosted workers.

Configure:
- `AI_VIDEO_STUDIO_URL=http://127.0.0.1:7860`
- `BHARAT_WORKER_PUBLIC_URL=https://YOUR-WORKER-HOST`
- `BHARAT_WORKER_NAME=bharat-local-video-studio`

Register the HTTPS worker endpoint at the main API's `/v1/workers/register` with capability `["full_film"]` and header `X-Worker-Registration-Token`. The main API must have `WORKER_REGISTRATION_TOKEN` set. This registration token protects the worker control plane; it is not an AI provider API key.

## Stage-worker mode

Alternatively, workers may implement the individual capabilities:
`director`, `continuity`, `image`, `video`, `audio`, `lipsync`, `editor`, and `quality`.
They receive `POST /v1/execute` and must return JSON. The final editor must return a durable HTTPS `video_url` or `artifact_url`.

## Security and operational limits

- Keep the AI Video Studio engine port 7860 private; do not expose it directly to the public internet.
- Expose only the worker behind HTTPS and firewall restrictions.
- Local models require model downloads, disk, RAM, GPU, electricity and time.
- No provider API key is required by the local bridge. No free GPU compute is supplied by this repository.
- The worker's render is not verified until tested on the actual GPU host.
