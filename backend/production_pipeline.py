"""Single-project production orchestration for BHARAT AI FILM STUDIO.

This module defines one end-to-end job graph. It does not claim to render media:
rendering only becomes available when a compatible GPU worker is connected.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from math import ceil
from typing import Any

PIPELINE = [
    ("script_analysis", "स्क्रिप्ट विश्लेषण", "director"),
    ("scene_breakdown", "सीन और शॉट प्लान", "director"),
    ("continuity_bible", "चेहरा, कपड़े और लोकेशन निरंतरता", "continuity"),
    ("keyframes", "सीन रेफरेंस और की-फ्रेम", "image"),
    ("video_generation", "लाइव-एक्शन वीडियो सीन", "video"),
    ("dialogue_audio", "डायलॉग और आवाज़", "audio"),
    ("lip_sync", "लिप-सिंक", "lipsync"),
    ("sound_design", "बैकग्राउंड म्यूज़िक और साउंड", "audio"),
    ("assembly", "एडिटिंग और सीन जोड़ना", "editor"),
    ("quality_check", "क्वालिटी और निरंतरता जाँच", "quality"),
    ("final_export", "अंतिम वीडियो एक्सपोर्ट", "editor"),
]

@dataclass
class Stage:
    key: str
    label: str
    worker_type: str
    status: str = "waiting"
    progress: int = 0
    message: str = "इस चरण के लिए worker की प्रतीक्षा है।"

def make_pipeline(target_minutes: int) -> dict[str, Any]:
    # Planning estimate only; it is not a promise of generation speed.
    estimated_clips = ceil(target_minutes * 60 / 5)
    stages = [asdict(Stage(key, label, worker_type)) for key, label, worker_type in PIPELINE]
    return {
        "mode": "single_integrated_production",
        "target_minutes": target_minutes,
        "planning_clip_count_at_5_seconds": estimated_clips,
        "stages": stages,
        "overall_status": "waiting_for_gpu_workers",
        "note": "यह एकीकृत pipeline plan है। वास्तविक generation के लिए compatible GPU workers और model weights जरूरी हैं।",
    }

def worker_coverage(workers: dict[str, dict]) -> dict[str, list[str]]:
    available = set()
    for worker in workers.values():
        available.update(worker.get("capabilities", []))
    required = {kind for _, _, kind in PIPELINE}
    return {
        "available_capabilities": sorted(available),
        "missing_capabilities": sorted(required - available),
    }
