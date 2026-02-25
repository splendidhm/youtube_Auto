# 유튜브 쇼츠 자동 생성 프로그램

Python으로 구현된 유튜브 쇼츠 영상 자동 생성 및 업로드 시스템입니다.

## 🎯 주요 기능

- **자동 주제 생성**: AI를 활용한 쇼츠용 주제 자동 생성
- **대본 생성**: 주제 기반 쇼츠 대본 자동 작성
- **음성 생성**: TTS를 활용한 자연스러운 음성 생성
- **영상 제작**: 배경 이미지 + 자막 + 음성 자동 합성
- **썸네일 생성**: 자동 썸네일 이미지 생성
- **자동 업로드**: YouTube Data API를 통한 자동 업로드

## 📁 프로젝트 구조

```
youtube_Auto/
 ├─ config.py              # API 키 및 설정값
 ├─ topic_generator.py     # 쇼츠 주제 생성
 ├─ script_generator.py    # 쇼츠 대본 생성
 ├─ tts.py                 # 음성 생성 (mp3)
 ├─ video_maker.py         # 영상 + 자막 생성
 ├─ thumbnail.py           # 썸네일 이미지 생성
 ├─ uploader.py            # 유튜브 쇼츠 업로드
 ├─ scheduler.py           # 실행 스케줄 관리
 ├─ logger.py              # 로그 기록
 ├─ main.py                # 전체 파이프라인 실행
 ├─ data/
 │   ├─ topics.json        # 생성된 주제 기록
 │   └─ history.json       # 업로드 이력
 ├─ assets/
 │   ├─ bg_images/         # 배경 이미지
 │   └─ fonts/             # 폰트 파일
 └─ output/
     ├─ videos/            # 생성된 영상
     ├─ audio/             # 생성된 음성
     └─ thumbnails/        # 생성된 썸네일
```

## 🚀 설치 및 설정

### 1. 의존성 설치

```bash
pip install -r requirements.txt
```

### 2. FFmpeg 설치

영상 편집을 위해 FFmpeg가 필요합니다.

- **Windows**: [FFmpeg 다운로드](https://ffmpeg.org/download.html) 후 PATH에 추가
- **Mac**: `brew install ffmpeg`
- **Linux**: `sudo apt-get install ffmpeg`

### 3. API 키 설정

`config.py` 파일을 수정하거나 환경 변수로 설정:

```bash
# Windows PowerShell
$env:OPENAI_API_KEY="your-openai-api-key"
$env:ELEVENLABS_API_KEY="your-elevenlabs-api-key"
$env:YOUTUBE_CLIENT_ID="your-youtube-client-id"
$env:YOUTUBE_CLIENT_SECRET="your-youtube-client-secret"
$env:YOUTUBE_REFRESH_TOKEN="your-youtube-refresh-token"

# Linux/Mac
export OPENAI_API_KEY="your-openai-api-key"
export ELEVENLABS_API_KEY="your-elevenlabs-api-key"
export YOUTUBE_CLIENT_ID="your-youtube-client-id"
export YOUTUBE_CLIENT_SECRET="your-youtube-client-secret"
export YOUTUBE_REFRESH_TOKEN="your-youtube-refresh-token"
```

또는 `.env` 파일 생성:

```
OPENAI_API_KEY=your-openai-api-key
ELEVENLABS_API_KEY=your-elevenlabs-api-key
YOUTUBE_CLIENT_ID=your-youtube-client-id
YOUTUBE_CLIENT_SECRET=your-youtube-client-secret
YOUTUBE_REFRESH_TOKEN=your-youtube-refresh-token
```

### 4. YouTube API 설정

1. [Google Cloud Console](https://console.cloud.google.com/)에서 프로젝트 생성
2. YouTube Data API v3 활성화
3. OAuth 2.0 클라이언트 ID 생성
4. `client_secrets.json` 파일을 프로젝트 루트에 저장
5. 첫 실행 시 브라우저에서 인증 진행

### 5. 배경 이미지 추가 (선택)

`assets/bg_images/` 폴더에 배경 이미지를 추가하세요.
기본 이미지가 없으면 단색 배경이 사용됩니다.

## 💻 사용 방법

### 기본 실행 (업로드 포함)

```bash
python main.py
```

### 테스트 모드 (업로드 없이 영상만 생성)

```bash
python main.py --no-upload
```

### UI 실행 (PyQt5)

```bash
python ui_app.py
```

- 주제/대본 입력값이 비어있으면 자동 생성
- 대본을 직접 입력하면 입력 대본으로 바로 TTS/영상 생성
- UI에서 `대본 프롬프트 생성`, `영상 프롬프트 생성` 버튼으로
  직접 작성용 프롬프트를 만들고 `output/prompts/`에 저장 가능

### 스케줄러 모드 (자동 실행)

```bash
python main.py --schedule
```

매일 오전 9시에 자동 실행됩니다. (`config.py`에서 시간 변경 가능)

### Windows 작업 스케줄러 연동

1. 작업 스케줄러 열기
2. 기본 작업 만들기
3. 프로그램/스크립트: `python`
4. 인수 추가: `C:\cursor\youtube_Auto\main.py`
5. 시작 위치: `C:\cursor\youtube_Auto`
6. 트리거: 매일 원하는 시간

## ⚙️ 설정 커스터마이징

`config.py` 파일에서 다음 설정을 변경할 수 있습니다:

- **영상 크기**: `VIDEO_WIDTH`, `VIDEO_HEIGHT`
- **자막 스타일**: `SUBTITLE_FONT_SIZE`, `SUBTITLE_FONT_COLOR` 등
- **TTS 속도**: `TTS_SPEED`
- **스케줄 시간**: `SCHEDULE_HOUR`, `SCHEDULE_MINUTE`
- **영상 길이**: `VIDEO_DURATION_MIN`, `VIDEO_DURATION_MAX`

## 📝 로그

로그는 `logs/youtube_auto.log` 파일에 저장됩니다.

## 🔧 문제 해결

### FFmpeg 오류
- FFmpeg가 설치되어 있고 PATH에 추가되었는지 확인
- `ffmpeg -version` 명령어로 확인

### TTS 오류
- ElevenLabs API 키 확인
- gTTS 폴백 사용 시 인터넷 연결 확인

### YouTube 업로드 오류
- `client_secrets.json` 파일 확인
- OAuth 인증 완료 확인
- YouTube API 할당량 확인

### 한글 폰트 오류
- Windows: `malgun.ttf` (맑은 고딕) 사용
- 다른 OS: `config.py`에서 폰트 경로 수정

## 📄 라이선스

이 프로젝트는 개인 사용 목적으로 제작되었습니다.

## 🤝 기여

버그 리포트 및 기능 제안은 이슈로 등록해주세요.
