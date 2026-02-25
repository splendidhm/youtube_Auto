"""
Scene-based video maker with service architecture.
"""
import json
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeoutError
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import List, Optional

import numpy as np
from moviepy.editor import AudioFileClip, ColorClip, CompositeVideoClip, ImageClip, VideoFileClip, concatenate_videoclips
from PIL import Image, ImageDraw, ImageFont

from config import BG_IMAGE_DEFAULT, DEV_MODE, VIDEO_DIR, VIDEO_FPS, VIDEO_HEIGHT, VIDEO_WIDTH
from logger import logger
from pipeline_logging import PipelineStepError, log_pipeline_event, pipeline_step_logger, summarize_value
from scene_prompt_optimizer import optimize_video_prompt


class VideoGenerationError(RuntimeError):
    pass


@dataclass
class SceneProcessingResult:
    scene_number: int
    clip_path: str | None
    duration_sec: float
    success: bool
    error: str | None = None


class VideoPromptService:
    @pipeline_step_logger("VIDEO_PROMPT_GENERATION")
    def generate_prompt(self, scene: dict) -> str:
        cinematic_prompt = optimize_video_prompt(scene)
        payload = {
            "scene_number": int(scene["scene_number"]),
            "narration": str(scene["narration"]).strip(),
            "visual_description": str(scene["visual_description"]).strip(),
            "duration_sec": float(scene["duration_sec"]),
            "format": "9:16",
            "fps": VIDEO_FPS,
            "optimized_prompt": cinematic_prompt,
        }
        prompt = json.dumps(payload, ensure_ascii=False)
        log_pipeline_event(
            "VIDEO_PROMPT_GENERATION_RESULT",
            input_summary={"scene_number": payload["scene_number"]},
            output_summary={
                "payload_summary": summarize_value(prompt),
                "optimized_prompt": summarize_value(cinematic_prompt),
            },
        )
        return prompt


class VideoAPIService:
    def __init__(self, timeout_sec: int = 60, retry_count: int = 2, backoff_base_sec: float = 1.0):
        self.timeout_sec = timeout_sec
        self.retry_count = retry_count
        self.backoff_base_sec = backoff_base_sec

    @pipeline_step_logger("VIDEO_API_REQUEST")
    def call_video_api(self, prompt: str) -> dict:
        last_error: Exception | None = None
        attempts = self.retry_count + 1
        for attempt in range(attempts):
            try:
                response = self._call_once_with_timeout(prompt)
                log_pipeline_event(
                    "VIDEO_API_RESPONSE",
                    input_summary={"attempt": attempt + 1, "timeout_sec": self.timeout_sec},
                    output_summary={"status": response.get("status"), "bytes_len": len(response.get("video_bytes", b""))},
                )
                return response
            except Exception as e:
                last_error = e
                if attempt < attempts - 1:
                    sleep_sec = self.backoff_base_sec * (2**attempt)
                    time.sleep(sleep_sec)
                else:
                    raise VideoGenerationError(f"Video API failed after retries: {e}") from e
        raise VideoGenerationError(f"Video API failed: {last_error}")

    def _call_once_with_timeout(self, prompt: str) -> dict:
        with ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(self._mock_video_api, prompt)
            try:
                return future.result(timeout=self.timeout_sec)
            except FutureTimeoutError as e:
                raise VideoGenerationError(f"Video API timeout > {self.timeout_sec}s") from e

    def _mock_video_api(self, prompt: str) -> dict:
        scene = json.loads(prompt)
        narration = scene.get("narration", "")
        visual = scene.get("visual_description", "")
        optimized_prompt = scene.get("optimized_prompt", "")
        duration = float(scene.get("duration_sec", 4))
        scene_number = int(scene.get("scene_number", 0))

        frame = self._render_frame(narration, visual, optimized_prompt=optimized_prompt)
        video_bytes = self._render_mp4_bytes(frame, duration)
        return {
            "status": "ok",
            "scene_number": scene_number,
            "duration_sec": duration,
            "video_bytes": video_bytes,
        }

    def _render_frame(self, narration: str, visual_description: str, optimized_prompt: str = "") -> Image.Image:
        canvas = Image.new("RGB", (VIDEO_WIDTH, VIDEO_HEIGHT), (28, 32, 48))
        draw = ImageDraw.Draw(canvas)
        try:
            title_font = ImageFont.truetype("malgun.ttf", 72)
            sub_font = ImageFont.truetype("malgun.ttf", 42)
        except Exception:
            title_font = ImageFont.load_default()
            sub_font = ImageFont.load_default()

        title = self._wrap_text(draw, narration, title_font, VIDEO_WIDTH - 120)
        sub = self._wrap_text(draw, visual_description, sub_font, VIDEO_WIDTH - 140)

        tb = draw.multiline_textbbox((0, 0), title, font=title_font, align="center", spacing=12)
        sb = draw.multiline_textbbox((0, 0), sub, font=sub_font, align="center", spacing=8)
        tw, th = tb[2] - tb[0], tb[3] - tb[1]
        sw, _ = sb[2] - sb[0], sb[3] - sb[1]
        tx = (VIDEO_WIDTH - tw) // 2
        ty = int(VIDEO_HEIGHT * 0.34)
        sx = (VIDEO_WIDTH - sw) // 2
        sy = ty + th + 36

        for dx in (-2, -1, 0, 1, 2):
            for dy in (-2, -1, 0, 1, 2):
                draw.multiline_text((tx + dx, ty + dy), title, font=title_font, fill=(0, 0, 0), align="center", spacing=12)
        draw.multiline_text((tx, ty), title, font=title_font, fill=(255, 255, 255), align="center", spacing=12)
        draw.multiline_text((sx, sy), sub, font=sub_font, fill=(225, 225, 225), align="center", spacing=8)
        if optimized_prompt:
            hint = optimized_prompt[:140]
            draw.text((36, VIDEO_HEIGHT - 60), hint, font=sub_font, fill=(180, 180, 180))
        return canvas

    def _render_mp4_bytes(self, frame: Image.Image, duration_sec: float) -> bytes:
        arr = np.array(frame)
        clip = ImageClip(arr).set_duration(duration_sec).set_fps(VIDEO_FPS)
        temp_path = None
        try:
            with tempfile.NamedTemporaryFile(delete=False, suffix=".mp4") as tmp:
                temp_path = Path(tmp.name)
            clip.write_videofile(
                str(temp_path),
                fps=VIDEO_FPS,
                codec="libx264",
                audio=False,
                logger=None,
            )
            return temp_path.read_bytes()
        finally:
            clip.close()
            if temp_path and temp_path.exists():
                temp_path.unlink(missing_ok=True)

    def _wrap_text(self, draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont, max_width: int) -> str:
        words = text.split()
        if not words:
            return text
        lines: List[str] = []
        cur = words[0]
        for w in words[1:]:
            test = f"{cur} {w}"
            if draw.textlength(test, font=font) <= max_width:
                cur = test
            else:
                lines.append(cur)
                cur = w
        lines.append(cur)
        return "\n".join(lines)


class VideoResponseValidator:
    @pipeline_step_logger("VIDEO_RESPONSE_VALIDATION")
    def validate(self, response: dict) -> bool:
        if not isinstance(response, dict):
            return False
        if response.get("status") != "ok":
            return False
        video_bytes = response.get("video_bytes")
        if not isinstance(video_bytes, (bytes, bytearray)) or len(video_bytes) == 0:
            return False
        return True


class VideoStorageService:
    def __init__(self, storage_dir: Path):
        self.storage_dir = storage_dir
        self.storage_dir.mkdir(parents=True, exist_ok=True)

    @pipeline_step_logger("VIDEO_STORAGE_SAVE")
    def save(self, video_bytes: bytes, scene_number: int) -> str:
        file_name = f"scene_{scene_number:02d}_{datetime.now().strftime('%H%M%S%f')}.mp4"
        path = self.storage_dir / file_name
        path.write_bytes(video_bytes)
        log_pipeline_event(
            "SAVED_FILE_PATH",
            input_summary={"step": "scene_storage", "scene_number": scene_number},
            output_summary={"path": str(path), "bytes_len": len(video_bytes)},
        )
        return str(path)


class FakeVideoGenerator:
    """
    DEV_MODE용 더미 비디오 생성기.
    Video API를 호출하지 않고 ColorClip 기반 mp4 bytes를 생성한다.
    """

    @pipeline_step_logger("FAKE_VIDEO_GENERATION")
    def generate_dummy_video_bytes(self, scene_number: int, duration_sec: float) -> bytes:
        # scene_number별로 색이 바뀌도록 간단한 deterministic color
        color = ((scene_number * 37) % 255, (scene_number * 67) % 255, (scene_number * 97) % 255)
        clip = ColorClip(size=(VIDEO_WIDTH, VIDEO_HEIGHT), color=color).set_duration(duration_sec).set_fps(VIDEO_FPS)
        temp_path = None
        try:
            with tempfile.NamedTemporaryFile(delete=False, suffix=".mp4") as tmp:
                temp_path = Path(tmp.name)
            clip.write_videofile(
                str(temp_path),
                fps=VIDEO_FPS,
                codec="libx264",
                audio=False,
                logger=None,
            )
            video_bytes = temp_path.read_bytes()
            log_pipeline_event(
                "FAKE_VIDEO_BYTES_READY",
                input_summary={"scene_number": scene_number, "duration_sec": duration_sec},
                output_summary={"bytes_len": len(video_bytes)},
            )
            return video_bytes
        finally:
            clip.close()
            if temp_path and temp_path.exists():
                temp_path.unlink(missing_ok=True)


class VideoMaker:
    def __init__(self):
        self.scene_clip_dir = VIDEO_DIR / "scene_clips"
        self.scene_clip_dir.mkdir(parents=True, exist_ok=True)
        self.prompt_service = VideoPromptService()
        self.api_service = VideoAPIService(timeout_sec=60, retry_count=2, backoff_base_sec=1.0)
        self.response_validator = VideoResponseValidator()
        self.storage_service = VideoStorageService(self.scene_clip_dir)
        self.fake_video_generator = FakeVideoGenerator()

    def create(
        self,
        audio_path: Path,
        script_data: dict,
        bg_image_path: Optional[Path] = None,
        output_name: Optional[str] = None,
    ) -> Optional[str]:
        try:
            scenes = script_data.get("scenes")
            if not isinstance(scenes, list) or not scenes:
                raise PipelineStepError("NEVER allow full script video generation: script_data['scenes'] required")
            results = self.generate_scene_videos(script_data, bg_image_path=bg_image_path)
            return self.merge_scene_clips(results, audio_path=audio_path, output_name=output_name)
        except Exception as e:
            logger.error(f"영상 생성 실패: {e}")
            return None

    @pipeline_step_logger("SCENE_VIDEO_GENERATION")
    def generate_scene_video(self, scene: dict, bg_image_path: Optional[Path] = None) -> SceneProcessingResult:
        required = {"scene_number", "narration", "visual_description", "duration_sec"}
        missing = [k for k in required if k not in scene]
        if missing:
            raise PipelineStepError(f"Invalid scene schema: missing {missing}")

        scene_number = int(scene["scene_number"])
        duration = float(scene["duration_sec"])
        if duration <= 0:
            raise PipelineStepError("Scene duration must be > 0")

        try:
            if DEV_MODE:
                video_bytes = self.fake_video_generator.generate_dummy_video_bytes(
                    scene_number=scene_number,
                    duration_sec=duration,
                )
                clip_path = self.storage_service.save(video_bytes, scene_number=scene_number)
            else:
                prompt = self.prompt_service.generate_prompt(scene)
                response = self.api_service.call_video_api(prompt)
                if not self.response_validator.validate(response):
                    raise VideoGenerationError("Invalid video API response")
                clip_path = self.storage_service.save(response["video_bytes"], scene_number=scene_number)
            return SceneProcessingResult(
                scene_number=scene_number,
                clip_path=clip_path,
                duration_sec=duration,
                success=True,
            )
        except Exception as e:
            return SceneProcessingResult(
                scene_number=scene_number,
                clip_path=None,
                duration_sec=duration,
                success=False,
                error=str(e),
            )

    @pipeline_step_logger("SCENE_LOOP")
    def generate_scene_videos(self, script_data: dict, bg_image_path: Optional[Path] = None) -> List[SceneProcessingResult]:
        scenes = script_data.get("scenes")
        if not isinstance(scenes, list) or not scenes:
            raise PipelineStepError("script_data.scenes is required")

        results: List[SceneProcessingResult] = []
        for scene in scenes:
            result = self.generate_scene_video(scene, bg_image_path=bg_image_path)
            results.append(result)

        failures = [r for r in results if not r.success]
        log_pipeline_event(
            "SCENE_LOOP_RESULT",
            input_summary={"scene_count": len(scenes)},
            output_summary={"clip_count": len([r for r in results if r.success]), "failure_count": len(failures)},
        )
        if failures:
            first = failures[0]
            raise PipelineStepError(f"Scene generation failed at scene {first.scene_number}: {first.error}")
        return results

    @pipeline_step_logger("MERGE_SCENE_CLIPS")
    def merge_scene_clips(
        self,
        scene_results: List[SceneProcessingResult],
        audio_path: Optional[Path] = None,
        output_name: Optional[str] = None,
    ) -> str:
        clip_paths = [r.clip_path for r in scene_results if r.success and r.clip_path]
        if not clip_paths:
            raise PipelineStepError("No scene clips to merge")

        if not output_name:
            output_name = f"video_{datetime.now().strftime('%Y%m%d_%H%M%S')}.mp4"
        output_path = VIDEO_DIR / output_name

        clips: List[VideoFileClip] = []
        audio_clip = None
        final = None
        try:
            clips = [VideoFileClip(path) for path in clip_paths]
            final = concatenate_videoclips(clips, method="compose")
            if audio_path and audio_path.exists():
                audio_clip = AudioFileClip(str(audio_path))
                if audio_clip.duration > final.duration:
                    audio_clip = audio_clip.subclip(0, final.duration)
                final = final.set_audio(audio_clip)

            final.write_videofile(
                str(output_path),
                fps=VIDEO_FPS,
                codec="libx264",
                audio_codec="aac",
                logger=None,
            )
            log_pipeline_event(
                "SAVED_FILE_PATH",
                input_summary={"step": "merge_scene_clips", "clip_count": len(clip_paths)},
                output_summary={"path": str(output_path)},
            )
            logger.success("영상 생성 완료")
            return str(output_path)
        finally:
            if final is not None:
                final.close()
            if audio_clip is not None:
                audio_clip.close()
            for clip in clips:
                clip.close()
