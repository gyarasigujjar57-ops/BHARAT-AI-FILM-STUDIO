# Local AI Video Studio engine (no provider API keys)

The source is pinned as a Git submodule at `vendor/ai-video-studio`:
`https://github.com/06pratyush/ai-video-pipeline`

This is source integration, not an Android model bundle. The heavy models run on a separate GPU host. The referenced project documents an NVIDIA GPU with at least 8 GB VRAM, 16 GB RAM and about 45 GB free disk as its minimum usable configuration. CPU-only video rendering is not practical. Model weights are downloaded from their upstream sources on first setup.

## Start the engine

1. Clone this repository including submodules: `git clone --recurse-submodules https://github.com/gyarasigujjar57-ops/BHARAT-AI-FILM-STUDIO.git`
2. Follow the pinned submodule's setup instructions in `vendor/ai-video-studio/README.md` to install its local models and dependencies.
3. On the GPU host, start the AI Video Studio FastAPI backend on port 7860 using its documented launcher / backend entry point.
4. In this repository's `backend/`, install the main backend requirements plus `httpx` (already included), then run:
   `uvicorn local_engine_worker:app --host 0.0.0.0 --port 9000`
5. Set `AI_VIDEO_STUDIO_URL=http://127.0.0.1:7860` and `BHARAT_WORKER_PUBLIC_URL=https://YOUR-WORKER-HOST`. The worker must be reachable from the main BHARAT backend over HTTPS.
6. Register the worker with the main BHARAT API using capability `full_film` and the configured worker registration token.

The bridge sends the script to the local engine, starts one complete render, polls its queue, and exposes the final MP4 through a streaming artifact route. The Android APK remains the single user-facing app.

## Honest limits

- No model-provider API key is used by this bridge.
- This does not provide free GPU compute, electricity, storage or network hosting.
- Do not expose the local engine's port 7860 directly to the public internet. Put the worker behind HTTPS and restrict access.
- The bridge is a first integration adapter. It must be exercised on the actual GPU host; the GitHub Actions build cannot prove model rendering works.
- Long renders can take many hours. The worker's default timeout is 24 hours.
- Model licences differ. The bridge selects the upstream project's `schnell` consistency mode; still review the licences of all installed model weights before commercial use.
