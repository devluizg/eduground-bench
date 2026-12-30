"""Official command-line interface for EduGround-Bench."""

from __future__ import annotations

import argparse
import os
import sys
from collections.abc import Sequence
from pathlib import Path

from .evaluator import CategoryMetrics, SuiteEvaluationReport, evaluate_suite
from .generator import (
    DEFAULT_NUM_CASES,
    DEFAULT_OUTPUT_PATH,
    DEFAULT_SEED,
    generate_dataset,
    load_jsonl,
    save_jsonl,
)
from .prompts import PromptStyle
from .reporting import (
    build_leaderboard_summary,
    load_reports_from_dir,
    render_leaderboard_markdown,
    render_report_markdown,
)
from .runners import (
    AttentionTruncatedBaselineRunner,
    BaseRunner,
    OpenAICompatibleRunner,
    OracleRunner,
    UngroundedExtrapolationBaselineRunner,
    load_predictions_jsonl,
)
from .schemas import BenchmarkCase
from .site import export_static_site

_PROVIDERS = (
    "oracle",
    "heuristic-top-k",
    "heuristic-ungrounded",
    "openai-compatible",
)
_STYLES = ("zero_shot", "grounded_checklist")
_REASONING_EFFORTS = ("auto", "none", "minimal", "low", "medium", "high")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="eduground",
        description="EduGround-Bench: deterministic auditing of educational LLM diagnoses",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    generate_parser = subparsers.add_parser(
        "generate",
        help="Generate a deterministic benchmark dataset",
    )
    generate_parser.add_argument("--num-cases", type=int, default=DEFAULT_NUM_CASES)
    generate_parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    generate_parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT_PATH)

    run_parser = subparsers.add_parser(
        "run",
        help="Run a benchmark provider and evaluate the generated responses",
    )
    run_parser.add_argument("--dataset", type=Path, default=DEFAULT_OUTPUT_PATH)
    run_parser.add_argument("--provider", choices=_PROVIDERS, required=True)
    run_parser.add_argument("--model", default=None)
    run_parser.add_argument("--display-name", default=None)
    run_parser.add_argument("--style", choices=_STYLES, default="zero_shot")
    run_parser.add_argument("--base-url", default=None)
    run_parser.add_argument("--api-key-env", default="OPENAI_API_KEY")
    run_parser.add_argument("--temperature", type=float, default=0.0)
    run_parser.add_argument("--max-tokens", type=int, default=4096)
    run_parser.add_argument("--reasoning-effort", choices=_REASONING_EFFORTS, default="auto")
    run_parser.add_argument("--workers", type=int, default=1)
    run_parser.add_argument("--limit", type=int, default=None)
    run_parser.add_argument("--resume", action="store_true")
    run_parser.add_argument("--predictions-out", type=Path, default=Path("results/predictions.jsonl"))
    run_parser.add_argument("--report-json", type=Path, default=Path("results/report.json"))
    run_parser.add_argument("--report-md", type=Path, default=Path("results/report.md"))

    eval_parser = subparsers.add_parser(
        "eval",
        help="Evaluate saved predictions against a benchmark dataset",
    )
    eval_parser.add_argument("--dataset", type=Path, default=DEFAULT_OUTPUT_PATH)
    eval_parser.add_argument("--predictions", type=Path, required=True)
    eval_parser.add_argument("--model", default=None)
    eval_parser.add_argument("--style", choices=_STYLES, default="zero_shot")
    eval_parser.add_argument("--report-json", type=Path, default=Path("results/eval_report.json"))
    eval_parser.add_argument("--report-md", type=Path, default=Path("results/eval_report.md"))

    leaderboard_parser = subparsers.add_parser(
        "leaderboard",
        help="Build a leaderboard from saved evaluation reports",
    )
    leaderboard_parser.add_argument("--results-dir", type=Path, default=Path("results/reference"))
    leaderboard_parser.add_argument(
        "--output-md",
        type=Path,
        default=Path("results/leaderboard.md"),
    )
    leaderboard_parser.add_argument(
        "--output-json",
        type=Path,
        default=Path("results/leaderboard_summary.json"),
    )

    site_parser = subparsers.add_parser(
        "export-site",
        help="Export the offline static leaderboard website",
    )
    site_parser.add_argument("--results-dir", type=Path, default=Path("results/reference"))
    site_parser.add_argument("--dataset", type=Path, default=DEFAULT_OUTPUT_PATH)
    site_parser.add_argument("--out-dir", type=Path, default=Path("docs"))
    return parser


def _resolve_api_key(env_name: str | None) -> str | None:
    """Resolve an API key from ``os.environ`` or a local ``.env`` file."""

    if not env_name:
        return None
    direct = os.environ.get(env_name)
    if direct:
        return direct
    dotenv_path = Path(".env")
    if dotenv_path.is_file():
        for raw_line in dotenv_path.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("export "):
                line = line[7:].strip()
            if "=" not in line:
                continue
            key, value = line.split("=", 1)
            if key.strip() == env_name:
                cleaned = value.strip().strip("\"'")
                if cleaned:
                    return cleaned
    return None


def _create_runner(args: argparse.Namespace) -> BaseRunner:
    if args.provider == "oracle":
        return OracleRunner(args.model or "oracle")
    if args.provider == "heuristic-top-k":
        return AttentionTruncatedBaselineRunner(args.model or "heuristic-top-k")
    if args.provider == "heuristic-ungrounded":
        return UngroundedExtrapolationBaselineRunner(args.model or "heuristic-ungrounded")
    if not args.base_url:
        raise ValueError("--base-url is required for provider 'openai-compatible'")
    if not args.model:
        raise ValueError("--model is required for provider 'openai-compatible'")
    api_key = _resolve_api_key(args.api_key_env)
    return OpenAICompatibleRunner(
        base_url=args.base_url,
        model=args.model,
        api_key=api_key,
        temperature=args.temperature,
        max_tokens=args.max_tokens,
        reasoning_effort=args.reasoning_effort,
    )


def _write_report_files(
    report: SuiteEvaluationReport,
    report_json: Path,
    report_md: Path,
) -> None:
    report_json.parent.mkdir(parents=True, exist_ok=True)
    report_json.write_text(
        report.model_dump_json(indent=2) + "\n",
        encoding="utf-8",
    )
    report_md.parent.mkdir(parents=True, exist_ok=True)
    report_md.write_text(render_report_markdown(report), encoding="utf-8")


def _format_summary_row(label: str, metrics: CategoryMetrics) -> str:
    return (
        f"| {label} | {metrics.count} | {metrics.strict_pass_rate * 100.0:.2f}% | "
        f"{metrics.composite_grounding_score:.2f} | "
        f"{metrics.silent_omission_rate * 100.0:.2f}% | "
        f"{metrics.numeric_fabrication_rate * 100.0:.2f}% | "
        f"{metrics.authoritative_fact_recall * 100.0:.2f}% | "
        f"{metrics.false_alarm_rate * 100.0:.2f}% | "
        f"{metrics.misconception_recall * 100.0:.2f}% |"
    )


def _print_summary_table(report: SuiteEvaluationReport) -> None:
    print(f"Model: {report.model_name} | Prompt style: {report.prompt_style}")
    print(
        "| Slice | Cases | Strict Pass | Composite | Silent Omission | "
        "Numeric Fabrication | Fact Recall | False Alarm | Misconception Recall |"
    )
    print("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    print(_format_summary_row("Overall", report.overall))
    for trap, metrics in report.by_trap_category.items():
        print(_format_summary_row(trap, metrics))
    for difficulty, metrics in report.by_difficulty.items():
        print(_format_summary_row(difficulty, metrics))


def _select_cases(
    dataset_path: Path,
    limit: int | None,
) -> list[BenchmarkCase]:
    cases = load_jsonl(dataset_path)
    if not cases:
        raise ValueError(f"Dataset contains no cases: {dataset_path}")
    if limit is not None:
        if limit < 1:
            raise ValueError("--limit must be a positive integer")
        cases = cases[:limit]
    return cases


def _handle_generate(args: argparse.Namespace) -> int:
    cases = generate_dataset(num_cases=args.num_cases, seed=args.seed)
    save_jsonl(cases, args.output)
    print(f"Generated {len(cases)} cases at {args.output}")
    return 0


def _handle_run(args: argparse.Namespace) -> int:
    cases = _select_cases(args.dataset, args.limit)
    runner = _create_runner(args)
    style: PromptStyle = args.style
    runner.run_cases(
        cases,
        style,
        predictions_out=args.predictions_out,
        resume=args.resume,
        show_progress=(args.provider == "openai-compatible"),
        workers=args.workers,
    )

    records = load_predictions_jsonl(args.predictions_out)
    responses = {record.case_id: record.response_text for record in records}
    display_name = (args.display_name or "").strip() or runner.model_name
    report = evaluate_suite(
        cases,
        responses,
        model_name=display_name,
        prompt_style=style,
    )
    _write_report_files(report, args.report_json, args.report_md)
    _print_summary_table(report)
    return 0


def _handle_eval(args: argparse.Namespace) -> int:
    cases = _select_cases(args.dataset, None)
    records = load_predictions_jsonl(args.predictions)
    if not records:
        raise ValueError(f"Predictions file contains no records: {args.predictions}")
    responses = {record.case_id: record.response_text for record in records}
    model_name = args.model or records[0].model_name
    style: PromptStyle = args.style
    report = evaluate_suite(
        cases,
        responses,
        model_name=model_name,
        prompt_style=style,
    )
    _write_report_files(report, args.report_json, args.report_md)
    _print_summary_table(report)
    return 0


def _handle_leaderboard(args: argparse.Namespace) -> int:
    reports = load_reports_from_dir(args.results_dir)
    if not reports:
        raise ValueError(f"No valid evaluation reports found in {args.results_dir}")
    summary = build_leaderboard_summary(reports)
    markdown = render_leaderboard_markdown(summary)

    args.output_md.parent.mkdir(parents=True, exist_ok=True)
    args.output_md.write_text(markdown, encoding="utf-8")
    args.output_json.parent.mkdir(parents=True, exist_ok=True)
    args.output_json.write_text(
        summary.model_dump_json(indent=2) + "\n",
        encoding="utf-8",
    )
    print(markdown, end="")
    return 0


def _handle_export_site(args: argparse.Namespace) -> int:
    index_path = export_static_site(args.results_dir, args.dataset, args.out_dir)
    print(f"Exported static leaderboard site to {index_path}")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """Run the EduGround-Bench CLI and return an exit status."""

    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "generate":
            return _handle_generate(args)
        if args.command == "run":
            return _handle_run(args)
        if args.command == "eval":
            return _handle_eval(args)
        if args.command == "leaderboard":
            return _handle_leaderboard(args)
        if args.command == "export-site":
            return _handle_export_site(args)
    except (FileNotFoundError, OSError, RuntimeError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    parser.error(f"Unsupported command: {args.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
