"""
스케줄러 모듈 - 자동 실행 스케줄 관리
"""
import schedule
import time
from datetime import datetime
from config import SCHEDULE_HOUR, SCHEDULE_MINUTE
from logger import logger

class Scheduler:
    """작업 스케줄러"""
    
    def __init__(self, job_function):
        """
        Args:
            job_function: 실행할 함수
        """
        self.job_function = job_function
        self.is_running = False
    
    def schedule_daily(self, hour: int = SCHEDULE_HOUR, minute: int = SCHEDULE_MINUTE):
        """매일 특정 시간에 실행 스케줄 설정"""
        schedule.clear()
        schedule.every().day.at(f"{hour:02d}:{minute:02d}").do(self._run_job)
        logger.info(f"스케줄 설정 완료: 매일 {hour:02d}:{minute:02d}에 실행")
    
    def schedule_hourly(self, minute: int = 0):
        """매시간 특정 분에 실행 스케줄 설정"""
        schedule.clear()
        schedule.every().hour.at(f":{minute:02d}").do(self._run_job)
        logger.info(f"스케줄 설정 완료: 매시간 {minute:02d}분에 실행")
    
    def schedule_interval(self, hours: int = None, minutes: int = None, seconds: int = None):
        """일정 간격으로 실행 스케줄 설정"""
        schedule.clear()
        if hours:
            schedule.every(hours).hours.do(self._run_job)
            logger.info(f"스케줄 설정 완료: {hours}시간마다 실행")
        elif minutes:
            schedule.every(minutes).minutes.do(self._run_job)
            logger.info(f"스케줄 설정 완료: {minutes}분마다 실행")
        elif seconds:
            schedule.every(seconds).seconds.do(self._run_job)
            logger.info(f"스케줄 설정 완료: {seconds}초마다 실행")
    
    def _run_job(self):
        """작업 실행 (예외 처리 포함)"""
        try:
            logger.info("=" * 50)
            logger.info(f"스케줄된 작업 시작: {datetime.now()}")
            logger.info("=" * 50)
            
            self.job_function()
            
            logger.info("=" * 50)
            logger.info(f"스케줄된 작업 완료: {datetime.now()}")
            logger.info("=" * 50)
            
        except Exception as e:
            logger.error(f"스케줄된 작업 실행 중 오류: {e}")
    
    def run_pending(self):
        """대기 중인 작업 실행"""
        schedule.run_pending()
    
    def start(self, check_interval: int = 60):
        """
        스케줄러 시작 (무한 루프)
        
        Args:
            check_interval: 스케줄 확인 간격 (초)
        """
        self.is_running = True
        logger.info("스케줄러 시작")
        
        try:
            while self.is_running:
                schedule.run_pending()
                time.sleep(check_interval)
        except KeyboardInterrupt:
            logger.info("스케줄러 종료")
            self.is_running = False
    
    def stop(self):
        """스케줄러 중지"""
        self.is_running = False
        logger.info("스케줄러 중지 요청")

# Windows 작업 스케줄러 연동 예시 함수
def create_windows_task():
    """
    Windows 작업 스케줄러에 작업 등록
    (수동 실행 필요)
    """
    import subprocess
    
    script_path = Path(__file__).parent / "main.py"
    python_path = "python"  # 또는 python.exe 전체 경로
    
    command = f'schtasks /create /tn "YouTubeShortsAuto" /tr "{python_path} {script_path}" /sc daily /st "09:00" /f'
    
    logger.info("Windows 작업 스케줄러 등록 명령:")
    logger.info(command)
    logger.info("관리자 권한으로 실행해야 합니다.")
