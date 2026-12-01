# BHARAT AI FILM STUDIO

**एक Android APK, एक ऐप, एक integrated production workflow.** यूज़र को अलग-अलग AI apps या अलग-अलग APK चलाने की जरूरत नहीं होगी। Android app एक ही project/job बनाएगा और backend उसी job के अंदर पूरी production pipeline coordinate करेगा।

## Integrated production pipeline

1. Script analysis and scene breakdown
2. Character/location continuity bible
3. Reference frames and keyframes
4. Live-action video scene generation
5. Dialogue and voice generation
6. Lip-sync
7. Music and sound design
8. Editing and assembly
9. Quality checks and retries (worker implementation pending)
10. Final export

Backend planning graph and API are connected. Android UI now accepts script, character notes and visual-continuity notes, then submits one production job.

## Build APK

Open the repository's **Actions** tab. When **Build Android APK** succeeds, download the `bharat-ai-film-studio-debug-apk` artifact from that run.

## Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000
```

API docs are available at `/docs`. Deploy behind HTTPS before connecting the Android app.

## Worker deployment\n\nSee [backend/WORKER_PROTOCOL.md](backend/WORKER_PROTOCOL.md) for the worker contract and ComfyUI adapter. The backend now dispatches one integrated job through registered workers, retries failed calls, and runs scene video tasks concurrently with a configurable limit. A final job is marked completed only when the editor returns a final video URL.\n\nRun the main API with `uvicorn main:app --host 0.0.0.0 --port 8000` from `backend/`. Run a ComfyUI adapter beside a GPU-backed ComfyUI instance with `uvicorn comfyui_worker:app --host 0.0.0.0 --port 9000` after configuring API-format workflow templates.\n\n## Honest implementation status

- **Integrated app/job design:** present in this repository.
- **Pipeline orchestration graph:** present; exposes all major production stages as one job.
- **Actual AI video/audio generation:** not connected yet. A GPU worker must implement the worker contract and provide licensed model weights.
- **Parallel scene dispatch and retry orchestration:** implemented in backend code, but not yet validated against a live GPU worker.\n- **Persistent storage, user accounts, worker authentication, and a hosted download service:** not yet implemented. The editor must provide a durable HTTPS video URL.
- **Free GPU availability:** not guaranteed by GitHub or public APIs.

The requested 20-minute film in two hours for ₹0 remains a target, not a verified capability. A single APK does not mean all model weights and GPU compute can run inside an ordinary Android phone. The app can stay unified while backend workers run the heavy models.

Review model, checkpoint, dataset and dependency licenses before public or commercial deployment.
