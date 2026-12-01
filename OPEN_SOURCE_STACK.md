# Open-source production stack

This is a curated integration plan for one BHARAT AI FILM STUDIO project. These repositories are upstream engines/libraries, not separate apps for the end user. They are not all bundled into the Android APK and are not all wired to production workers yet.

| Production role | Candidate project | Intended use | Current integration status |
|---|---|---|---|
| Workflow/runtime | [ComfyUI](https://github.com/Comfy-Org/ComfyUI) | Run image/video/audio model graphs on GPU workers | Adapter added; exported workflows and model weights still required |
| Video generation | [Wan2.1](https://github.com/Wan-Video/Wan2.1) | Text/image-to-video scenes | Candidate model; not installed or benchmarked here |
| Video generation | [LTX-Video](https://github.com/Lightricks/LTX-Video) | Alternative video generation engine | Candidate model; not installed or benchmarked here |
| Video generation | [LTX-2](https://github.com/Lightricks/LTX-2) | Newer video/audio generation research | Candidate model; verify current hardware and license requirements |
| Distributed inference | [FastVideo](https://github.com/hao-ai-lab/FastVideo) | Optimize supported video inference across GPU hardware | Research/integration candidate; no live worker configured |
| Lip sync | [MuseTalk](https://github.com/TMElyralab/MuseTalk) | Audio-driven talking-face/lip-sync stage | Candidate; not connected to a worker |
| Speech recognition | [Whisper](https://github.com/openai/whisper) | Speech transcription and subtitle timing | Candidate; not connected |
| Text-to-speech | [Kokoro](https://github.com/hexgrad/kokoro) | Dialogue voice synthesis | Candidate; voice/usage rights must be checked |
| Video assembly | [FFmpeg](https://github.com/FFmpeg/FFmpeg) | Join clips, encode, mix audio and export | Backend/editor worker must call it; not yet deployed |
| Frame interpolation | [RIFE](https://github.com/hzwer/ECCV2022-RIFE) | Optional frame-rate interpolation | Optional post-processing candidate |

## Integration rules

1. Use one Android APK and one project/job API. Do not ship a separate APK for each model.
2. Keep model engines behind the worker protocol in backend/WORKER_PROTOCOL.md.
3. Prefer a model only after checking repository activity, model card, hardware requirements, and the exact code/model/dataset licenses.
4. Never assume a GitHub repository includes downloadable weights or free GPU compute.
5. Do not advertise a 20-minute film in two hours until a full end-to-end run is measured on the actual worker fleet.
6. Keep the same character reference images, identity descriptors, wardrobe, locations, and scene metadata in the continuity data passed to every scene worker.
7. The editor/export worker must return a durable video URL before a job can be marked completed.

## Cost and speed reality

Open-source code may be free to use under its license. GPU time, persistent storage, bandwidth, model hosting, and always-on worker uptime are separate resources. Public free notebook/compute quotas can stop, change, or be unavailable. Parallel scene workers improve throughput only when real GPU workers are online and their capacity is sufficient.
