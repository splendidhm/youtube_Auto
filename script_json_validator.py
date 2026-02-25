from __future__ import annotations

from typing import Any


def _is_non_empty_str(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _word_count(text: str) -> int:
    return len([w for w in text.strip().split() if w])


def validate_script_json(data: dict) -> bool:
    """
    Validate required schema:
    - title
    - hook
    - scenes[]
      - scene_number
      - narration
      - visual_description
      - duration_sec

    Scene rules:
    - 5~8 scenes
    - narration max 15 words
    - duration 3~5 sec per scene
    """
    if not isinstance(data, dict):
        return False

    if not _is_non_empty_str(data.get("title")):
        return False
    if not _is_non_empty_str(data.get("hook")):
        return False

    scenes = data.get("scenes")
    if not isinstance(scenes, list):
        return False
    if not (5 <= len(scenes) <= 8):
        return False

    for i, scene in enumerate(scenes, start=1):
        if not isinstance(scene, dict):
            return False

        required = ("scene_number", "narration", "visual_description", "duration_sec")
        if any(key not in scene for key in required):
            return False

        if not isinstance(scene["scene_number"], int):
            return False
        if scene["scene_number"] != i:
            return False

        narration = scene["narration"]
        visual = scene["visual_description"]
        duration_sec = scene["duration_sec"]

        if not _is_non_empty_str(narration):
            return False
        if not _is_non_empty_str(visual):
            return False
        if _word_count(narration) > 15:
            return False
        if not isinstance(duration_sec, (int, float)):
            return False
        if not (3 <= float(duration_sec) <= 5):
            return False

    return True
