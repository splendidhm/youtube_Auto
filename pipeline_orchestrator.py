"""
Pipeline orchestrator enforcing scene-by-scene generation.
"""
from __future__ import annotations

from pathlib import Path
from typing import List, Optional, Protocol, Tuple

from pipeline_logging import PipelineStepError, log_pipeline_event
from video_maker import SceneProcessingResult, VideoMaker


class SceneProcessingInterface(Protocol):
    def generate_scene_video(self, scene: dict, bg_image_path: Optional[Path] = None) -> SceneProcessingResult: ...
    def merge_scene_clips(
        self,
        scene_results: List[SceneProcessingResult],
        audio_path: Optional[Path] = None,
        output_name: Optional[str] = None,
    ) -> str: ...


class PipelineOrchestrator:
    def __init__(self, video_processor: Optional[SceneProcessingInterface] = None):
        self.video_processor = video_processor or VideoMaker()

    def generate_video_from_scenes(
        self,
        script_data: dict,
        audio_path: Path,
        bg_image_path: Optional[Path] = None,
        output_name: Optional[str] = None,
    ) -> Tuple[str, List[str]]:
        scenes = script_data.get("scenes")
        if not isinstance(scenes, list) or not scenes:
            raise PipelineStepError("script_data['scenes'] is required; full script generation is not allowed")

        results: List[SceneProcessingResult] = []
        for scene in scenes:
            result = self.video_processor.generate_scene_video(scene, bg_image_path=bg_image_path)
            results.append(result)

        failures = [r for r in results if not r.success]
        if failures:
            raise PipelineStepError(f"Scene processing failed: scene={failures[0].scene_number}, error={failures[0].error}")

        clip_paths = [r.clip_path for r in results if r.clip_path]
        final_video_path = self.video_processor.merge_scene_clips(
            results,
            audio_path=audio_path,
            output_name=output_name,
        )
        log_pipeline_event(
            "ORCHESTRATOR_SCENE_VIDEO_COMPLETE",
            input_summary={"scene_count": len(scenes)},
            output_summary={"clip_count": len(clip_paths), "final_video_path": final_video_path},
        )
        return final_video_path, clip_paths
