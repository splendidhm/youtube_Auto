"""
썸네일 생성 모듈 - 쇼츠용 썸네일 이미지 생성
"""
from pathlib import Path
from typing import Optional
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont
from config import VIDEO_WIDTH, VIDEO_HEIGHT, THUMBNAIL_DIR
from logger import logger

class ThumbnailGenerator:
    """썸네일 생성기"""
    
    def __init__(self):
        self.width = VIDEO_WIDTH
        self.height = VIDEO_HEIGHT
    
    def create(
        self,
        topic: str,
        key_phrase: Optional[str] = None,
        bg_color: tuple = (30, 30, 50),
        output_name: Optional[str] = None
    ) -> Optional[Path]:
        """
        썸네일 이미지 생성
        
        Args:
            topic: 주제
            key_phrase: 강조할 핵심 문구 (없으면 topic 사용)
            bg_color: 배경색 RGB
            output_name: 출력 파일명
        
        Returns:
            생성된 썸네일 파일 경로
        """
        if not output_name:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_name = f"thumbnail_{timestamp}.jpg"
        
        output_path = THUMBNAIL_DIR / output_name
        
        try:
            # 이미지 생성
            img = Image.new('RGB', (self.width, self.height), color=bg_color)
            draw = ImageDraw.Draw(img)
            
            # 폰트 설정 (시스템 폰트 사용)
            try:
                # Windows 기본 한글 폰트
                font_large = ImageFont.truetype("malgun.ttf", 100)
                font_medium = ImageFont.truetype("malgun.ttf", 60)
            except:
                # 폰트 로드 실패 시 기본 폰트
                font_large = ImageFont.load_default()
                font_medium = ImageFont.load_default()
            
            # 텍스트 설정
            text = key_phrase if key_phrase else topic
            
            # 텍스트 중앙 정렬
            bbox = draw.textbbox((0, 0), text, font=font_large)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]
            
            x = (self.width - text_width) // 2
            y = (self.height - text_height) // 2
            
            # 텍스트 그리기 (흰색, 검은색 테두리)
            # 테두리 효과
            for adj in range(-3, 4):
                for adj2 in range(-3, 4):
                    draw.text((x + adj, y + adj2), text, font=font_large, fill=(0, 0, 0))
            
            # 메인 텍스트
            draw.text((x, y), text, font=font_large, fill=(255, 255, 255))
            
            # 저장
            img.save(output_path, quality=95)
            
            logger.success("썸네일 생성 완료")
            return output_path
            
        except Exception as e:
            logger.error(f"썸네일 생성 실패: {e}")
            return None
    
    def create_from_image(
        self,
        base_image_path: Path,
        text: str,
        output_name: Optional[str] = None
    ) -> Optional[Path]:
        """
        기존 이미지에 텍스트 오버레이
        
        Args:
            base_image_path: 기본 이미지 경로
            text: 오버레이할 텍스트
            output_name: 출력 파일명
        """
        if not base_image_path.exists():
            logger.error(f"기본 이미지를 찾을 수 없습니다: {base_image_path}")
            return None
        
        if not output_name:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_name = f"thumbnail_{timestamp}.jpg"
        
        output_path = THUMBNAIL_DIR / output_name
        
        try:
            # 기본 이미지 로드 및 리사이즈
            img = Image.open(base_image_path)
            img = img.resize((self.width, self.height), Image.Resampling.LANCZOS)
            
            draw = ImageDraw.Draw(img)
            
            # 폰트 설정
            try:
                font = ImageFont.truetype("malgun.ttf", 100)
            except:
                font = ImageFont.load_default()
            
            # 텍스트 중앙 정렬
            bbox = draw.textbbox((0, 0), text, font=font)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]
            
            x = (self.width - text_width) // 2
            y = (self.height - text_height) // 2
            
            # 텍스트 그리기
            for adj in range(-3, 4):
                for adj2 in range(-3, 4):
                    draw.text((x + adj, y + adj2), text, font=font, fill=(0, 0, 0))
            
            draw.text((x, y), text, font=font, fill=(255, 255, 255))
            
            img.save(output_path, quality=95)
            
            logger.success("썸네일 생성 완료")
            return output_path
            
        except Exception as e:
            logger.error(f"썸네일 생성 실패: {e}")
            return None
