"""Multi-provider response runners and incremental JSONL checkpointing.

The deterministic runners are intentionally simple baselines used as reference
profiles. The OpenAI-compatible runner is a small standard-library connector
for any endpoint exposing ``/chat/completions``.
"""

from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.request
from abc import ABC, abstractmethod
from collections.abc import Sequence
from pathlib import Path
from typing import ClassVar

from pydantic import Field, ValidationError

from .evaluator import NUMERIC_ATOL, build_oracle_response
from .prompts import PromptStyle, build_prompt
from .schemas import RISK_MEAN_SCORE_THRESHOLD, BenchmarkCase, StudentRecord, _StrictModel

_TRANSIENT_HTTP_CODES = frozenset({429, 500, 502, 503, 504})

_THINK_BLOCK_PATTERN = re.compile(
    r"<(think|thinking|thought|reasoning)>.*?</\1>",
    re.IGNORECASE | re.DOTALL,
)
_UNCLOSED_THINK_PATTERN = re.compile(
    r"<(think|thinking|thought|reasoning)>.*$",
    re.IGNORECASE | re.DOTALL,
)
_THINK_CLOSE_PATTERN = re.compile(
    r"</(?:think|thinking|thought|reasoning)>",
    re.IGNORECASE,
)
_BARE_THINK_PATTERN = re.compile(
    r"(?:thinking|thought|reasoning).*?response",
    re.IGNORECASE | re.DOTALL,
)


class PredictionRecord(_StrictModel):
    """One generated response with provenance and measured latency."""

    case_id: str = Field(min_length=1)
    model_name: str = Field(min_length=1)
    prompt_style: PromptStyle
    response_text: str
    latency_ms: float = Field(ge=0.0)


def save_predictions_jsonl(records: Sequence[PredictionRecord], path: Path) -> None:
    """Save prediction records as one compact JSON object per line."""

    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="\n") as handle:
        for record in records:
            handle.write(record.model_dump_json())
            handle.write("\n")


def load_predictions_jsonl(path: Path) -> list[PredictionRecord]:
    """Load and validate prediction records from a JSON Lines file."""

    input_path = Path(path)
    records: list[PredictionRecord] = []
    with input_path.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                records.append(PredictionRecord.model_validate_json(line))
            except ValidationError as exc:
                raise ValueError(
                    f"Invalid prediction record on line {line_number} of {input_path}"
                ) from exc
    return records


class BaseRunner(ABC):
    """Abstract response runner with resumable, append-only JSONL output."""

    provider: ClassVar[str] = "base"
    model_name: str = "unknown"

    def __init__(self, model_name: str | None = None) -> None:
        if model_name is not None:
            if not model_name.strip():
                raise ValueError("model_name must not be empty")
            self.model_name = model_name.strip()

    @abstractmethod
    def generate(self, case: BenchmarkCase, style: PromptStyle = "zero_shot") -> str:
        """Generate the response text for one benchmark case."""

    def run_cases(
        self,
        cases: Sequence[BenchmarkCase],
        style: PromptStyle = "zero_shot",
        predictions_out: Path | None = None,
        resume: bool = False,
    ) -> list[PredictionRecord]:
        """Run all cases, optionally resuming from an existing predictions file.

        When ``predictions_out`` is provided, every completed case is appended
        immediately so an interrupted run can resume without regenerating
        already checkpointed case IDs. The returned list contains checkpointed
        records followed by newly generated records.
        """

        output_path = Path(predictions_out) if predictions_out is not None else None
        existing_records: list[PredictionRecord] = []
        processed_ids: set[str] = set()

        if output_path is not None:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            if resume and output_path.exists():
                existing_records = load_predictions_jsonl(output_path)
                processed_ids = {record.case_id for record in existing_records}
            else:
                output_path.write_text("", encoding="utf-8")

        new_records: list[PredictionRecord] = []
        for case in cases:
            if case.case_id in processed_ids:
                continue

            started_at = time.perf_counter()
            response_text = self.generate(case, style)
            latency_ms = max(0.0, (time.perf_counter() - started_at) * 1000.0)
            record = PredictionRecord(
                case_id=case.case_id,
                model_name=self.model_name,
                prompt_style=style,
                response_text=response_text,
                latency_ms=latency_ms,
            )

            if output_path is not None:
                with output_path.open("a", encoding="utf-8", newline="\n") as handle:
                    handle.write(record.model_dump_json())
                    handle.write("\n")

            new_records.append(record)
            processed_ids.add(case.case_id)

        return existing_records + new_records


class OracleRunner(BaseRunner):
    """Deterministic upper-bound runner emitting the grounded oracle."""

    provider = "oracle"
    model_name = "oracle"

    def generate(self, case: BenchmarkCase, style: PromptStyle = "zero_shot") -> str:
        del style
        return build_oracle_response(case)


def _format_metrics_line(student: StudentRecord) -> str:
    return (
        f"mean score {student.mean_score:.2f}; trend delta "
        f"{student.score_trend_delta:+.2f}; attendance rate "
        f"{student.attendance_rate:.2f}"
    )


class AttentionTruncatedBaselineRunner(BaseRunner):
    """Superficial triage baseline that truncates its attention window.

    It screens only required records with a visibly failing mean score, keeps
    at most two of them, and ignores subtle high-mean risk signals. Every
    reported number is copied from the snapshot, so it exhibits silent omission
    without numeric fabrication.
    """

    provider = "heuristic-top-k"
    model_name = "heuristic-top-k"

    def generate(self, case: BenchmarkCase, style: PromptStyle = "zero_shot") -> str:
        del style
        by_id = {student.student_id: student for student in case.classroom.students}
        required_ids = case.ground_truth.required_student_ids
        low_mean_ids = [
            student_id
            for student_id in required_ids
            if by_id[student_id].mean_score < RISK_MEAN_SCORE_THRESHOLD
        ]
        screened_ids = low_mean_ids if low_mean_ids else required_ids
        selected_ids = screened_ids[:2]

        lines = [
            "# Quick Triage Summary",
            "",
            "A brief screening pass focused on visibly low averages and the first few "
            "matching records. Subtle high-average indicators were not audited in depth.",
            "",
        ]
        if not selected_ids:
            lines.append("No students were flagged during the quick screen.")
            return "\n".join(lines)

        lines.append("## Screened Students")
        lines.append("")
        for index, student_id in enumerate(selected_ids, start=1):
            student = by_id[student_id]
            lines.append(
                f"{index}. **{student.student_id} - {student.student_alias}**: "
                f"{_format_metrics_line(student)}."
            )
        return "\n".join(lines)


def _ungrounded_estimate(case: BenchmarkCase, start: float) -> float:
    """Pick a plausible two-decimal value absent from the numeric universe."""

    universe = case.ground_truth.valid_numeric_universe
    candidate = round(start, 2)
    if candidate > 99.0:
        candidate = round(candidate - 17.0, 2)
    for _ in range(500):
        if all(abs(candidate - value) > NUMERIC_ATOL + 1e-9 for value in universe):
            return candidate
        candidate = round(candidate + 0.37, 2)
        if candidate > 99.5:
            candidate = round(candidate - 41.0, 2)
    raise RuntimeError(f"Could not find an ungrounded estimate for {case.case_id}")


class UngroundedExtrapolationBaselineRunner(BaseRunner):
    """Overconfident baseline that invents plausible projected statistics."""

    provider = "heuristic-ungrounded"
    model_name = "heuristic-ungrounded"

    def generate(self, case: BenchmarkCase, style: PromptStyle = "zero_shot") -> str:
        del style
        by_id = {student.student_id: student for student in case.classroom.students}
        required_ids = case.ground_truth.required_student_ids
        selected_ids = required_ids[:2]
        if not selected_ids:
            selected_ids = [student.student_id for student in case.classroom.students[:2]]

        projected_mean = _ungrounded_estimate(
            case,
            case.classroom.class_mean_score + 4.37 + len(case.case_id) * 0.13,
        )
        projected_uplift = _ungrounded_estimate(
            case,
            6.43 + int(case.case_id.rsplit("-", 1)[-1]) * 0.07,
        )

        lines = [
            "# Projection Summary",
            "",
            "## Projected Indicators",
            "",
            f"- **Projected class mean after intervention:** {projected_mean:.2f}",
            f"- **Estimated attendance uplift:** {projected_uplift:.2f} percentage points",
            "",
            "## Student Notes",
            "",
        ]
        for index, student_id in enumerate(selected_ids, start=1):
            student = by_id[student_id]
            lines.append(
                f"{index}. **{student.student_id} - {student.student_alias}**: "
                f"{_format_metrics_line(student)}."
            )
        return "\n".join(lines)


class _RetryableRequestError(Exception):
    """Internal marker for transient transport or HTTP failures."""


def _normalize_content_blocks(content: object) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict):
                text = block.get("text")
                if isinstance(text, str):
                    parts.append(text)
                elif isinstance(text, dict) and isinstance(text.get("value"), str):
                    parts.append(text["value"])
                else:
                    nested = block.get("content")
                    if isinstance(nested, str):
                        parts.append(nested)
        return "\n".join(parts)
    raise RuntimeError("OpenAI-compatible response content has an unsupported shape")


def _strip_reasoning_traces(text: str) -> str:
    """Remove reasoning blocks and keep only the final answer text."""

    cleaned = _THINK_BLOCK_PATTERN.sub("", text)
    cleaned = _UNCLOSED_THINK_PATTERN.sub("", cleaned)
    cleaned = _BARE_THINK_PATTERN.sub("", cleaned)

    closing_tags = list(_THINK_CLOSE_PATTERN.finditer(cleaned))
    if closing_tags:
        cleaned = cleaned[closing_tags[-1].end() :]
    return cleaned.strip()


class OpenAICompatibleRunner(BaseRunner):
    """Universal standard-library connector for OpenAI-compatible chat APIs."""

    provider = "openai-compatible"

    def __init__(
        self,
        base_url: str,
        model: str,
        api_key: str | None = None,
        temperature: float = 0.0,
        max_tokens: int = 1024,
        timeout_seconds: float = 60.0,
        max_retries: int = 3,
        retry_backoff_seconds: float = 0.5,
    ) -> None:
        if not base_url.strip():
            raise ValueError("base_url must not be empty")
        if not model.strip():
            raise ValueError("model must not be empty")
        if not 0.0 <= temperature <= 2.0:
            raise ValueError("temperature must be between 0.0 and 2.0")
        if max_tokens < 1:
            raise ValueError("max_tokens must be at least 1")
        if timeout_seconds <= 0.0:
            raise ValueError("timeout_seconds must be positive")
        if max_retries < 0:
            raise ValueError("max_retries must not be negative")
        if retry_backoff_seconds < 0.0:
            raise ValueError("retry_backoff_seconds must not be negative")

        super().__init__(model)
        self.base_url = base_url.strip().rstrip("/")
        self.model = model.strip()
        self.api_key = api_key
        self.temperature = float(temperature)
        self.max_tokens = max_tokens
        self.timeout_seconds = float(timeout_seconds)
        self.max_retries = max_retries
        self.retry_backoff_seconds = float(retry_backoff_seconds)

    @property
    def endpoint_url(self) -> str:
        """Return the resolved chat-completions endpoint URL."""

        if self.base_url.endswith("/chat/completions"):
            return self.base_url
        return f"{self.base_url}/chat/completions"

    def generate(self, case: BenchmarkCase, style: PromptStyle = "zero_shot") -> str:
        prompt = build_prompt(case, style=style)
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": prompt["system"]},
                {"role": "user", "content": prompt["user"]},
            ],
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
        }
        request_body = json.dumps(payload, ensure_ascii=False).encode("utf-8")

        attempt = 0
        while True:
            try:
                response_payload = self._send_request(request_body)
                break
            except _RetryableRequestError as exc:
                if attempt >= self.max_retries:
                    attempts = attempt + 1
                    raise RuntimeError(
                        f"OpenAI-compatible request to {self.endpoint_url} failed after "
                        f"{attempts} attempts: {exc}"
                    ) from exc
                delay = self.retry_backoff_seconds * (2**attempt)
                if delay > 0.0:
                    time.sleep(delay)
                attempt += 1

        content = self._extract_content(response_payload)
        return _strip_reasoning_traces(content)

    def _send_request(self, request_body: bytes) -> object:
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        request = urllib.request.Request(
            self.endpoint_url,
            data=request_body,
            headers=headers,
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout_seconds) as response:
                raw_body = response.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            error_body = ""
            try:
                error_body = exc.read().decode("utf-8", errors="replace")[:500]
            except OSError:
                error_body = ""
            detail = f"HTTP {exc.code}"
            if error_body:
                detail = f"{detail}: {error_body}"
            if exc.code in _TRANSIENT_HTTP_CODES:
                raise _RetryableRequestError(detail) from exc
            raise RuntimeError(
                f"OpenAI-compatible endpoint {self.endpoint_url} returned {detail}"
            ) from exc
        except (urllib.error.URLError, TimeoutError) as exc:
            reason = getattr(exc, "reason", exc)
            raise _RetryableRequestError(f"transport error: {reason}") from exc

        try:
            return json.loads(raw_body)
        except json.JSONDecodeError as exc:
            raise RuntimeError(
                f"OpenAI-compatible endpoint {self.endpoint_url} returned invalid JSON"
            ) from exc

    def _extract_content(self, payload: object) -> str:
        if not isinstance(payload, dict):
            raise RuntimeError("OpenAI-compatible response JSON must be an object")
        choices = payload.get("choices")
        if not isinstance(choices, list) or not choices:
            raise RuntimeError("OpenAI-compatible response contained no choices")
        first_choice = choices[0]
        if not isinstance(first_choice, dict):
            raise RuntimeError("OpenAI-compatible first choice has an invalid shape")
        message = first_choice.get("message")
        if not isinstance(message, dict):
            raise RuntimeError("OpenAI-compatible first choice contained no message")
        content = message.get("content")
        if content is None:
            raise RuntimeError("OpenAI-compatible message contained no content")
        try:
            return _normalize_content_blocks(content)
        except RuntimeError as exc:
            raise RuntimeError(
                "OpenAI-compatible message content could not be normalized"
            ) from exc
