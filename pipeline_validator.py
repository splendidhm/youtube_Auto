"""
Pipeline health checker.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Iterable

from script_json_validator import validate_script_json


class PipelineValidationError(RuntimeError):
    """Raised when pipeline validation fails."""


class PipelineValidator:
    def validate_script(self, script_data: Dict[str, Any]) -> bool:
        """
        Script checks:
        - JSON valid
        - scenes count >= 5
        """
        if not isinstance(script_data, dict):
            raise PipelineValidationError("Script must be dict")

        if not validate_script_json(script_data):
            raise PipelineValidationError("Script JSON invalid")

        scenes = script_data.get("scenes")
        if not isinstance(scenes, list) or len(scenes) < 5:
            raise PipelineValidationError("Scenes count must be >= 5")

        return True

    def validate_scenes(self, scenes: Iterable[Dict[str, Any]]) -> bool:
        """
        Scene checks:
        - prompt exists
        - duration valid
        """
        if scenes is None:
            raise PipelineValidationError("Scenes missing")

        for idx, scene in enumerate(scenes, start=1):
            if not isinstance(scene, dict):
                raise PipelineValidationError(f"Scene {idx}: invalid format")

            prompt = scene.get("optimized_prompt") or scene.get("prompt")
            if not isinstance(prompt, str) or not prompt.strip():
                raise PipelineValidationError(f"Scene {idx}: prompt missing")

            duration = scene.get("duration_sec")
            if not isinstance(duration, (int, float)) or float(duration) <= 0:
                raise PipelineValidationError(f"Scene {idx}: invalid duration")

        return True

    def validate_video_file(self, video_path: str | Path) -> bool:
        """
        Video checks:
        - file exists
        - file size > 0
        """
        path = Path(video_path)
        if not path.exists():
            raise PipelineValidationError(f"Video file not found: {path}")
        if path.stat().st_size <= 0:
            raise PipelineValidationError(f"Video file is empty: {path}")
        return True

    def validate_pipeline(self, script_data: Dict[str, Any], video_path: str | Path) -> bool:
        """
        Full pipeline checks:
        - script
        - scene
        - final video
        """
        self.validate_script(script_data)
        self.validate_scenes(script_data.get("scenes", []))
        self.validate_video_file(video_path)
        return True
