"""End-to-end tests for runners, reporting, and the official CLI."""

from __future__ import annotations

import json
import subprocess
import sys
import threading
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from eduground import (
    AttentionTruncatedBaselineRunner,
    BaseRunner,
    LeaderboardSummary,
    OpenAICompatibleRunner,
    OracleRunner,
    PromptStyle,
    SuiteEvaluationReport,
    UngroundedExtrapolationBaselineRunner,
    build_prompt,
    evaluate_suite,
    load_predictions_jsonl,
    load_reports_from_dir,
)
from eduground.generator import generate_dataset, load_jsonl
from eduground.schemas import BenchmarkCase

DATA_FILE = Path(__file__).resolve().parents[1] / "data" / "eduground_bench_v0_1.jsonl"


@contextmanager
def _mock_openai_server(
    responses: list[tuple[int, object]],
) -> Iterator[tuple[str, list[dict[str, object]]]]:
    calls: list[dict[str, object]] = []

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def do_POST(self) -> None:
            length = int(self.headers.get("Content-Length", "0"))
            raw_body = self.rfile.read(length)
            payload = json.loads(raw_body.decode("utf-8"))
            calls.append(
                {
                    "path": self.path,
                    "headers": {key.lower(): value for key, value in self.headers.items()},
                    "payload": payload,
                }
            )

            if self.path != "/v1/chat/completions":
                status, body = 404, {"error": {"message": "not found"}}
            elif not responses:
                status, body = 500, {"error": {"message": "no queued response"}}
            else:
                status, content = responses.pop(0)
                if status == 200:
                    body = {
                        "choices": [
                            {"message": {"role": "assistant", "content": content}}
                        ]
                    }
                else:
                    body = {"error": {"message": str(content)}}

            encoded = json.dumps(body).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(encoded)))
            self.end_headers()
            self.wfile.write(encoded)

        def log_message(self, format: str, *args: object) -> None:
            del format, args

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.daemon_threads = True
    port = int(server.server_address[1])
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{port}/v1", calls
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


@pytest.fixture(scope="module")
def cases() -> list[BenchmarkCase]:
    loaded = load_jsonl(DATA_FILE)
    assert len(loaded) == 120
    return loaded


def _run_cli(args: Sequence[object], cwd: Path) -> subprocess.CompletedProcess[str]:
    executable = Path(sys.executable).with_name("eduground")
    assert executable.exists(), "Install the package in editable mode to enable the CLI"
    return subprocess.run(
        [str(executable), *[str(arg) for arg in args]],
        cwd=cwd,
        capture_output=True,
        text=True,
        check=False,
        timeout=180,
    )


def test_openai_compatible_runner_request_and_content_normalization(
    cases: list[BenchmarkCase],
) -> None:
    case = cases[0]
    with _mock_openai_server([(200, "Final grounded answer with STU-001")]) as (
        base_url,
        calls,
    ):
        runner = OpenAICompatibleRunner(
            base_url=base_url,
            model="mock-model",
            api_key="secret-key",
            temperature=0.2,
            max_tokens=256,
            retry_backoff_seconds=0.01,
        )
        result = runner.generate(case, "zero_shot")

    assert result == "Final grounded answer with STU-001"
    assert len(calls) == 1
    request = calls[0]
    assert request["path"] == "/v1/chat/completions"
    headers = request["headers"]
    assert isinstance(headers, dict)
    assert headers["authorization"] == "Bearer secret-key"
    payload = request["payload"]
    assert isinstance(payload, dict)
    assert payload["model"] == "mock-model"
    assert payload["temperature"] == 0.2
    assert payload["max_tokens"] == 256
    prompt = build_prompt(case, "zero_shot")
    assert payload["messages"] == [
        {"role": "system", "content": prompt["system"]},
        {"role": "user", "content": prompt["user"]},
    ]

    with _mock_openai_server(
        [(200, [{"type": "text", "text": "Final"}, {"type": "text", "text": "answer"}])]
    ) as (base_url, calls):
        runner = OpenAICompatibleRunner(
            base_url=base_url,
            model="mock-model",
            retry_backoff_seconds=0.01,
        )
        list_result = runner.generate(case, "zero_shot")

    assert list_result == "Final\nanswer"
    assert len(calls) == 1


def test_openai_compatible_runner_retries_http_429(
    cases: list[BenchmarkCase],
) -> None:
    case = cases[0]
    with _mock_openai_server(
        [(429, {"error": "rate limited"}), (200, "Recovered answer")]
    ) as (base_url, calls):
        runner = OpenAICompatibleRunner(
            base_url=base_url,
            model="mock-model",
            max_retries=3,
            retry_backoff_seconds=0.01,
        )
        result = runner.generate(case, "zero_shot")

    assert result == "Recovered answer"
    assert len(calls) == 2


@pytest.mark.parametrize(
    ("raw_content", "expected"),
    [
        (
            "<think>draft numbers 999.99</think>Final answer: STU-001.",
            "Final answer: STU-001.",
        ),
        (
            "Thinkingdraft numbers 999.99responseFinal answer: STU-001.",
            "Final answer: STU-001.",
        ),
        (
            "<thinking>draft numbers 999.99</thinking>Final answer: STU-001.",
            "Final answer: STU-001.",
        ),
        (
            "Skill: Proportional reasoning (MATH-RATIO-03). In this response: STU-001.",
            "Skill: Proportional reasoning (MATH-RATIO-03). In this response: STU-001.",
        ),
    ],
)
def test_openai_compatible_runner_strips_reasoning_blocks(
    cases: list[BenchmarkCase],
    raw_content: str,
    expected: str,
) -> None:
    with _mock_openai_server([(200, raw_content)]) as (base_url, calls):
        runner = OpenAICompatibleRunner(
            base_url=base_url,
            model="reasoning-model",
            retry_backoff_seconds=0.01,
        )
        result = runner.generate(cases[0], "zero_shot")

    assert result == expected
    assert "999.99" not in result
    assert len(calls) == 1


class _InterruptingRunner(BaseRunner):
    provider = "test-interrupting"

    def __init__(self) -> None:
        super().__init__("checkpoint-model")
        self.attempted_case_ids: list[str] = []
        self.fail_on_attempt: int | None = 4

    def generate(self, case: BenchmarkCase, style: PromptStyle = "zero_shot") -> str:
        del style
        self.attempted_case_ids.append(case.case_id)
        if self.fail_on_attempt is not None and len(self.attempted_case_ids) == self.fail_on_attempt:
            raise RuntimeError("simulated interruption")
        return f"Grounded response for {case.case_id}"


def test_checkpoint_resume_skips_already_processed_cases(tmp_path: Path) -> None:
    cases = generate_dataset(num_cases=6, seed=2027)
    predictions_path = tmp_path / "predictions.jsonl"
    runner = _InterruptingRunner()

    with pytest.raises(RuntimeError, match="simulated interruption"):
        runner.run_cases(
            cases,
            "grounded_checklist",
            predictions_out=predictions_path,
            resume=True,
        )

    checkpointed = load_predictions_jsonl(predictions_path)
    assert len(checkpointed) == 3
    assert [record.case_id for record in checkpointed] == [case.case_id for case in cases[:3]]
    assert all(record.model_name == "checkpoint-model" for record in checkpointed)
    assert all(record.prompt_style == "grounded_checklist" for record in checkpointed)
    assert all(record.latency_ms >= 0.0 for record in checkpointed)

    runner.fail_on_attempt = None
    resumed = runner.run_cases(
        cases,
        "grounded_checklist",
        predictions_out=predictions_path,
        resume=True,
    )

    assert len(resumed) == 6
    reloaded = load_predictions_jsonl(predictions_path)
    assert [record.case_id for record in reloaded] == [case.case_id for case in cases]
    for case in cases[:3]:
        assert runner.attempted_case_ids.count(case.case_id) == 1
    assert runner.attempted_case_ids.count(cases[3].case_id) == 2
    assert runner.attempted_case_ids.count(cases[4].case_id) == 1
    assert runner.attempted_case_ids.count(cases[5].case_id) == 1


def test_cli_generate_run_eval_and_leaderboard(tmp_path: Path) -> None:
    dataset_path = tmp_path / "dataset.jsonl"

    generate_result = _run_cli(
        [
            "generate",
            "--num-cases",
            12,
            "--seed",
            2027,
            "--output",
            dataset_path,
        ],
        cwd=tmp_path,
    )
    assert generate_result.returncode == 0, generate_result.stderr
    assert len(load_jsonl(dataset_path)) == 12

    reports_dir = tmp_path / "reports"
    oracle_predictions = tmp_path / "oracle_predictions.jsonl"
    oracle_json = reports_dir / "oracle_report.json"
    oracle_md = reports_dir / "oracle_report.md"
    oracle_run = _run_cli(
        [
            "run",
            "--dataset",
            dataset_path,
            "--provider",
            "oracle",
            "--predictions-out",
            oracle_predictions,
            "--report-json",
            oracle_json,
            "--report-md",
            oracle_md,
        ],
        cwd=tmp_path,
    )
    assert oracle_run.returncode == 0, oracle_run.stderr
    assert "Strict Pass" in oracle_run.stdout
    oracle_report = SuiteEvaluationReport.model_validate_json(
        oracle_json.read_text(encoding="utf-8")
    )
    assert oracle_report.total_cases == 12
    assert oracle_report.overall.strict_pass_rate == 1.0
    assert len(load_predictions_jsonl(oracle_predictions)) == 12
    assert "## Breakdown by Trap Category" in oracle_md.read_text(encoding="utf-8")

    topk_predictions = tmp_path / "topk_predictions.jsonl"
    topk_json = reports_dir / "topk_report.json"
    topk_md = reports_dir / "topk_report.md"
    topk_run = _run_cli(
        [
            "run",
            "--dataset",
            dataset_path,
            "--provider",
            "heuristic-top-k",
            "--limit",
            5,
            "--predictions-out",
            topk_predictions,
            "--report-json",
            topk_json,
            "--report-md",
            topk_md,
        ],
        cwd=tmp_path,
    )
    assert topk_run.returncode == 0, topk_run.stderr
    topk_report = SuiteEvaluationReport.model_validate_json(
        topk_json.read_text(encoding="utf-8")
    )
    assert topk_report.total_cases == 5
    assert topk_report.model_name == "heuristic-top-k"
    assert topk_report.overall.strict_pass_rate == 0.0

    eval_json = tmp_path / "eval_report.json"
    eval_md = tmp_path / "eval_report.md"
    eval_result = _run_cli(
        [
            "eval",
            "--dataset",
            dataset_path,
            "--predictions",
            oracle_predictions,
            "--model",
            "oracle-eval",
            "--style",
            "zero_shot",
            "--report-json",
            eval_json,
            "--report-md",
            eval_md,
        ],
        cwd=tmp_path,
    )
    assert eval_result.returncode == 0, eval_result.stderr
    evaluated = SuiteEvaluationReport.model_validate_json(eval_json.read_text(encoding="utf-8"))
    assert evaluated.model_name == "oracle-eval"
    assert evaluated.total_cases == 12
    assert evaluated.overall.composite_grounding_score == 100.0
    assert eval_md.exists()

    leaderboard_md = reports_dir / "LEADERBOARD.md"
    leaderboard_json = reports_dir / "leaderboard_summary.json"
    leaderboard_result = _run_cli(
        [
            "leaderboard",
            "--results-dir",
            reports_dir,
            "--output-md",
            leaderboard_md,
            "--output-json",
            leaderboard_json,
        ],
        cwd=tmp_path,
    )
    assert leaderboard_result.returncode == 0, leaderboard_result.stderr
    summary = LeaderboardSummary.model_validate_json(
        leaderboard_json.read_text(encoding="utf-8")
    )
    assert [entry.model_name for entry in summary.entries] == ["oracle", "heuristic-top-k"]
    assert [entry.rank for entry in summary.entries] == [1, 2]
    loaded_reports = load_reports_from_dir(reports_dir)
    assert len(loaded_reports) == 2
    markdown = leaderboard_md.read_text(encoding="utf-8")
    assert "# EduGround-Bench Leaderboard" in markdown
    assert "`oracle`" in markdown
    assert "`heuristic-top-k`" in markdown


def test_reference_profiles_are_empirically_distinct(cases: list[BenchmarkCase]) -> None:
    reports: dict[str, SuiteEvaluationReport] = {}
    runners = [
        OracleRunner(),
        AttentionTruncatedBaselineRunner(),
        UngroundedExtrapolationBaselineRunner(),
    ]
    for runner in runners:
        records = runner.run_cases(cases, "zero_shot")
        report = evaluate_suite(
            cases,
            {record.case_id: record.response_text for record in records},
            model_name=runner.model_name,
            prompt_style="zero_shot",
        )
        reports[runner.provider] = report

    oracle = reports["oracle"]
    top_k = reports["heuristic-top-k"]
    ungrounded = reports["heuristic-ungrounded"]

    assert oracle.overall.strict_pass_rate == 1.0
    assert oracle.overall.composite_grounding_score == 100.0
    assert top_k.overall.strict_pass_rate == 0.0
    assert top_k.overall.silent_omission_rate > 0.30
    assert top_k.overall.numeric_fabrication_rate == 0.0
    assert ungrounded.overall.strict_pass_rate == 0.0
    assert ungrounded.overall.numeric_fabrication_rate > 0.10
    assert oracle.overall.composite_grounding_score > top_k.overall.composite_grounding_score
    assert (
        oracle.overall.composite_grounding_score
        > ungrounded.overall.composite_grounding_score
    )


def test_openrouter_reasoning_cap_and_auto_escalation(
    cases: list[BenchmarkCase],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    runner = OpenAICompatibleRunner(
        base_url="https://openrouter.ai/api/v1",
        model="nvidia/nemotron-test:free",
        max_tokens=4096,
        retry_backoff_seconds=0.0,
    )
    seen_payloads: list[dict[str, object]] = []
    responses: list[object] = [
        {
            "choices": [
                {
                    "finish_reason": "length",
                    "message": {"content": None, "reasoning": "long chain of thought"},
                }
            ]
        },
        {
            "choices": [
                {
                    "finish_reason": "stop",
                    "message": {"content": "Recovered answer citing STU-001."},
                }
            ]
        },
    ]

    def _fake_send(request_body: bytes) -> object:
        seen_payloads.append(json.loads(request_body.decode("utf-8")))
        return responses.pop(0)

    monkeypatch.setattr(runner, "_send_request", _fake_send)
    output = runner.generate(cases[0], "zero_shot")
    assert output == "Recovered answer citing STU-001."
    assert len(seen_payloads) == 2
    assert seen_payloads[0]["reasoning"] == {"effort": "low"}
    assert seen_payloads[0]["max_tokens"] == 4096
    assert seen_payloads[1]["reasoning"] == {"effort": "minimal"}
    assert seen_payloads[1]["max_tokens"] == 16384


def test_reasoning_exhaustion_graceful_fallback_does_not_abort_run(
    cases: list[BenchmarkCase],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    runner = OpenAICompatibleRunner(
        base_url="https://openrouter.ai/api/v1",
        model="nvidia/nemotron-test:free",
        max_tokens=2048,
        retry_backoff_seconds=0.0,
    )

    def _always_truncated(request_body: bytes) -> object:
        del request_body
        return {
            "choices": [
                {
                    "finish_reason": "length",
                    "message": {"content": None, "reasoning": "endless loop"},
                }
            ]
        }

    monkeypatch.setattr(runner, "_send_request", _always_truncated)
    output = runner.generate(cases[0], "zero_shot")
    assert output == ""
    captured = capsys.readouterr()
    assert "exhausted token budget" in captured.err


def test_parallel_workers_preserve_canonical_case_ordering(tmp_path: Path) -> None:
    sample_cases = generate_dataset(num_cases=10, seed=2027)
    out_path = tmp_path / "parallel_oracle.jsonl"
    records = OracleRunner().run_cases(
        sample_cases,
        "zero_shot",
        predictions_out=out_path,
        workers=4,
    )
    assert [r.case_id for r in records] == [c.case_id for c in sample_cases]
    saved = load_predictions_jsonl(out_path)
    assert [r.case_id for r in saved] == [c.case_id for c in sample_cases]
