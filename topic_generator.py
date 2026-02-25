"""
주제 생성 모듈 - 쇼츠용 주제 1개 생성
"""
import json
from typing import Optional
from openai import OpenAI
from config import OPENAI_API_KEY, OPENAI_MODEL, TOPICS_FILE
from logger import logger

class TopicGenerator:
    """쇼츠용 주제 생성기"""
    
    def __init__(self):
        self.client = OpenAI(api_key=OPENAI_API_KEY) if OPENAI_API_KEY else None
        self.used_topics = self._load_used_topics()
    
    def _load_used_topics(self) -> set:
        """사용된 주제 목록 로드"""
        if not TOPICS_FILE.exists():
            return set()
        
        try:
            with open(TOPICS_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return set(data.get('topics', []))
        except Exception as e:
            logger.warning(f"주제 파일 로드 실패: {e}")
            return set()
    
    def _save_topic(self, topic: str):
        """생성된 주제 저장"""
        self.used_topics.add(topic)
        
        try:
            data = {'topics': list(self.used_topics)}
            with open(TOPICS_FILE, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"주제 저장 실패: {e}")
    
    def generate(self) -> Optional[str]:
        """
        쇼츠용 주제 생성
        
        조건:
        - 30초 이내 설명 가능
        - 호기심 유발
        - 질문형 또는 반전형
        """
        if not self.client:
            logger.error("OpenAI API 키가 설정되지 않았습니다.")
            return None
        
        prompt = """당신은 유튜브 쇼츠 콘텐츠 기획자입니다.
20~40초 분량의 쇼츠 영상 주제를 1개만 생성해주세요.

요구사항:
1. 30초 이내로 설명 가능한 주제
2. 호기심을 유발하는 내용
3. 질문형 또는 반전형 구조
4. 한국어로 작성
5. 주제만 간단히 1줄로 작성 (예: "왜 비행기는 뒤로 갈까?")

주제:"""

        try:
            response = self.client.chat.completions.create(
                model=OPENAI_MODEL,
                messages=[
                    {"role": "system", "content": "당신은 창의적인 콘텐츠 기획자입니다."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.9,
                max_tokens=100
            )
            
            topic = response.choices[0].message.content.strip()
            
            # 이미 사용한 주제인지 확인
            if topic in self.used_topics:
                logger.warning(f"중복 주제 감지: {topic}. 재생성 시도...")
                # 재시도 (간단한 변형)
                topic = topic + " (2)"
            
            self._save_topic(topic)
            logger.info("주제 생성 완료")
            return topic
            
        except Exception as e:
            logger.error(f"주제 생성 실패: {e}")
            return None
    
    def get_random_topic(self) -> Optional[str]:
        """테스트용 랜덤 주제 반환"""
        fallback_topics = [
            "왜 비행기는 뒤로 갈까?",
            "아침에 일어나면 키가 커진다?",
            "고양이는 왜 항상 발로 밟을까?",
            "물고기는 정말 3초 기억만 할까?",
            "왜 하품은 전염될까?",
            "개는 왜 꼬리를 흔들까?",
            "왜 거울은 좌우만 뒤집을까?",
            "새는 왜 V자로 날까?",
        ]
        
        import random
        unused = [t for t in fallback_topics if t not in self.used_topics]
        if unused:
            topic = random.choice(unused)
            self._save_topic(topic)
            logger.info("주제 생성 완료 (폴백)")
            return topic

        topic = f"{random.choice(fallback_topics)} ({len(self.used_topics) + 1})"
        self._save_topic(topic)
        logger.info("주제 생성 완료 (폴백-확장)")
        return topic
