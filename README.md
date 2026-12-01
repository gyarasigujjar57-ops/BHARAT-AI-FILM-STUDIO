# BHARAT AI FILM STUDIO

An Android-first control app and backend starter for orchestrating an AI live-action film workflow.

## Current repository status

This is the first source-code scaffold, not a finished AI movie generator. It contains:
- Android Kotlin + Jetpack Compose starter app.
- FastAPI backend with health, capability, job submission and job status endpoints.
- GitHub Actions workflow that builds a debug APK and uploads it as an artifact.
- An explicit worker-registration boundary for future GPU providers.

## Build APK

Open the repository's **Actions** tab and run **Build Android APK**, or push a change to the Android source. When the workflow succeeds, download the `bharat-ai-film-studio-debug-apk` artifact from that workflow run.

## Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000
```

The API is documented at `/docs`. Deploy behind HTTPS before using it from the Android app.

## Important limitations

No free GPU provider is bundled or guaranteed. No video model is currently wired to the job queue. Until a real GPU worker adapter is deployed and registered, submitted jobs are saved with `waiting_for_gpu_worker`; no film is generated. The Android screen currently accepts a script and submits it to the backend. It is not yet a finished production app.

The requested 20-minute live-action film in two hours at zero cost is a performance target, not a verified capability. Public GitHub source code does not provide GPU compute.

## Planned integration points

- Scene planner and continuity bible.
- GPU worker adapters for licensed Wan / LTX workflows.
- Parallel scene queue, retry and checkpointing.
- Dialogue, TTS, lip-sync, subtitles and sound design.
- FFmpeg assembly, QC and final export.
- Persistent job storage, authentication, notifications and project history.

Review every model, checkpoint, dataset and dependency license before public or commercial deployment.
