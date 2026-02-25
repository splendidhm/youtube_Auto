"""
대본 생성 모듈
"""
import json
from datetime import datetime
from typing import Dict, List

from openai import OpenAI

from config import OPENAI_API_KEY, OPENAI_MODEL, SCRIPT_DIR, VIDEO_DURATION_MAX
from logger import logger
from pipeline_logging import (
    PipelineStepError,
    log_pipeline_event,
    pipeline_step_logger,
    summarize_value,
)
from script_json_validator import validate_script_json as validate_script_json_schema


class ScriptGenerator:
    def __init__(self):
        self.client = OpenAI(api_key=OPENAI_API_KEY) if OPENAI_API_KEY else None

    def generate(self, topic: str) -> Dict[str, object]:
        log_pipeline_event(
            "TOPIC_INPUT",
            input_summary={"topic": summarize_value(topic)},
            output_summary={"accepted": True},
        )
        if not self.client:
            logger.warning("OpenAI 미설정, 폴백 대본 사용")
            return self._fallback(topic)

        prompt = (
            "아래 스키마의 JSON만 출력하세요. 설명/코드블록/주석 금지.\n"
            "{\n"
            '  "title": "string",\n'
            '  "hook": "string",\n'
            '  "scenes": [\n'
            "    {\n"
            '      "scene_number": 1,\n'
            '      "narration": "max 15 words",\n'
            '      "visual_description": "string",\n'
            '      "duration_sec": 3\n'
            "    }\n"
            "  ]\n"
            "}\n\n"
            f"주제: {topic}\n"
            "규칙:\n"
            "- scenes는 5~8개\n"
            "- narration은 씬마다 15단어 이하\n"
            "- duration_sec은 씬마다 3~5초\n"
            "- scene_number는 1부터 연속 정수\n"
            f"- 전체 길이는 {VIDEO_DURATION_MAX}초 이하"
        )

        for attempt in range(1, 4):
            try:
                raw_text = self._request_raw_script(prompt)
                log_pipeline_event(
                    "SCRIPT_GENERATION_RAW_OUTPUT",
                    input_summary={"topic": summarize_value(topic), "attempt": attempt},
                    output_summary=summarize_value(raw_text),
                )
                return self._parse_script_json(raw_text)
            except (json.JSONDecodeError, PipelineStepError) as e:
                log_pipeline_event(
                    "SCRIPT_JSON_RETRY",
                    input_summary={"attempt": attempt},
                    output_summary=None,
                    error=str(e),
                )
                if attempt >= 3:
                    logger.error("JSON 파싱/검증 3회 실패, 폴백 사용")
                    return self._fallback(topic)
            except Exception as e:
                logger.error(f"대본 생성 실패: {e}")
                return self._fallback(topic)

        return self._fallback(topic)

    def from_text(self, text: str) -> Dict[str, object]:
        log_pipeline_event(
            "SCRIPT_GENERATION_RAW_OUTPUT",
            input_summary={"source": "user_input"},
            output_summary=summarize_value(text),
        )
        try:
            return self._parse_script_json(text)
        except Exception:
            return self._fallback("사용자 입력 폴백 주제")

    def save_script(self, script_text: str, prefix: str = "script") -> str:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = SCRIPT_DIR / f"{prefix}_{ts}.txt"
        path.write_text(script_text, encoding="utf-8")
        log_pipeline_event(
            "SAVED_FILE_PATH",
            input_summary={"prefix": prefix},
            output_summary={"path": str(path)},
        )
        return str(path)

    @pipeline_step_logger("SCRIPT_GENERATION")
    def _request_raw_script(self, prompt: str) -> str:
        resp = self.client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=[
                {"role": "system", "content": "짧고 강한 쇼츠 대본만 작성합니다."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.7,
            max_tokens=900,
        )
        return (resp.choices[0].message.content or "").strip()

    @pipeline_step_logger("SCRIPT_PARSING")
    def _parse_script_json(self, text: str) -> Dict[str, object]:
        cleaned = self._strip_code_fence(text)
        data = json.loads(cleaned)  # MUST use json.loads()
        if not self.validate_script_json(data):
            raise PipelineStepError("Script JSON schema validation failed")

        script_data = self._convert_json_to_script_data(data)
        log_pipeline_event(
            "PARSED_SCRIPT_JSON",
            input_summary=summarize_value(text),
            output_summary={
                "keys": list(data.keys()),
                "scene_count": len(data.get("scenes", [])),
                "sentence_count": len(script_data.get("sentences", [])),
            },
        )
        return script_data

    def validate_script_json(self, data: dict) -> bool:
        return validate_script_json_schema(data)

    def _strip_code_fence(self, text: str) -> str:
        t = text.strip()
        if t.startswith("```"):
            t = t.split("\n", 1)[1] if "\n" in t else t
            if t.endswith("```"):
                t = t[:-3]
        return t.strip()

    def _convert_json_to_script_data(self, data: dict) -> Dict[str, object]:
        title = data["title"].strip()
        hook = data["hook"].strip()
        scenes = data["scenes"]
        narrations = [scene["narration"].strip() for scene in scenes]
        sentences = [hook] + narrations
        duration_estimate = min(sum(float(s["duration_sec"]) for s in scenes), VIDEO_DURATION_MAX)

        full_script = "\n".join([title, hook] + narrations)
        return {
            "title": title,
            "hook": hook,
            "scenes": scenes,
            "full_script": full_script,
            "sentences": sentences,
            "duration_estimate": duration_estimate,
        }

    def _fallback(self, topic: str) -> Dict[str, object]:
        scenes = []
        defaults = [
            ("이 주제, 의외로 핵심은 간단합니다", "큰 제목이 등장하고 카메라가 천천히 줌인"),
            ("첫 번째 포인트를 먼저 짚어볼게요", "핵심 키워드가 화면 중앙에 순차 등장"),
            ("여기서 많은 사람이 착각합니다", "오해와 사실을 좌우 비교 그래픽으로 표현"),
            ("진짜 중요한 건 바로 이 부분입니다", "핵심 문장을 강조 자막으로 크게 노출"),
            ("이제 같은 장면이 다르게 보일 거예요", "결론 문구와 함께 부드럽게 페이드아웃"),
        ]
        for i, (narration, visual) in enumerate(defaults, start=1):
            scenes.append(
                {
                    "scene_number": i,
                    "narration": narration,
                    "visual_description": visual,
                    "duration_sec": 4,
                }
            )
        data = {
            "title": topic.strip() or "쇼츠 기본 템플릿",
            "hook": "지금부터 핵심만 30초 안에 정리합니다.",
            "scenes": scenes,
        }
        log_pipeline_event(
            "SCRIPT_GENERATION_RAW_OUTPUT",
            input_summary={"source": "fallback"},
            output_summary=summarize_value(data),
        )
        if not self.validate_script_json(data):
            raise PipelineStepError("Fallback JSON validation failed")
        return self._convert_json_to_script_data(data)
