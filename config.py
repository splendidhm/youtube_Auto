"""
설정 파일 - API 키 및 전역 설정값 관리
"""
import os
from pathlib import Path

# 프로젝트 루트 경로
PROJECT_ROOT = Path(__file__).parent

# 데이터 디렉토리
DATA_DIR = PROJECT_ROOT / "data"
TOPICS_FILE = DATA_DIR / "topics.json"
HISTORY_FILE = DATA_DIR / "history.json"

# 에셋 디렉토리
ASSETS_DIR = PROJECT_ROOT / "assets"
BG_IMAGES_DIR = ASSETS_DIR / "bg_images"
FONTS_DIR = ASSETS_DIR / "fonts"

# 출력 디렉토리
OUTPUT_DIR = PROJECT_ROOT / "output"
VIDEO_DIR = OUTPUT_DIR / "videos"
AUDIO_DIR = OUTPUT_DIR / "audio"
THUMBNAIL_DIR = OUTPUT_DIR / "thumbnails"
SCRIPT_DIR = OUTPUT_DIR / "scripts"
PROMPT_DIR = OUTPUT_DIR / "prompts"

# 디렉토리 생성
for dir_path in [DATA_DIR, ASSETS_DIR, BG_IMAGES_DIR, FONTS_DIR, 
                 OUTPUT_DIR, VIDEO_DIR, AUDIO_DIR, THUMBNAIL_DIR, SCRIPT_DIR, PROMPT_DIR]:
    dir_path.mkdir(parents=True, exist_ok=True)

# ========== API 설정 ==========
# 개발 모드 (True면 외부 Video API 스킵)
DEV_MODE = os.getenv("DEV_MODE", "false").strip().lower() in {"1", "true", "yes", "on"}

# OpenAI API (주제/대본 생성용)
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = "gpt-4o-mini"  # 또는 "gpt-3.5-turbo"

# Claude API (대안)
CLAUDE_API_KEY = os.getenv("CLAUDE_API_KEY", "")

# ElevenLabs TTS API
ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY", "")
ELEVENLABS_VOICE_ID = "21m00Tcm4TlvDq8ikWAM"  # 기본 음성 ID (Rachel)

# YouTube Data API v3
YOUTUBE_CLIENT_ID = os.getenv("YOUTUBE_CLIENT_ID", "")
YOUTUBE_CLIENT_SECRET = os.getenv("YOUTUBE_CLIENT_SECRET", "")
YOUTUBE_REFRESH_TOKEN = os.getenv("YOUTUBE_REFRESH_TOKEN", "")

# ========== 영상 설정 ==========
VIDEO_WIDTH = 1080
VIDEO_HEIGHT = 1920  # 9:16 비율
VIDEO_FPS = 30
VIDEO_DURATION_MIN = 20  # 최소 20초
VIDEO_DURATION_MAX = 40  # 최대 40초

# 자막 설정
SUBTITLE_FONT_SIZE = 80
SUBTITLE_FONT_COLOR = "white"
SUBTITLE_STROKE_COLOR = "black"
SUBTITLE_STROKE_WIDTH = 3
SUBTITLE_POSITION = ("center", "center")

# 배경 이미지 설정
BG_IMAGE_DEFAULT = BG_IMAGES_DIR / "default.jpg"

# ========== TTS 설정 ==========
TTS_SPEED = 1.1  # 음성 속도 (1.0 = 기본, 1.1 = 약간 빠름)
TTS_OUTPUT_FORMAT = "mp3"
TTS_SAMPLE_RATE = 22050

# ========== 쇼츠 설정 ==========
SHORTS_TITLE_PREFIX = ""  # 제목 앞에 붙일 텍스트
SHORTS_DESCRIPTION_TEMPLATE = """
{description}

#shorts #유튜브쇼츠 #재미있는영상 #흥미로운팁
"""
SHORTS_TAGS = ["shorts", "유튜브쇼츠", "재미있는영상", "흥미로운팁", "팁"]

# ========== 로깅 설정 ==========
LOG_LEVEL = "INFO"
LOG_FILE = PROJECT_ROOT / "logs" / "youtube_auto.log"

# 로그 디렉토리 생성
LOG_FILE.parent.mkdir(parents=True, exist_ok=True)

# ========== 스케줄러 설정 ==========
SCHEDULE_HOUR = 9  # 매일 오전 9시 실행
SCHEDULE_MINUTE = 0
