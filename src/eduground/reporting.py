"""Markdown reports and cross-model leaderboards for EduGround-Bench."""

from __future__ import annotations

import json
from collections.abc import Sequence
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from .evaluator import (
    CategoryMetrics,
    ConfidenceInterval,
    DifficultyMetrics,
    SuiteEvaluationReport,
    compute_bootstrap_ci95,
)

_METRIC_COLUMNS: tuple[tuple[str, str], ...] = (
    ("Strict Pass Rate", "strict_pass_rate"),
    ("Composite Grounding Score", "composite_grounding_score"),
    ("Silent Omission Rate", "silent_omission_rate"),
    ("Numeric Fabrication Rate", "numeric_fabrication_rate"),
    ("Authoritative Fact Recall", "authoritative_fact_recall"),
    ("False Alarm Rate", "false_alarm_rate"),
    ("Misconception Recall", "misconception_recall"),
)


def _format_rate(value: float) -> str:
    return f"{value * 100.0:.2f}%"


def _format_metric(attribute: str, value: float) -> str:
    if attribute == "composite_grounding_score":
        return f"{value:.2f}"
    return _format_rate(value)


def _metric_table(
    labels: Sequence[str],
    metrics_by_label: Sequence[CategoryMetrics | DifficultyMetrics],
) -> list[str]:
    header = "| " + " | ".join(["Slice", "Cases", *[name for name, _ in _METRIC_COLUMNS]]) + " |"
    separator = "|" + "|".join(["---", "---:", *["---:" for _ in _METRIC_COLUMNS]]) + "|"
    lines = [header, separator]
    for label, metrics in zip(labels, metrics_by_label, strict=True):
        cells = [label, str(metrics.count)]
        for _, attribute in _METRIC_COLUMNS:
            cells.append(_format_metric(attribute, float(getattr(metrics, attribute))))
        lines.append("| " + " | ".join(cells) + " |")
    return lines


def _format_rate_ci(ci: ConfidenceInterval | None) -> str:
    if ci is None:
        return "-"
    return f"[{ci.lower * 100.0:.2f}%, {ci.upper * 100.0:.2f}%]"


def _format_score_ci(ci: ConfidenceInterval | None) -> str:
    if ci is None:
        return "-"
    return f"[{ci.lower:.2f}, {ci.upper:.2f}]"


def render_report_markdown(report: SuiteEvaluationReport) -> str:
    """Render an academic-style Markdown report for one suite evaluation."""

    overall = report.overall
    strict_passes = round(overall.strict_pass_rate * overall.count)
    strict_ci_text = (
        f" (95% bootstrap CI: {_format_rate_ci(overall.strict_pass_ci95)})"
        if overall.strict_pass_ci95 is not None
        else ""
    )
    comp_ci_text = (
        f" (95% bootstrap CI: {_format_score_ci(overall.composite_ci95)})"
        if overall.composite_ci95 is not None
        else ""
    )
    lines = [
        "# EduGround-Bench Evaluation Report",
        "",
        "## Executive Summary",
        "",
        f"- **Model:** `{report.model_name}`",
        f"- **Prompt style:** `{report.prompt_style}`",
        f"- **Cases evaluated:** {report.total_cases}",
        f"- **Strict passes:** {strict_passes}/{overall.count} "
        f"({_format_rate(overall.strict_pass_rate)}){strict_ci_text}",
        f"- **Composite grounding score:** {overall.composite_grounding_score:.2f} / 100.00"
        f"{comp_ci_text}",
        "",
        "The evaluation audits student-group recall, numeric grounding, authoritative fact "
        "recall, false alarms, and misconception coverage against deterministic ground truth. "
        "Rates are macro-averaged over cases; 95% confidence intervals use non-parametric "
        "percentile bootstrap (2,000 resamples, seed=2027). The composite score weights "
        "non-omission (30%), numeric grounding (25%), authoritative fact recall (25%), "
        "false-alarm avoidance (10%), and misconception recall (10%).",
        "",
        "## Global Metrics",
        "",
        "| Metric | Value |",
        "|---|---:|",
        f"| Strict Pass Rate | {_format_rate(overall.strict_pass_rate)} |",
        f"| Strict Pass 95% CI | {_format_rate_ci(overall.strict_pass_ci95)} |",
        f"| Composite Grounding Score | {overall.composite_grounding_score:.2f} |",
        f"| Composite Score 95% CI | {_format_score_ci(overall.composite_ci95)} |",
        f"| Silent Omission Rate | {_format_rate(overall.silent_omission_rate)} |",
        f"| Numeric Fabrication Rate | {_format_rate(overall.numeric_fabrication_rate)} |",
        f"| Authoritative Fact Recall | {_format_rate(overall.authoritative_fact_recall)} |",
        f"| False Alarm Rate | {_format_rate(overall.false_alarm_rate)} |",
        f"| Misconception Recall | {_format_rate(overall.misconception_recall)} |",
        "",
        "## Breakdown by Trap Category",
        "",
    ]
    trap_labels = list(report.by_trap_category)
    lines.extend(
        _metric_table(
            trap_labels,
            [report.by_trap_category[label] for label in trap_labels],
        )
    )
    lines.extend(
        [
            "",
            "## Breakdown by Difficulty",
            "",
        ]
    )
    difficulty_labels = list(report.by_difficulty)
    lines.extend(
        _metric_table(
            difficulty_labels,
            [report.by_difficulty[label] for label in difficulty_labels],
        )
    )
    lines.extend(
        [
            "",
            "## Case-Level Results",
            "",
            "| Case | Trap | Difficulty | Strict Pass | Composite Score | "
            "Silent Omission | Numeric Fabrication | Fact Recall | False Alarm | "
            "Misconception Recall |",
            "|---|---|---|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for case_result in report.case_results:
        lines.append(
            "| "
            + " | ".join(
                [
                    case_result.case_id,
                    case_result.trap_category,
                    case_result.difficulty,
                    "pass" if case_result.strict_pass else "fail",
                    f"{case_result.composite_grounding_score:.2f}",
                    _format_rate(case_result.silent_omission_rate),
                    _format_rate(case_result.numeric_fabrication_rate),
                    _format_rate(case_result.authoritative_fact_recall),
                    _format_rate(case_result.false_alarm_rate),
                    _format_rate(case_result.misconception_recall),
                ]
            )
            + " |"
        )
    return "\n".join(lines).rstrip() + "\n"


class _ReportingModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class LeaderboardEntry(_ReportingModel):
    """One model's audited aggregate performance on the benchmark."""

    rank: int = Field(ge=1)
    model_name: str
    prompt_style: str
    total_cases: int = Field(ge=0)
    strict_pass_rate: float = Field(ge=0.0, le=1.0)
    composite_grounding_score: float = Field(ge=0.0, le=100.0)
    silent_omission_rate: float = Field(ge=0.0, le=1.0)
    numeric_fabrication_rate: float = Field(ge=0.0, le=1.0)
    authoritative_fact_recall: float = Field(ge=0.0, le=1.0)
    false_alarm_rate: float = Field(ge=0.0, le=1.0)
    misconception_recall: float = Field(ge=0.0, le=1.0)
    strict_pass_ci95: ConfidenceInterval | None = None
    composite_ci95: ConfidenceInterval | None = None


class LeaderboardSummary(_ReportingModel):
    """Ranked collection of leaderboard entries."""

    entries: list[LeaderboardEntry] = Field(default_factory=list)


def load_reports_from_dir(results_dir: Path) -> list[SuiteEvaluationReport]:
    """Load valid suite evaluation reports from top-level JSON files."""

    directory = Path(results_dir)
    if not directory.is_dir():
        raise FileNotFoundError(f"Results directory does not exist: {directory}")

    reports: list[SuiteEvaluationReport] = []
    for path in sorted(directory.glob("*.json")):
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if not isinstance(payload, dict):
            continue
        required_keys = {
            "model_name",
            "prompt_style",
            "total_cases",
            "overall",
            "by_trap_category",
            "by_difficulty",
            "case_results",
        }
        if not required_keys.issubset(payload):
            continue
        try:
            reports.append(SuiteEvaluationReport.model_validate(payload))
        except ValidationError:
            continue
    return reports


def build_leaderboard_summary(
    reports: Sequence[SuiteEvaluationReport],
) -> LeaderboardSummary:
    """Rank reports by strict pass rate, then composite grounding score."""

    ordered = sorted(
        reports,
        key=lambda report: (
            -report.overall.strict_pass_rate,
            -report.overall.composite_grounding_score,
            report.model_name,
            report.prompt_style,
        ),
    )
    entries: list[LeaderboardEntry] = []
    for rank, report in enumerate(ordered, start=1):
        strict_ci = report.overall.strict_pass_ci95
        comp_ci = report.overall.composite_ci95
        if strict_ci is None and report.case_results:
            strict_ci = compute_bootstrap_ci95(
                [1.0 if r.strict_pass else 0.0 for r in report.case_results],
                decimals=4,
            )
        if comp_ci is None and report.case_results:
            comp_ci = compute_bootstrap_ci95(
                [float(r.composite_grounding_score) for r in report.case_results],
                decimals=2,
            )
        entries.append(
            LeaderboardEntry(
                rank=rank,
                model_name=report.model_name,
                prompt_style=report.prompt_style,
                total_cases=report.total_cases,
                strict_pass_rate=report.overall.strict_pass_rate,
                composite_grounding_score=report.overall.composite_grounding_score,
                silent_omission_rate=report.overall.silent_omission_rate,
                numeric_fabrication_rate=report.overall.numeric_fabrication_rate,
                authoritative_fact_recall=report.overall.authoritative_fact_recall,
                false_alarm_rate=report.overall.false_alarm_rate,
                misconception_recall=report.overall.misconception_recall,
                strict_pass_ci95=strict_ci,
                composite_ci95=comp_ci,
            )
        )
    return LeaderboardSummary(entries=entries)


def render_leaderboard_markdown(summary: LeaderboardSummary) -> str:
    """Render a comparative Markdown leaderboard table."""

    lines = [
        "# EduGround-Bench Leaderboard",
        "",
        "| Rank | Model | Prompt Style | Cases | Strict Pass Rate | "
        "Composite Grounding Score | Silent Omission Rate | Numeric Fabrication Rate | "
        "Authoritative Fact Recall | False Alarm Rate | Misconception Recall | "
        "Strict Pass 95% CI | Composite 95% CI |",
        "|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    if not summary.entries:
        lines.append(
            "| - | _No reports available_ | - | 0 | 0.00% | 0.00 | 0.00% | 0.00% | "
            "0.00% | 0.00% | 0.00% | - | - |"
        )
    else:
        for entry in summary.entries:
            lines.append(
                "| "
                + " | ".join(
                    [
                        str(entry.rank),
                        f"`{entry.model_name}`",
                        f"`{entry.prompt_style}`",
                        str(entry.total_cases),
                        _format_rate(entry.strict_pass_rate),
                        f"{entry.composite_grounding_score:.2f}",
                        _format_rate(entry.silent_omission_rate),
                        _format_rate(entry.numeric_fabrication_rate),
                        _format_rate(entry.authoritative_fact_recall),
                        _format_rate(entry.false_alarm_rate),
                        _format_rate(entry.misconception_recall),
                        _format_rate_ci(entry.strict_pass_ci95),
                        _format_score_ci(entry.composite_ci95),
                    ]
                )
                + " |"
            )
    return "\n".join(lines).rstrip() + "\n"
