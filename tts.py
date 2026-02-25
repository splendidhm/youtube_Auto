"""
TTS 모듈 - 대본을 음성(mp3)으로 변환
"""
import os
from pathlib import Path
from typing import Optional
from datetime import datetime
from config import (
    ELEVENLABS_API_KEY, ELEVENLABS_VOICE_ID,
    AUDIO_DIR, TTS_SPEED, TTS_OUTPUT_FORMAT
)
from logger import logger

class TTSGenerator:
    """음성 생성기 (TTS)"""
    
    def __init__(self):
        self.api_key = ELEVENLABS_API_KEY
        self.voice_id = ELEVENLABS_VOICE_ID
    
    def generate(self, script: str, output_name: Optional[str] = None) -> Optional[Path]:
        """
        대본을 음성 파일로 변환
        
        Args:
            script: 대본 텍스트
            output_name: 출력 파일명 (없으면 자동 생성)
        
        Returns:
            생성된 음성 파일 경로
        """
        if not output_name:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_name = f"audio_{timestamp}.{TTS_OUTPUT_FORMAT}"
        
        output_path = AUDIO_DIR / output_name
        
        # ElevenLabs API 사용
        if self.api_key:
            return self._generate_elevenlabs(script, output_path)
        else:
            logger.warning("ElevenLabs API 키가 없습니다. 폴백 TTS 사용")
            return self._generate_fallback(script, output_path)
    
    def _generate_elevenlabs(self, script: str, output_path: Path) -> Optional[Path]:
        """ElevenLabs API로 음성 생성"""
        try:
            import requests
            
            url = f"https://api.elevenlabs.io/v1/text-to-speech/{self.voice_id}"
            
            headers = {
                "Accept": "audio/mpeg",
                "Content-Type": "application/json",
                "xi-api-key": self.api_key
            }
            
            data = {
                "text": script,
                "model_id": "eleven_multilingual_v2",
                "voice_settings": {
                    "stability": 0.5,
                    "similarity_boost": 0.75,
                    "speed": TTS_SPEED
                }
            }
            
            response = requests.post(url, json=data, headers=headers)
            response.raise_for_status()
            
            with open(output_path, "wb") as f:
                f.write(response.content)
            
            logger.success("음성 생성 완료")
            return output_path
            
        except Exception as e:
            logger.error(f"ElevenLabs TTS 생성 실패: {e}")
            return self._generate_fallback(script, output_path)
    
    def _generate_fallback(self, script: str, output_path: Path) -> Optional[Path]:
        """폴백: gTTS 또는 pyttsx3 사용"""
        try:
            # gTTS 시도
            from gtts import gTTS
            import io
            
            tts = gTTS(text=script, lang='ko', slow=False)
            tts.save(str(output_path))
            
            logger.success("음성 생성 완료 (gTTS)")
            return output_path
            
        except ImportError:
            logger.warning("gTTS가 설치되지 않았습니다. pyttsx3 시도...")
            try:
                import pyttsx3
                
                engine = pyttsx3.init()
                engine.setProperty('rate', int(200 * TTS_SPEED))  # 속도 조절
                engine.setProperty('volume', 1.0)
                
                # 한국어 음성 설정 시도
                voices = engine.getProperty('voices')
                for voice in voices:
                    if 'korean' in voice.name.lower() or 'ko' in voice.id.lower():
                        engine.setProperty('voice', voice.id)
                        break
                
                engine.save_to_file(script, str(output_path))
                engine.runAndWait()
                
                logger.success("음성 생성 완료 (pyttsx3)")
                return output_path
                
            except Exception as e:
                logger.error(f"폴백 TTS 생성 실패: {e}")
                return None
        except Exception as e:
            logger.error(f"gTTS 생성 실패: {e}")
            return None
