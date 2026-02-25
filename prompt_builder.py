from datetime import datetime
from pathlib import Path

from config import PROMPT_DIR


class PromptBuilder:
    def build_script_prompt(self, topic: str, channel_style: str, tone: str, duration_sec: int) -> str:
        return (
            "당신은 유튜브 쇼츠 전문 카피라이터다.\n"
            f"주제: {topic}\n"
            f"채널 스타일: {channel_style or '호기심/정보형'}\n"
            f"톤: {tone or '빠르고 명확한 구어체'}\n"
            f"목표 길이: {duration_sec}초\n\n"
            "출력 규칙:\n"
            "1) 훅 1~2문장\n"
            "2) 전개 4~7문장 (한 문장 짧게)\n"
            "3) 마무리 1문장(댓글 유도)\n"
            "4) 문장마다 줄바꿈\n"
            "5) 불필요한 설명/이모지/해시태그 금지\n\n"
            "대본만 출력:"
        )

    def build_video_prompt(self, topic: str, channel_style: str, tone: str) -> str:
        return (
            "당신은 쇼츠 영상 연출 디렉터다.\n"
            f"주제: {topic}\n"
            f"스타일: {channel_style or '세로형 9:16, 트렌디'}\n"
            f"톤: {tone or '빠르고 몰입감'}\n\n"
            "아래 형식으로만 출력:\n"
            "[Scene 1] 0~3s: 훅 장면 설명\n"
            "[Scene 2] 3~10s: 핵심 포인트 1\n"
            "[Scene 3] 10~20s: 핵심 포인트 2\n"
            "[Scene 4] 20~30s: 반전/결론\n"
            "[Caption Style] 폰트/색/위치\n"
            "[BGM Style] 장르/템포\n"
            "[Transition] 전환 방식\n\n"
            "각 씬은 이미지 생성 모델 또는 영상 제작 모델에 바로 넣을 수 있게 구체적으로 작성:"
        )

    def save_prompt(self, prompt_text: str, prefix: str) -> str:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        path: Path = PROMPT_DIR / f"{prefix}_{ts}.txt"
        path.write_text(prompt_text, encoding="utf-8")
        return str(path)
