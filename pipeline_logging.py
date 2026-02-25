"""
Pipeline observability utilities.
"""
from __future__ import annotations

import json
import logging
import time
from functools import wraps
from pathlib import Path
from typing import Any, Callable


LOG_DIR = Path(__file__).parent / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)
PIPELINE_LOG_FILE = LOG_DIR / "pipeline.log"


class PipelineStepError(RuntimeError):
    """Raised when a pipeline step returns invalid output."""


def _get_pipeline_logger() -> logging.Logger:
    logger = logging.getLogger("pipeline_observability")
    if logger.handlers:
        return logger

    logger.setLevel(logging.INFO)
    handler = logging.FileHandler(PIPELINE_LOG_FILE, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(handler)
    logger.propagate = False
    return logger


def summarize_value(value: Any, max_len: int = 220) -> Any:
    """Return a small, safe summary for structured logs."""
    if value is None:
        return {"type": "None"}
    if isinstance(value, str):
        trimmed = value.strip()
        return {
            "type": "str",
            "length": len(value),
            "preview": trimmed[:max_len],
        }
    if isinstance(value, (list, tuple, set)):
        return {"type": type(value).__name__, "length": len(value)}
    if isinstance(value, dict):
        return {"type": "dict", "keys": list(value.keys())[:12], "length": len(value)}
    if isinstance(value, Path):
        return {"type": "path", "value": str(value)}
    return {"type": type(value).__name__, "repr": repr(value)[:max_len]}


def _summarize_args(args: tuple[Any, ...], kwargs: dict[str, Any]) -> dict[str, Any]:
    safe_args = list(args)
    if safe_args and hasattr(safe_args[0], "__class__"):
        safe_args = safe_args[1:]
    return {
        "args": [summarize_value(a) for a in safe_args[:5]],
        "kwargs": {k: summarize_value(v) for k, v in list(kwargs.items())[:8]},
    }


def _validate_step_output(result: Any) -> None:
    if result is None:
        raise PipelineStepError("Step returned None")
    if isinstance(result, str) and not result.strip():
        raise PipelineStepError("Step returned empty string")
    if isinstance(result, list) and len(result) == 0:
        raise PipelineStepError("Step returned empty list")


def log_pipeline_event(
    step: str,
    *,
    input_summary: Any = None,
    output_summary: Any = None,
    execution_time_ms: float | None = None,
    error: str | None = None,
    extra: dict[str, Any] | None = None,
) -> None:
    logger = _get_pipeline_logger()
    payload = {
        "step": step,
        "input_summary": input_summary,
        "output_summary": output_summary,
        "execution_time_ms": round(execution_time_ms, 2) if execution_time_ms is not None else None,
        "error": error,
        "ts": int(time.time() * 1000),
    }
    if extra:
        payload["extra"] = extra
    logger.info(json.dumps(payload, ensure_ascii=False))


def pipeline_step_logger(step_name: str) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """
    Decorator to log step-level observability data.

    Logs:
    - step name
    - input summary
    - output summary
    - execution time
    - error (if exists)
    """

    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        @wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            started = time.perf_counter()
            in_summary = _summarize_args(args, kwargs)
            try:
                result = func(*args, **kwargs)
                _validate_step_output(result)
                elapsed = (time.perf_counter() - started) * 1000
                log_pipeline_event(
                    step_name,
                    input_summary=in_summary,
                    output_summary=summarize_value(result),
                    execution_time_ms=elapsed,
                )
                return result
            except Exception as exc:
                elapsed = (time.perf_counter() - started) * 1000
                log_pipeline_event(
                    step_name,
                    input_summary=in_summary,
                    output_summary=None,
                    execution_time_ms=elapsed,
                    error=str(exc),
                )
                raise

        return wrapper

    return decorator
