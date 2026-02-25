"""
메인 실행 파일 - 전체 파이프라인 실행
"""
import json
from pathlib import Path
from datetime import datetime
from topic_generator import TopicGenerator
from script_generator import ScriptGenerator
from tts import TTSGenerator
from video_maker import VideoMaker
from pipeline_orchestrator import PipelineOrchestrator
from thumbnail import ThumbnailGenerator
from uploader import YouTubeUploader
from logger import logger
from config import HISTORY_FILE

class YouTubeShortsPipeline:
    """유튜브 쇼츠 자동 생성 파이프라인"""
    
    def __init__(self):
        self.topic_generator = TopicGenerator()
        self.script_generator = ScriptGenerator()
        self.tts_generator = TTSGenerator()
        self.video_maker = VideoMaker()
        self.pipeline_orchestrator = PipelineOrchestrator(self.video_maker)
        self.thumbnail_generator = ThumbnailGenerator()
        self.uploader = YouTubeUploader()
    
    def run(
        self,
        upload: bool = True,
        forced_topic: str | None = None,
        forced_script: str | None = None,
        progress_callback=None,
    ):
        """
        전체 파이프라인 실행
        
        Args:
            upload: True면 유튜브에 업로드, False면 영상만 생성
        """
        logger.info("파이프라인 시작")
        
        try:
            # 1. 주제 생성
            self._notify("Step 1: topic generation", progress_callback)
            topic = (forced_topic or "").strip() or self.topic_generator.generate()
            if not topic:
                topic = self.topic_generator.get_random_topic()
            if not topic:
                self._notify("ERROR: topic failed", progress_callback)
                return False
            self._notify("topic ok", progress_callback)
            
            # 2. 대본 생성
            self._notify("Step 2: script generation", progress_callback)
            if forced_script and forced_script.strip():
                script_data = self.script_generator.from_text(forced_script.strip())
            else:
                script_data = self.script_generator.generate(topic)
            if not script_data:
                self._notify("ERROR: script failed", progress_callback)
                return False
            self.script_generator.save_script(script_data["full_script"])
            self._notify("script ok", progress_callback)
            
            # 3. 음성 생성
            self._notify("Step 3: audio generation", progress_callback)
            audio_path = self.tts_generator.generate(script_data['full_script'])
            if not audio_path:
                self._notify("ERROR: audio failed", progress_callback)
                return False
            self._notify("audio ok", progress_callback)
            
            # 4. 영상 생성
            self._notify("Step 4: video generation", progress_callback)
            video_path, clip_paths = self.pipeline_orchestrator.generate_video_from_scenes(
                script_data=script_data,
                audio_path=Path(audio_path),
            )
            if not video_path:
                self._notify("ERROR: video failed", progress_callback)
                return False
            self._notify(f"video ok ({len(clip_paths)} clips)", progress_callback)
            
            # 5. 썸네일 생성
            self._notify("Step 5: thumbnail generation", progress_callback)
            thumbnail_path = self.thumbnail_generator.create(
                topic=topic,
                key_phrase=topic.split('?')[0] if '?' in topic else topic
            )
            if thumbnail_path:
                self._notify("thumbnail ok", progress_callback)
            else:
                self._notify("thumbnail skipped", progress_callback)
            
            # 6. 유튜브 업로드
            video_id = None
            if upload:
                self._notify("Step 6: upload", progress_callback)
                video_id = self.uploader.upload_shorts(
                    video_path=video_path,
                    topic=topic,
                    thumbnail_path=thumbnail_path
                )
                if video_id:
                    self._notify("upload ok", progress_callback)
                else:
                    self._notify("upload failed", progress_callback)
            else:
                self._notify("upload skipped", progress_callback)
            
            # 7. 이력 저장
            self._notify("Step 7: save history", progress_callback)
            self._save_history(topic, video_path, video_id)
            self._notify("history ok", progress_callback)
            
            self._notify("Pipeline completed", progress_callback)
            return True
            
        except Exception as e:
            self._notify(f"ERROR: {str(e)}", progress_callback)
            logger.error(f"파이프라인 실행 중 오류: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return False

    def _notify(self, message: str, callback=None):
        print(message)
        if callback:
            callback(message)
    
    def _save_history(self, topic: str, video_path: Path, video_id: str = None):
        """실행 이력 저장"""
        try:
            history = []
            if HISTORY_FILE.exists():
                with open(HISTORY_FILE, 'r', encoding='utf-8') as f:
                    history = json.load(f)
            
            entry = {
                'timestamp': datetime.now().isoformat(),
                'topic': topic,
                'video_path': str(video_path),
                'video_id': video_id,
                'uploaded': video_id is not None
            }
            
            history.append(entry)
            
            with open(HISTORY_FILE, 'w', encoding='utf-8') as f:
                json.dump(history, f, ensure_ascii=False, indent=2)
            
            logger.success("이력 저장 완료")
            
        except Exception as e:
            logger.warning(f"이력 저장 실패: {e}")


def main():
    """메인 함수"""
    import argparse
    
    parser = argparse.ArgumentParser(description='유튜브 쇼츠 자동 생성 프로그램')
    parser.add_argument('--no-upload', action='store_true', help='업로드 없이 영상만 생성')
    parser.add_argument('--schedule', action='store_true', help='스케줄러 모드로 실행')
    parser.add_argument('--ui', action='store_true', help='PyQt5 UI 실행')
    
    args = parser.parse_args()
    
    if args.ui:
        from ui_app import main as ui_main
        ui_main()
        return

    pipeline = YouTubeShortsPipeline()
    
    if args.schedule:
        # 스케줄러 모드
        from scheduler import Scheduler
        scheduler = Scheduler(pipeline.run)
        scheduler.schedule_daily()
        scheduler.start()
    else:
        # 즉시 실행
        pipeline.run(upload=not args.no_upload)


if __name__ == "__main__":
    main()
