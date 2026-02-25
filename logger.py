"""
로깅 모듈 - 시스템 로그 기록
"""
import logging
import sys
from pathlib import Path
from datetime import datetime
from config import LOG_FILE, LOG_LEVEL

class Logger:
    """통합 로거 클래스"""
    
    def __init__(self):
        self.logger = logging.getLogger("YouTubeAuto")
        self.logger.setLevel(getattr(logging, LOG_LEVEL))
        
        # 기존 핸들러 제거
        self.logger.handlers.clear()
        
        # 포맷터 설정
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        # 콘솔 핸들러 제거 (파일만 기록)
        # console_handler = logging.StreamHandler(sys.stdout)
        # console_handler.setLevel(logging.INFO)
        # console_handler.setFormatter(formatter)
        # self.logger.addHandler(console_handler)
        
        # 파일 핸들러
        file_handler = logging.FileHandler(LOG_FILE, encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)
        self.logger.addHandler(file_handler)
    
    def info(self, message: str):
        """정보 로그"""
        self.logger.info(message)
    
    def error(self, message: str):
        """에러 로그"""
        self.logger.error(message)
    
    def warning(self, message: str):
        """경고 로그"""
        self.logger.warning(message)
    
    def debug(self, message: str):
        """디버그 로그"""
        self.logger.debug(message)
    
    def success(self, message: str):
        """성공 로그 (INFO 레벨)"""
        self.logger.info(f"[OK] {message}")

# 전역 로거 인스턴스
logger = Logger()
