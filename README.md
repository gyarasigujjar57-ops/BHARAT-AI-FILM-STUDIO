# BHARAT AI FILM STUDIO

**एक Android APK, एक backend और एक integrated film-production workflow.**

## Local no-API-key video engine added

The open-source [AI Video Studio](https://github.com/06pratyush/ai-video-pipeline) project is pinned into this repository as a Git submodule:

- Path: `vendor/ai-video-studio`
- Upstream commit: `82d12cd17e6c00b9da6d2f1b853a9ae1023e2c42`
- Upstream application code license: MIT
- Clone this repository with submodules: `git clone --recurse-submodules https://github.com/gyarasigujjar57-ops/BHARAT-AI-FILM-STUDIO.git`

The new `backend/local_engine_worker.py` bridge connects the main BHARAT backend to the submodule's local FastAPI engine. It delegates one complete film job to the local engine and returns a streamed MP4 artifact. This local mode does not require the user to provide a model-provider API key.

**Important:** the submodule is source code, not bundled model weights or a free hosted GPU. The upstream project documents NVIDIA GPU, at least 8 GB VRAM, 16 GB RAM and about 45 GB free disk as minimum practical requirements. Model downloads, electricity, compute and hosting remain necessary. The Android APK does not run the large video models by itself.

Setup instructions: [backend/LOCAL_ENGINE_SETUP.md](backend/LOCAL_ENGINE_SETUP.md).

## Existing BHARAT app and pipeline

- Android app submits one production job.
- Main backend tracks job status and pipeline stages.
- Local full-film mode delegates to AI Video Studio.
- Alternative distributed-worker mode supports director, continuity, image, video, audio, lip-sync, editor and quality workers.
- Final jobs are not marked complete without an HTTPS MP4 artifact URL.

## Build APK

Open the repository's **Actions** tab. When **Build Android APK** succeeds, download the `bharat-ai-film-studio-debug-apk` artifact from that run.

## Backend

From `backend/`:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000
```

The main API docs are available at `/docs`. Deploy it behind HTTPS. Worker registration requires the backend's `WORKER_REGISTRATION_TOKEN`; this is an internal security token, not an AI provider key.

## Honest status

Source linkage and the backend bridge code are committed. The worker still must be installed and run on a compatible GPU host, the model weights must be downloaded, and a real end-to-end render must pass before this can be called production-ready. The GitHub Actions APK build cannot verify GPU rendering. A 20-minute film in two hours for ₹0 is not a verified capability.
