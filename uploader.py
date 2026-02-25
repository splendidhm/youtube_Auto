"""
유튜브 업로드 모듈 - YouTube Data API v3를 사용한 쇼츠 업로드
"""
import os
from pathlib import Path
from typing import Optional, List
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from googleapiclient.errors import HttpError
from config import (
    YOUTUBE_CLIENT_ID, YOUTUBE_CLIENT_SECRET, YOUTUBE_REFRESH_TOKEN,
    SHORTS_TITLE_PREFIX, SHORTS_DESCRIPTION_TEMPLATE, SHORTS_TAGS
)
from logger import logger

# YouTube API 스코프
SCOPES = ['https://www.googleapis.com/auth/youtube.upload']

class YouTubeUploader:
    """유튜브 업로더"""
    
    def __init__(self):
        self.service = None
        self._authenticate()
    
    def _authenticate(self):
        """YouTube API 인증"""
        creds = None
        token_file = Path(__file__).parent / "token.json"
        
        # 기존 토큰 로드
        if token_file.exists():
            try:
                creds = Credentials.from_authorized_user_file(str(token_file), SCOPES)
            except Exception as e:
                logger.warning(f"토큰 로드 실패: {e}")
        
        # 토큰이 없거나 만료된 경우
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                try:
                    creds.refresh(Request())
                except Exception as e:
                    logger.warning(f"토큰 갱신 실패: {e}")
                    creds = None
            
            # OAuth 플로우 시작
            if not creds:
                client_secrets_file = Path(__file__).parent / "client_secrets.json"
                
                if not client_secrets_file.exists():
                    logger.error("client_secrets.json 파일이 없습니다. YouTube API 인증을 설정해주세요.")
                    return
                
                flow = InstalledAppFlow.from_client_secrets_file(
                    str(client_secrets_file), SCOPES
                )
                creds = flow.run_local_server(port=0)
            
            # 토큰 저장
            with open(token_file, 'w') as token:
                token.write(creds.to_json())
        
        # YouTube API 서비스 빌드
        try:
            self.service = build('youtube', 'v3', credentials=creds)
            logger.info("YouTube API 인증 완료")
        except Exception as e:
            logger.error(f"YouTube API 서비스 빌드 실패: {e}")
    
    def upload(
        self,
        video_path: Path,
        title: str,
        description: str = "",
        tags: List[str] = None,
        category_id: str = "22",  # People & Blogs
        privacy_status: str = "public"  # public, unlisted, private
    ) -> Optional[str]:
        """
        영상 업로드
        
        Args:
            video_path: 업로드할 영상 파일 경로
            title: 영상 제목 (#shorts 자동 추가)
            description: 영상 설명
            tags: 태그 리스트
            category_id: 카테고리 ID
            privacy_status: 공개 설정
        
        Returns:
            업로드된 영상의 YouTube ID
        """
        if not self.service:
            logger.error("YouTube API 인증이 완료되지 않았습니다.")
            return None
        
        if not video_path.exists():
            logger.error(f"영상 파일을 찾을 수 없습니다: {video_path}")
            return None
        
        # 제목에 #shorts 추가 (없는 경우)
        if "#shorts" not in title.lower():
            title = f"{title} #shorts"
        
        if SHORTS_TITLE_PREFIX:
            title = f"{SHORTS_TITLE_PREFIX} {title}"
        
        # 설명 템플릿 적용
        if not description:
            description = SHORTS_DESCRIPTION_TEMPLATE.format(description=title)
        
        # 태그 설정
        if tags is None:
            tags = SHORTS_TAGS
        
        # 메타데이터
        body = {
            'snippet': {
                'title': title,
                'description': description,
                'tags': tags,
                'categoryId': category_id
            },
            'status': {
                'privacyStatus': privacy_status,
                'selfDeclaredMadeForKids': False
            }
        }
        
        # 미디어 파일 업로드
        media = MediaFileUpload(
            str(video_path),
            chunksize=-1,
            resumable=True,
            mimetype='video/*'
        )
        
        try:
            logger.info(f"영상 업로드 시작: {title}")
            
            insert_request = self.service.videos().insert(
                part=','.join(body.keys()),
                body=body,
                media_body=media
            )
            
            # 업로드 실행
            response = None
            while response is None:
                status, response = insert_request.next_chunk()
                if status:
                    progress = int(status.progress() * 100)
                    logger.info(f"업로드 진행률: {progress}%")
            
            video_id = response['id']
            logger.success(f"영상 업로드 완료! Video ID: {video_id}")
            logger.info(f"영상 URL: https://www.youtube.com/watch?v={video_id}")
            
            return video_id
            
        except HttpError as e:
            logger.error(f"YouTube 업로드 실패: {e}")
            return None
        except Exception as e:
            logger.error(f"업로드 중 오류 발생: {e}")
            return None
    
    def upload_shorts(
        self,
        video_path: Path,
        topic: str,
        thumbnail_path: Optional[Path] = None
    ) -> Optional[str]:
        """
        쇼츠 영상 업로드 (편의 메서드)
        
        Args:
            video_path: 영상 파일 경로
            topic: 주제 (제목으로 사용)
            thumbnail_path: 썸네일 이미지 경로 (선택)
        
        Returns:
            업로드된 영상의 YouTube ID
        """
        title = topic
        description = f"{topic}에 대한 흥미로운 이야기입니다.\n\n{SHORTS_DESCRIPTION_TEMPLATE.format(description=topic)}"
        
        video_id = self.upload(video_path, title, description)
        
        # 썸네일 업로드
        if video_id and thumbnail_path and thumbnail_path.exists():
            self.upload_thumbnail(video_id, thumbnail_path)
        
        return video_id
    
    def upload_thumbnail(self, video_id: str, thumbnail_path: Path):
        """썸네일 업로드"""
        if not self.service:
            return
        
        try:
            self.service.thumbnails().set(
                videoId=video_id,
                media_body=MediaFileUpload(str(thumbnail_path))
            ).execute()
            
            logger.success(f"썸네일 업로드 완료: {video_id}")
        except Exception as e:
            logger.warning(f"썸네일 업로드 실패: {e}")
