"""
Cinematic scene prompt optimizer.
"""
from __future__ import annotations

from typing import Any, Dict


DEFAULTS = {
    "subject": "cinematic main subject",
    "action": "performing a clear action",
    "camera_movement": "slow dolly in",
    "lighting": "soft cinematic lighting",
    "style": "ultra detailed cinematic film look",
    "environment": "immersive scene environment",
    "mood": "dramatic and engaging mood",
}


def _clean(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def _truncate(text: str, max_len: int = 300) -> str:
    if len(text) <= max_len:
        return text
    return text[: max_len - 3].rstrip() + "..."


def optimize_video_prompt(scene_data: Dict[str, Any]) -> str:
    """
    Build a cinematic prompt that always includes:
    - subject
    - action
    - camera movement
    - lighting
    - style
    - environment
    - mood
    Missing fields are auto-filled with defaults.
    Max length: 300 chars.
    """
    subject = _clean(scene_data.get("subject")) or _clean(scene_data.get("narration")) or DEFAULTS["subject"]
    action = _clean(scene_data.get("action")) or _clean(scene_data.get("visual_description")) or DEFAULTS["action"]
    camera_movement = _clean(scene_data.get("camera_movement")) or DEFAULTS["camera_movement"]
    lighting = _clean(scene_data.get("lighting")) or DEFAULTS["lighting"]
    style = _clean(scene_data.get("style")) or DEFAULTS["style"]
    environment = _clean(scene_data.get("environment")) or DEFAULTS["environment"]
    mood = _clean(scene_data.get("mood")) or DEFAULTS["mood"]

    prompt = (
        f"subject: {subject}; "
        f"action: {action}; "
        f"camera movement: {camera_movement}; "
        f"lighting: {lighting}; "
        f"style: {style}; "
        f"environment: {environment}; "
        f"mood: {mood}"
    )
    return _truncate(prompt, max_len=300)
