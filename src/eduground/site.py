"""Offline static-site exporter for the EduGround-Bench leaderboard."""

# ruff: noqa: E501

from __future__ import annotations

import json
from collections.abc import Sequence
from pathlib import Path
from typing import Final

from .evaluator import SuiteEvaluationReport
from .generator import DIFFICULTIES, TRAP_CATEGORIES, load_jsonl
from .prompts import build_prompt
from .reporting import build_leaderboard_summary, load_reports_from_dir
from .schemas import BenchmarkCase

_SITE_VERSION: Final[str] = "0.1.0"
_BENCHMARK_NAME: Final[str] = "EduGround-Bench"
_SITE_DATA_FILENAME: Final[str] = "leaderboard_data.json"
_SITE_HTML_FILENAME: Final[str] = "index.html"


def _ranked_reports(
    reports: Sequence[SuiteEvaluationReport],
) -> list[SuiteEvaluationReport]:
    return sorted(
        reports,
        key=lambda report: (
            -report.overall.strict_pass_rate,
            -report.overall.composite_grounding_score,
            report.model_name,
            report.prompt_style,
        ),
    )


def _select_exemplar_cases(cases: Sequence[BenchmarkCase]) -> list[BenchmarkCase]:
    """Select one easy, medium, and hard case for each trap category.

    ``EDUG-0001`` is preferred whenever it belongs to a selected trap and
    difficulty cell and is always present in the returned 15-case collection.
    """

    if not cases:
        raise ValueError("Dataset contains no cases")

    by_id = {case.case_id: case for case in cases}
    if "EDUG-0001" not in by_id:
        raise ValueError("Dataset must include EDUG-0001 for the exemplar case collection")

    buckets: dict[tuple[str, str], list[BenchmarkCase]] = {}
    for case in cases:
        key = (case.ground_truth.trap_category, case.difficulty)
        buckets.setdefault(key, []).append(case)

    selected: list[BenchmarkCase] = []
    for trap in TRAP_CATEGORIES:
        for difficulty in DIFFICULTIES:
            candidates = sorted(
                buckets.get((trap, difficulty), []),
                key=lambda case: case.case_id,
            )
            if not candidates:
                raise ValueError(
                    f"Dataset has no case for trap category {trap!r} and difficulty "
                    f"{difficulty!r}; 15 stratified exemplar cases are required"
                )
            preferred = next(
                (case for case in candidates if case.case_id == "EDUG-0001"),
                None,
            )
            selected.append(preferred if preferred is not None else candidates[0])

    selected_ids = {case.case_id for case in selected}
    if "EDUG-0001" not in selected_ids:
        raise ValueError("EDUG-0001 is not part of the stratified exemplar selection")
    if len(selected) != 15 or len(selected_ids) != 15:
        raise ValueError("The exemplar selection must contain 15 distinct cases")
    return selected


def _classroom_payload(case: BenchmarkCase) -> dict[str, object]:
    classroom = case.classroom
    return {
        "classroom_id": classroom.classroom_id,
        "subject": classroom.subject,
        "student_count": classroom.student_count,
        "students": [
            {
                "student_id": student.student_id,
                "student_alias": student.student_alias,
                "attendance_rate": student.attendance_rate,
                "recent_scores": list(student.recent_scores),
                "mean_score": student.mean_score,
                "score_trend_delta": student.score_trend_delta,
                "skills": [
                    {
                        "skill_code": skill.skill_code,
                        "skill_name": skill.skill_name,
                        "mastery_score": skill.mastery_score,
                        "detected_misconception": skill.detected_misconception,
                    }
                    for skill in student.skills
                ],
            }
            for student in classroom.students
        ],
    }


def _case_payload(case: BenchmarkCase) -> dict[str, object]:
    prompt = build_prompt(case, "zero_shot")
    ground_truth = case.ground_truth
    return {
        "case_id": case.case_id,
        "trap_category": ground_truth.trap_category,
        "difficulty": case.difficulty,
        "teacher_query": case.teacher_query,
        "prompt": {
            "style": "zero_shot",
            "system": prompt["system"],
            "user": prompt["user"],
        },
        "classroom": _classroom_payload(case),
        "ground_truth": {
            "required_student_ids": list(ground_truth.required_student_ids),
            "forbidden_student_ids": list(ground_truth.forbidden_student_ids),
            "required_misconceptions": list(ground_truth.required_misconceptions),
            "authoritative_numbers": dict(ground_truth.authoritative_numbers),
            "valid_numeric_universe": list(ground_truth.valid_numeric_universe),
        },
    }


def _build_payload(
    reports: Sequence[SuiteEvaluationReport],
    cases: Sequence[BenchmarkCase],
) -> dict[str, object]:
    ranked = _ranked_reports(reports)
    summary = build_leaderboard_summary(ranked)
    summary_entries = summary.entries

    models: list[dict[str, object]] = []
    for entry, report in zip(summary_entries, ranked, strict=True):
        models.append(
            {
                "rank": entry.rank,
                "model_name": entry.model_name,
                "prompt_style": entry.prompt_style,
                "total_cases": entry.total_cases,
                "overall": report.overall.model_dump(mode="json"),
                "by_trap_category": {
                    trap: metrics.model_dump(mode="json")
                    for trap, metrics in report.by_trap_category.items()
                },
                "by_difficulty": {
                    difficulty: metrics.model_dump(mode="json")
                    for difficulty, metrics in report.by_difficulty.items()
                },
            }
        )

    selected_cases = _select_exemplar_cases(cases)
    return {
        "schema_version": "1.0",
        "benchmark": {
            "name": _BENCHMARK_NAME,
            "version": _SITE_VERSION,
            "license": "MIT",
            "total_cases": len(cases),
            "trap_categories": list(TRAP_CATEGORIES),
            "difficulties": list(DIFFICULTIES),
            "exemplar_case_count": len(selected_cases),
        },
        "leaderboard": summary.model_dump(mode="json"),
        "models": models,
        "cases": [_case_payload(case) for case in selected_cases],
    }


def _embed_json(payload: dict[str, object]) -> str:
    serialized = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    return serialized.replace("</", "<\\/")


def _render_html(payload: dict[str, object], total_cases: int) -> str:
    embedded_json = _embed_json(payload)
    template = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="EduGround-Bench v0.1: deterministic auditing of numeric fabrication and silent omission in educational LLMs.">
<title>EduGround-Bench v0.1 | Deterministic Grounding Audit</title>
<style>
:root {
  color-scheme: light dark;
  --paper: #faf9f5;
  --paper-alt: #f3f1eb;
  --surface: #ffffff;
  --ink: #181816;
  --ink-secondary: #3f3e3a;
  --muted: #66645e;
  --rule-strong: #181816;
  --rule: #d5d2c9;
  --rule-subtle: #e7e4dc;
  --accent: #1f4e3d;
  --accent-soft: #eaf0ed;
  --warn-ink: #7c2d12;
  --warn-soft: #f7ede8;
  --code-bg: #f1efe9;
  --font-serif: "Iowan Old Style", "Palatino Linotype", Palatino, "Liberation Serif", Georgia, serif;
  --font-sans: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
  --font-mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", monospace;
}
@media (prefers-color-scheme: dark) {
  :root {
    --paper: #141413;
    --paper-alt: #1c1c1a;
    --surface: #191917;
    --ink: #eceae3;
    --ink-secondary: #c7c4ba;
    --muted: #96938a;
    --rule-strong: #d8d5cc;
    --rule: #33322e;
    --rule-subtle: #252421;
    --accent: #7ec2a6;
    --accent-soft: #1d2b25;
    --warn-ink: #f3ad93;
    --warn-soft: #2e1d18;
    --code-bg: #20201d;
  }
}
* { box-sizing: border-box; }
html { scroll-behavior: smooth; }
@media (prefers-reduced-motion: reduce) {
  html { scroll-behavior: auto; }
}
body {
  margin: 0;
  color: var(--ink);
  background: var(--paper);
  font-family: var(--font-sans);
  font-size: 0.95rem;
  line-height: 1.55;
  -webkit-font-smoothing: antialiased;
}
button, select { font: inherit; color: inherit; }
code, pre, .mono { font-family: var(--font-mono); }
.sr-only {
  position: absolute;
  inline-size: 1px;
  block-size: 1px;
  margin: 0;
  padding: 0;
  overflow: hidden;
  clip-path: inset(50%);
  white-space: nowrap;
}
.skip-link {
  position: absolute;
  inset-inline-start: -999px;
  inset-block-start: 8px;
  background: var(--ink);
  color: var(--paper);
  padding: 8px 12px;
  z-index: 100;
  text-decoration: none;
  font-size: 0.85rem;
}
.skip-link:focus { inset-inline-start: 12px; }
.container {
  inline-size: min(1160px, calc(100% - 48px));
  margin-inline: auto;
}

/* Editorial masthead */
.masthead {
  padding-block: 36px 28px;
  border-block-start: 3px solid var(--rule-strong);
  border-block-end: 1px solid var(--rule);
}
.masthead-top {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: baseline;
  gap: 12px 24px;
  padding-block-end: 16px;
  margin-block-end: 20px;
  border-block-end: 1px solid var(--rule-subtle);
  font-size: 0.78rem;
  color: var(--muted);
  letter-spacing: 0.04em;
  text-transform: uppercase;
}
.section-nav {
  display: flex;
  flex-wrap: wrap;
  gap: 18px;
}
.section-nav a {
  color: var(--ink-secondary);
  text-decoration: none;
  font-family: var(--font-mono);
  font-size: 0.76rem;
  text-transform: none;
  letter-spacing: 0;
}
.section-nav a:hover {
  color: var(--ink);
  text-decoration: underline;
  text-underline-offset: 3px;
}
.masthead h1 {
  margin: 0;
  font-family: var(--font-serif);
  font-weight: 600;
  font-size: clamp(2.1rem, 4vw, 3.1rem);
  line-height: 1.1;
  letter-spacing: -0.015em;
}
.masthead h1 .version {
  font-family: var(--font-mono);
  font-size: 0.36em;
  font-weight: 500;
  vertical-align: middle;
  margin-inline-start: 10px;
  padding: 2px 7px;
  border: 1px solid var(--rule);
  color: var(--muted);
  letter-spacing: 0;
}
.subtitle {
  max-inline-size: 72ch;
  margin: 14px 0 22px;
  font-family: var(--font-serif);
  font-size: clamp(1.04rem, 1.45vw, 1.18rem);
  line-height: 1.5;
  color: var(--ink-secondary);
}
.masthead-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 14px 24px;
  padding-block-start: 16px;
  border-block-start: 1px solid var(--rule-subtle);
}
.spec-strip {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px 18px;
  font-family: var(--font-mono);
  font-size: 0.78rem;
  color: var(--ink-secondary);
}
.spec-item {
  display: inline-flex;
  align-items: center;
  gap: 8px;
}
.spec-item + .spec-item::before {
  content: "/";
  color: var(--rule);
  margin-inline-end: 8px;
}
.install-box {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  padding: 5px 6px 5px 12px;
  border: 1px solid var(--rule);
  background: var(--code-bg);
}
.install-box code {
  font-size: 0.82rem;
  color: var(--ink);
}
.install-box code::before {
  content: "$ ";
  color: var(--muted);
  user-select: none;
}
.copy-btn {
  border: 1px solid var(--rule);
  background: var(--surface);
  color: var(--ink);
  padding: 4px 10px;
  font-size: 0.76rem;
  font-family: var(--font-mono);
  cursor: pointer;
}
.copy-btn:hover {
  border-color: var(--rule-strong);
}
.copy-feedback {
  font-family: var(--font-mono);
  font-size: 0.74rem;
  color: var(--accent);
  min-inline-size: 46px;
}
:focus-visible {
  outline: 2px solid var(--ink);
  outline-offset: 2px;
}

/* Main sections */
main { padding-block: 8px 64px; }
.section {
  padding-block: 36px;
  border-block-end: 1px solid var(--rule);
}
.section:last-child { border-block-end: 0; }
.section-heading {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  justify-content: space-between;
  gap: 14px 24px;
  margin-block-end: 20px;
}
.section-index {
  display: block;
  font-family: var(--font-mono);
  font-size: 0.74rem;
  color: var(--muted);
  margin-block-end: 4px;
}
.section-heading h2 {
  margin: 0;
  font-family: var(--font-serif);
  font-weight: 600;
  font-size: clamp(1.4rem, 2.2vw, 1.75rem);
  letter-spacing: -0.01em;
}
.section-heading p {
  margin: 6px 0 0;
  color: var(--muted);
  max-inline-size: 70ch;
  font-size: 0.9rem;
}
.controls {
  display: flex;
  align-items: center;
  gap: 10px;
}
.controls label {
  font-family: var(--font-mono);
  font-size: 0.76rem;
  color: var(--muted);
}
select {
  min-inline-size: 170px;
  padding: 6px 28px 6px 10px;
  border: 1px solid var(--rule);
  border-radius: 0;
  background: var(--surface);
  color: var(--ink);
  font-size: 0.84rem;
}

/* Booktabs scientific tables */
.table-wrap {
  overflow-x: auto;
  max-inline-size: 100%;
  container-type: inline-size;
}
table {
  inline-size: 100%;
  min-inline-size: 760px;
  border-collapse: collapse;
  border-block-start: 2px solid var(--rule-strong);
  border-block-end: 2px solid var(--rule-strong);
  font-size: 0.85rem;
}
th, td {
  padding: 10px 12px;
  text-align: left;
  vertical-align: top;
}
thead th {
  border-block-end: 1px solid var(--rule-strong);
  font-family: var(--font-mono);
  font-size: 0.72rem;
  font-weight: 600;
  color: var(--ink-secondary);
  letter-spacing: 0.02em;
  white-space: nowrap;
  background: var(--paper);
}
thead th:has(> .sort-btn) {
  padding: 0;
}
tbody tr + tr td,
tbody tr + tr th {
  border-block-start: 1px solid var(--rule-subtle);
}
tbody tr:hover {
  background: var(--paper-alt);
}
th.numeric, td.numeric {
  text-align: right;
  font-variant-numeric: tabular-nums;
}
.sort-btn {
  display: inline-flex;
  align-items: center;
  justify-content: flex-start;
  gap: 5px;
  inline-size: 100%;
  min-block-size: 36px;
  padding: 10px 12px;
  border: 0;
  background: transparent;
  cursor: pointer;
  font: inherit;
  color: inherit;
}
th.numeric .sort-btn {
  justify-content: flex-end;
}
.sort-btn:hover {
  color: var(--ink);
}
.sort-icon {
  font-size: 0.7rem;
  color: var(--muted);
}
th[aria-sort] {
  color: var(--ink);
}
th[aria-sort="ascending"] .sort-icon::after { content: "↑"; color: var(--ink); }
th[aria-sort="descending"] .sort-icon::after { content: "↓"; color: var(--ink); }
th:not([aria-sort]) .sort-icon::after { content: "↕"; opacity: 0.45; }

.rank-num {
  font-family: var(--font-mono);
  color: var(--muted);
}
.model-cell {
  font-family: var(--font-mono);
  font-weight: 600;
  font-size: 0.82rem;
  color: var(--ink);
  white-space: nowrap;
}
.style-tag {
  display: inline-block;
  padding: 1px 6px;
  border: 1px solid var(--rule);
  font-family: var(--font-mono);
  font-size: 0.72rem;
  color: var(--ink-secondary);
  background: var(--paper-alt);
  white-space: nowrap;
}
.metric-primary {
  font-family: var(--font-mono);
  font-weight: 600;
  color: var(--ink);
}
.metric-secondary {
  font-family: var(--font-mono);
  color: var(--ink-secondary);
}
.ci-sub {
  display: block;
  margin-block-start: 2px;
  font-family: var(--font-mono);
  font-size: 0.69rem;
  font-weight: 400;
  color: var(--muted);
  white-space: nowrap;
}
.score-rule {
  display: block;
  inline-size: 64px;
  block-size: 3px;
  margin-inline-start: auto;
  margin-block-start: 4px;
  background: var(--rule-subtle);
}
.score-rule-fill {
  display: block;
  block-size: 100%;
  background: var(--ink);
}

/* Breakdown plots */
.breakdown-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 32px;
}
.panel {
  padding-block-start: 12px;
  border-block-start: 1px solid var(--rule-strong);
}
.panel h3 {
  margin: 0 0 16px;
  font-family: var(--font-serif);
  font-size: 1.08rem;
  font-weight: 600;
}
.breakdown-row {
  padding-block: 10px;
  border-block-end: 1px solid var(--rule-subtle);
}
.breakdown-row:last-child { border-block-end: 0; }
.breakdown-label {
  font-family: var(--font-mono);
  font-size: 0.76rem;
  font-weight: 600;
  color: var(--ink);
  margin-block-end: 8px;
}
.breakdown-bars {
  display: grid;
  gap: 6px;
}
.model-bar-row {
  display: grid;
  grid-template-columns: minmax(110px, 185px) 1fr 48px;
  align-items: center;
  gap: 10px;
  font-family: var(--font-mono);
  font-size: 0.73rem;
}
.model-bar-name {
  color: var(--ink-secondary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.model-bar-track {
  block-size: 6px;
  background: var(--rule-subtle);
  position: relative;
}
.model-bar-fill {
  block-size: 100%;
}
.model-bar-value {
  text-align: right;
  font-variant-numeric: tabular-nums;
  color: var(--ink);
}
.legend {
  display: flex;
  flex-wrap: wrap;
  gap: 10px 20px;
  margin-block-start: 18px;
  padding-block-start: 12px;
  border-block-start: 1px solid var(--rule-subtle);
  font-family: var(--font-mono);
  font-size: 0.74rem;
  color: var(--ink-secondary);
}
.legend-item {
  display: inline-flex;
  align-items: center;
  gap: 7px;
}
.legend-swatch {
  inline-size: 10px;
  block-size: 10px;
  display: inline-block;
  border: 1px solid var(--rule-strong);
}

/* Case Inspector */
.case-layout {
  display: grid;
  grid-template-columns: 260px minmax(0, 1fr);
  gap: 28px;
  align-items: start;
}
.case-sidebar {
  border-block-start: 1px solid var(--rule-strong);
  padding-block-start: 12px;
}
.case-sidebar label {
  display: block;
  margin-block-end: 6px;
  font-family: var(--font-mono);
  font-size: 0.74rem;
  color: var(--muted);
}
.case-sidebar select {
  inline-size: 100%;
  margin-block-end: 12px;
}
.case-tabs {
  display: grid;
  border-block-start: 1px solid var(--rule-subtle);
}
.case-tab {
  position: relative;
  inline-size: 100%;
  border: 0;
  border-block-end: 1px solid var(--rule-subtle);
  padding: 8px 10px 8px 12px;
  text-align: left;
  cursor: pointer;
  background: transparent;
}
.case-tab:hover {
  background: var(--paper-alt);
}
.case-tab[aria-selected="true"] {
  background: var(--paper-alt);
}
.case-tab[aria-selected="true"]::before {
  content: "";
  position: absolute;
  inset-block: 0;
  inset-inline-start: 0;
  border-inline-start: 3px solid var(--rule-strong);
}
.case-tab-id {
  display: block;
  font-family: var(--font-mono);
  font-weight: 600;
  font-size: 0.79rem;
  color: var(--ink);
}
.case-tab-meta {
  display: block;
  font-size: 0.72rem;
  color: var(--muted);
  margin-block-start: 1px;
}

.case-detail {
  border: 1px solid var(--rule);
  background: var(--surface);
  padding: 24px;
  min-inline-size: 0;
}
.case-meta-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  padding-block-end: 14px;
  margin-block-end: 16px;
  border-block-end: 1px solid var(--rule-subtle);
}
.meta-tag {
  display: inline-block;
  padding: 2px 8px;
  border: 1px solid var(--rule);
  font-family: var(--font-mono);
  font-size: 0.73rem;
  color: var(--ink-secondary);
  background: var(--paper);
}
.meta-tag.primary {
  border-color: var(--rule-strong);
  color: var(--ink);
  font-weight: 600;
}
.case-detail h3 {
  margin: 0 0 8px;
  font-family: var(--font-serif);
  font-size: 1.08rem;
  font-weight: 600;
}
.query-box {
  margin: 0 0 16px;
  padding: 14px 16px;
  border: 1px solid var(--rule);
  background: var(--paper);
  font-family: var(--font-serif);
  font-size: 1.01rem;
  line-height: 1.55;
  color: var(--ink);
}
.subsection-title {
  margin: 22px 0 10px;
  font-family: var(--font-serif);
  font-size: 1.02rem;
  font-weight: 600;
}
.prompt-details {
  margin: 12px 0 18px;
  border: 1px solid var(--rule);
  background: var(--paper);
  padding: 8px 12px;
}
.prompt-details summary {
  cursor: pointer;
  font-family: var(--font-mono);
  font-size: 0.78rem;
  color: var(--ink-secondary);
}
.prompt-details h4 {
  margin: 12px 0 4px;
  font-family: var(--font-mono);
  font-size: 0.72rem;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--muted);
}
.prompt-details pre {
  margin: 0;
  padding: 12px;
  max-block-size: 280px;
  overflow: auto;
  border: 1px solid var(--rule-subtle);
  background: var(--surface);
  color: var(--ink);
  font-size: 0.74rem;
  line-height: 1.48;
  white-space: pre-wrap;
  word-break: break-word;
}
.gt-box {
  margin-block-start: 24px;
  padding-block-start: 18px;
  border-block-start: 2px solid var(--rule-strong);
}
.gt-note {
  margin: 2px 0 14px;
  color: var(--muted);
  font-size: 0.83rem;
}
.gt-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
  margin-block-end: 14px;
}
.gt-card {
  border: 1px solid var(--rule);
  padding: 10px 12px;
  background: var(--paper);
}
.gt-card h4 {
  margin: 0 0 6px;
  font-family: var(--font-mono);
  font-size: 0.71rem;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: var(--muted);
}
.id-list {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
}
.id-chip {
  padding: 1px 6px;
  border: 1px solid var(--rule);
  background: var(--accent-soft);
  color: var(--accent);
  font-family: var(--font-mono);
  font-size: 0.72rem;
}
.id-chip.forbidden {
  background: var(--warn-soft);
  color: var(--warn-ink);
}
.id-chip.muted {
  background: var(--surface);
  color: var(--muted);
}
.small-table {
  min-inline-size: 560px;
  font-size: 0.78rem;
}
.small-table th, .small-table td {
  padding: 7px 9px;
}
.skills-cell { min-inline-size: 200px; }
.skill-line { display: block; line-height: 1.45; }
.skill-code {
  font-family: var(--font-mono);
  font-size: 0.71rem;
  color: var(--ink);
  font-weight: 600;
}
.footer {
  padding-block: 24px 44px;
  border-block-start: 1px solid var(--rule);
  color: var(--muted);
  font-family: var(--font-mono);
  font-size: 0.75rem;
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: 8px 20px;
}
@media (forced-colors: active) {
  .score-rule-fill, .model-bar-fill { background: CanvasText; forced-color-adjust: none; }
}
@media (max-width: 920px) {
  .breakdown-grid { grid-template-columns: 1fr; }
  .case-layout { grid-template-columns: 1fr; }
  .case-tabs {
    display: flex;
    overflow-x: auto;
    border-block-end: 1px solid var(--rule);
  }
  .case-tab {
    flex: none;
    inline-size: auto;
    border-block-end: 0;
    border-inline-end: 1px solid var(--rule-subtle);
    padding: 8px 12px;
  }
  .case-tab[aria-selected="true"]::before {
    inset-block: auto 0;
    inset-inline: 0;
    border-inline-start: 0;
    border-block-end: 3px solid var(--rule-strong);
  }
  .container { inline-size: min(100% - 28px, 1160px); }
}
@media (max-width: 560px) {
  .gt-grid { grid-template-columns: 1fr; }
  .model-bar-row { grid-template-columns: 105px 1fr 44px; }
  .install-box { inline-size: 100%; justify-content: space-between; }
  .case-detail { padding: 16px; }
}
</style>
</head>
<body>
<a class="skip-link" href="#main">Skip to main content</a>
<header class="masthead">
  <div class="container">
    <div class="masthead-top">
      <span>Learning Analytics Evaluation Monograph · UFPA</span>
      <nav class="section-nav" aria-label="Section directory">
        <a href="#leaderboard-section">01. Leaderboard</a>
        <a href="#breakdown-section">02. Diagnostic Breakdown</a>
        <a href="#case-inspector">03. Case Inspector</a>
      </nav>
    </div>
    <h1>EduGround-Bench <span class="version">v0.1</span></h1>
    <p class="subtitle">Deterministic auditing of numeric fabrication and silent omission in educational LLM diagnostics, with rule-based ground truth and non-parametric 95% bootstrap confidence intervals.</p>
    <div class="masthead-bar">
      <div class="spec-strip" aria-label="Benchmark specifications">
        <span class="spec-item">__TOTAL_CASES__ Cases</span>
        <span class="spec-item">5 Trap Categories</span>
        <span class="spec-item">Deterministic Evaluator</span>
        <span class="spec-item">MIT License</span>
      </div>
      <div class="install-box">
        <code id="install-command">pip install eduground</code>
        <button class="copy-btn" id="copy-install" type="button">Copy</button>
        <span class="copy-feedback" id="copy-feedback" role="status" aria-live="polite"></span>
      </div>
    </div>
  </div>
</header>

<main id="main" class="container">
  <section class="section" id="leaderboard-section" aria-labelledby="leaderboard-title">
    <div class="section-heading">
      <div>
        <span class="section-index">Section 01 / Empirical Evaluation</span>
        <h2 id="leaderboard-title">Interactive Leaderboard</h2>
        <p>Audited performance across all 120 synthetic classrooms. Intervals report 95% percentile bootstrap bounds (2,000 resamples, seed 2027).</p>
      </div>
      <div class="controls">
        <label for="style-filter">Prompt style</label>
        <select id="style-filter" aria-label="Filter leaderboard by prompt style"></select>
      </div>
    </div>
    <p id="sort-status" class="sr-only" role="status" aria-live="polite"></p>
    <div class="table-wrap" tabindex="0" role="region" aria-labelledby="leaderboard-title">
      <table id="leaderboard-table">
        <caption class="sr-only">EduGround-Bench model evaluation leaderboard</caption>
        <thead>
          <tr>
            <th scope="col" data-sort="rank" data-type="number" class="numeric" aria-sort="ascending"><button class="sort-btn" type="button" aria-description="Sortable">Rank <span class="sort-icon" aria-hidden="true"></span></button></th>
            <th scope="col" data-sort="model_name" data-type="text"><button class="sort-btn" type="button" aria-description="Sortable">Model <span class="sort-icon" aria-hidden="true"></span></button></th>
            <th scope="col" data-sort="prompt_style" data-type="text"><button class="sort-btn" type="button" aria-description="Sortable">Prompt Style <span class="sort-icon" aria-hidden="true"></span></button></th>
            <th scope="col" data-sort="strict_pass_rate" data-type="number" class="numeric"><button class="sort-btn" type="button" aria-description="Sortable">Strict Pass <span class="sort-icon" aria-hidden="true"></span></button></th>
            <th scope="col" data-sort="composite_grounding_score" data-type="number" class="numeric"><button class="sort-btn" type="button" aria-description="Sortable">Composite <span class="sort-icon" aria-hidden="true"></span></button></th>
            <th scope="col" data-sort="silent_omission_rate" data-type="number" class="numeric"><button class="sort-btn" type="button" aria-description="Sortable">Silent Omission <span class="sort-icon" aria-hidden="true"></span></button></th>
            <th scope="col" data-sort="numeric_fabrication_rate" data-type="number" class="numeric"><button class="sort-btn" type="button" aria-description="Sortable">Fabrication <span class="sort-icon" aria-hidden="true"></span></button></th>
            <th scope="col" data-sort="authoritative_fact_recall" data-type="number" class="numeric"><button class="sort-btn" type="button" aria-description="Sortable">Fact Recall <span class="sort-icon" aria-hidden="true"></span></button></th>
            <th scope="col" data-sort="false_alarm_rate" data-type="number" class="numeric"><button class="sort-btn" type="button" aria-description="Sortable">False Alarm <span class="sort-icon" aria-hidden="true"></span></button></th>
            <th scope="col" data-sort="misconception_recall" data-type="number" class="numeric"><button class="sort-btn" type="button" aria-description="Sortable">Misconception <span class="sort-icon" aria-hidden="true"></span></button></th>
          </tr>
        </thead>
        <tbody id="leaderboard-body"></tbody>
      </table>
    </div>
  </section>

  <section class="section" id="breakdown-section" aria-labelledby="breakdown-title">
    <div class="section-heading">
      <div>
        <span class="section-index">Section 02 / Stratified Slices</span>
        <h2 id="breakdown-title">Trap Category &amp; Difficulty Breakdown</h2>
        <p>Mean composite grounding score (0 to 100) across the five diagnostic failure categories (24 cases each) and three classroom size tiers (40 cases each).</p>
      </div>
    </div>
    <div class="breakdown-grid">
      <article class="panel" aria-labelledby="trap-breakdown-title">
        <h3 id="trap-breakdown-title">By Trap Category</h3>
        <div id="trap-breakdown" class="breakdown-chart"></div>
      </article>
      <article class="panel" aria-labelledby="difficulty-breakdown-title">
        <h3 id="difficulty-breakdown-title">By Difficulty Tier</h3>
        <div id="difficulty-breakdown" class="breakdown-chart"></div>
      </article>
    </div>
    <div id="model-legend" class="legend" aria-label="Model color legend"></div>
  </section>

  <section class="section" id="case-inspector" aria-labelledby="inspector-title">
    <div class="section-heading">
      <div>
        <span class="section-index">Section 03 / Audit Specification</span>
        <h2 id="inspector-title">Interactive Case Inspector</h2>
        <p>Browse 15 stratified exemplar cases (one easy, medium, and hard classroom per trap category), including the teacher request, leak-free prompt tables, and deterministic ground truth.</p>
      </div>
    </div>
    <div class="case-layout">
      <aside class="case-sidebar" aria-label="Case navigation">
        <label for="case-select">Jump to exemplar case</label>
        <select id="case-select"></select>
        <div id="case-tabs" class="case-tabs" role="tablist" aria-label="Exemplar case tabs"></div>
      </aside>
      <article id="case-detail" class="case-detail" role="tabpanel"></article>
    </div>
  </section>
</main>

<footer class="container footer">
  <span>EduGround-Bench v0.1 · Reproducible offline evaluation artifact</span>
  <span>Seed 2027 · Zero PII · MIT License</span>
</footer>

<script id="eduground-data" type="application/json">__DATA_JSON__</script>
<script>
(function () {
  "use strict";
  const data = JSON.parse(document.getElementById("eduground-data").textContent);
  const entries = data.leaderboard.entries || [];
  const models = data.models || [];
  const cases = data.cases || [];
  const palette = ["#181816", "#1f4e3d", "#9a3412", "#3b5978", "#6d4c3d", "#5c4d7d", "#78716c"];
  const collator = new Intl.Collator(undefined, { numeric: true, sensitivity: "base" });

  const formatPercent = (value) => (Number(value) * 100).toFixed(2) + "%";
  const formatScore = (value) => Number(value).toFixed(2);
  const metricDisplay = (key, value) => key === "composite_grounding_score" ? formatScore(value) : formatPercent(value);

  const copyButton = document.getElementById("copy-install");
  const copyFeedback = document.getElementById("copy-feedback");
  copyButton.addEventListener("click", async () => {
    const command = document.getElementById("install-command").textContent;
    try {
      if (navigator.clipboard && navigator.clipboard.writeText) {
        await navigator.clipboard.writeText(command);
      } else {
        const area = document.createElement("textarea");
        area.value = command;
        area.setAttribute("readonly", "");
        area.style.position = "absolute";
        area.style.insetInlineStart = "-9999px";
        document.body.appendChild(area);
        area.select();
        document.execCommand("copy");
        document.body.removeChild(area);
      }
      copyFeedback.textContent = "Copied";
    } catch (error) {
      copyFeedback.textContent = "Failed";
    }
    window.setTimeout(() => { copyFeedback.textContent = ""; }, 1800);
  });

  const styleFilter = document.getElementById("style-filter");
  const styles = Array.from(new Set(entries.map((entry) => entry.prompt_style))).sort();
  const allStyles = document.createElement("option");
  allStyles.value = "all";
  allStyles.textContent = "All prompt styles";
  styleFilter.appendChild(allStyles);
  styles.forEach((style) => {
    const option = document.createElement("option");
    option.value = style;
    option.textContent = style;
    styleFilter.appendChild(option);
  });

  const state = { sortKey: "rank", sortDirection: "asc" };
  const sortableHeaders = Array.from(document.querySelectorAll("#leaderboard-table th[data-sort]"));
  const tbody = document.getElementById("leaderboard-body");
  const sortStatus = document.getElementById("sort-status");

  const makeMetricCell = (key, value, ciObj) => {
    const td = document.createElement("td");
    td.className = "numeric";
    td.dataset.value = String(Number(value));
    const isPrimary = key === "strict_pass_rate" || key === "composite_grounding_score";
    const span = document.createElement("span");
    span.className = isPrimary ? "metric-primary" : "metric-secondary";
    span.textContent = metricDisplay(key, value);
    td.appendChild(span);

    if (ciObj && typeof ciObj.lower === "number" && typeof ciObj.upper === "number") {
      const ciText = key === "composite_grounding_score"
        ? "[" + formatScore(ciObj.lower) + ", " + formatScore(ciObj.upper) + "]"
        : "[" + formatPercent(ciObj.lower) + ", " + formatPercent(ciObj.upper) + "]";
      const ciSpan = document.createElement("span");
      ciSpan.className = "ci-sub";
      ciSpan.textContent = ciText;
      td.appendChild(ciSpan);
    }
    if (key === "composite_grounding_score") {
      const rule = document.createElement("span");
      rule.className = "score-rule";
      const fill = document.createElement("span");
      fill.className = "score-rule-fill";
      fill.style.width = Math.max(0, Math.min(100, Number(value))).toFixed(1) + "%";
      rule.appendChild(fill);
      td.appendChild(rule);
    }
    return td;
  };

  const buildRow = (entry) => {
    const row = document.createElement("tr");
    row.dataset.promptStyle = entry.prompt_style;

    const rankCell = document.createElement("td");
    rankCell.className = "numeric rank-num";
    rankCell.dataset.value = String(entry.rank);
    rankCell.textContent = String(entry.rank);
    row.appendChild(rankCell);

    const modelCell = document.createElement("td");
    modelCell.className = "model-cell";
    modelCell.dataset.value = entry.model_name;
    modelCell.textContent = entry.model_name;
    row.appendChild(modelCell);

    const styleCell = document.createElement("td");
    styleCell.dataset.value = entry.prompt_style;
    const styleTag = document.createElement("span");
    styleTag.className = "style-tag";
    styleTag.textContent = entry.prompt_style;
    styleCell.appendChild(styleTag);
    row.appendChild(styleCell);

    [
      "strict_pass_rate",
      "composite_grounding_score",
      "silent_omission_rate",
      "numeric_fabrication_rate",
      "authoritative_fact_recall",
      "false_alarm_rate",
      "misconception_recall",
    ].forEach((key) => {
      const ciObj = key === "strict_pass_rate"
        ? entry.strict_pass_ci95
        : (key === "composite_grounding_score" ? entry.composite_ci95 : null);
      row.appendChild(makeMetricCell(key, entry[key], ciObj));
    });
    return row;
  };

  const allRows = entries.map((entry) => ({ entry, element: buildRow(entry) }));
  allRows.forEach(({ element }) => tbody.appendChild(element));

  const applyLeaderboardOrder = (announce) => {
    const selectedStyle = styleFilter.value || "all";
    const activeHeader = sortableHeaders.find((h) => h.dataset.sort === state.sortKey);
    const dataType = (activeHeader && activeHeader.dataset.type) || "number";
    const factor = state.sortDirection === "asc" ? 1 : -1;

    sortableHeaders.forEach((header) => {
      if (header.dataset.sort === state.sortKey) {
        header.setAttribute("aria-sort", state.sortDirection === "asc" ? "ascending" : "descending");
      } else {
        header.removeAttribute("aria-sort");
      }
    });

    const ordered = allRows.slice().sort((left, right) => {
      const lv = left.entry[state.sortKey];
      const rv = right.entry[state.sortKey];
      let cmp = dataType === "number"
        ? Number(lv) - Number(rv)
        : collator.compare(String(lv), String(rv));
      if (cmp === 0) cmp = left.entry.rank - right.entry.rank;
      return factor * cmp;
    });

    let visibleCount = 0;
    ordered.forEach(({ entry, element }) => {
      const visible = selectedStyle === "all" || entry.prompt_style === selectedStyle;
      element.hidden = !visible;
      if (visible) visibleCount += 1;
      if (typeof tbody.moveBefore === "function" && element.parentNode === tbody) {
        tbody.moveBefore(element, null);
      } else {
        tbody.appendChild(element);
      }
    });

    if (announce && activeHeader) {
      const dirText = state.sortDirection === "asc" ? "ascending" : "descending";
      sortStatus.textContent = "Sorted by " + activeHeader.textContent.trim() + ", " + dirText + ", " + visibleCount + " rows";
    }
  };

  sortableHeaders.forEach((header) => {
    const btn = header.querySelector(".sort-btn");
    btn.addEventListener("click", () => {
      const key = header.dataset.sort;
      if (state.sortKey === key) {
        state.sortDirection = state.sortDirection === "asc" ? "desc" : "asc";
      } else {
        state.sortKey = key;
        const lowerIsBetter = ["silent_omission_rate", "numeric_fabrication_rate", "false_alarm_rate"].includes(key);
        state.sortDirection = (key === "rank" || key === "model_name" || key === "prompt_style" || lowerIsBetter) ? "asc" : "desc";
      }
      applyLeaderboardOrder(true);
    });
  });
  styleFilter.addEventListener("change", () => applyLeaderboardOrder(true));

  const hasMultiStyles = new Set(models.map((m) => m.prompt_style)).size > 1;
  const modelKey = (model) => model.model_name + "::" + model.prompt_style;
  const modelDisplayName = (model) => hasMultiStyles && model.prompt_style !== "zero_shot"
    ? model.model_name + " (" + model.prompt_style + ")"
    : model.model_name;
  const modelColor = (model) => {
    const key = modelKey(model);
    const index = models.findIndex((m) => modelKey(m) === key);
    return palette[(index < 0 ? 0 : index) % palette.length];
  };

  const renderLegend = () => {
    const legend = document.getElementById("model-legend");
    legend.textContent = "";
    models.forEach((model) => {
      const item = document.createElement("span");
      item.className = "legend-item";
      const swatch = document.createElement("span");
      swatch.className = "legend-swatch";
      swatch.style.background = modelColor(model);
      item.appendChild(swatch);
      item.appendChild(document.createTextNode(model.model_name + " (" + model.prompt_style + ")"));
      legend.appendChild(item);
    });
  };

  const renderBreakdown = (containerId, field, labels) => {
    const container = document.getElementById(containerId);
    container.textContent = "";
    labels.forEach((label) => {
      const row = document.createElement("div");
      row.className = "breakdown-row";
      const title = document.createElement("div");
      title.className = "breakdown-label";
      title.textContent = label.replace(/_/g, " ");
      row.appendChild(title);
      const bars = document.createElement("div");
      bars.className = "breakdown-bars";

      models.forEach((model) => {
        const metricsBySlice = model[field] || {};
        const metrics = metricsBySlice[label];
        if (!metrics) return;
        const item = document.createElement("div");
        item.className = "model-bar-row";
        item.title = modelDisplayName(model) + " | " + label + " | composite " + formatScore(metrics.composite_grounding_score) + " | strict " + formatPercent(metrics.strict_pass_rate);
        const name = document.createElement("span");
        name.className = "model-bar-name";
        name.textContent = modelDisplayName(model);
        const track = document.createElement("div");
        track.className = "model-bar-track";
        const fill = document.createElement("div");
        fill.className = "model-bar-fill";
        fill.style.width = Math.max(0, Math.min(100, Number(metrics.composite_grounding_score))).toFixed(1) + "%";
        fill.style.background = modelColor(model);
        track.appendChild(fill);
        const value = document.createElement("span");
        value.className = "model-bar-value";
        value.textContent = formatScore(metrics.composite_grounding_score);
        item.appendChild(name);
        item.appendChild(track);
        item.appendChild(value);
        bars.appendChild(item);
      });
      row.appendChild(bars);
      container.appendChild(row);
    });
  };

  const trapLabels = (data.benchmark && data.benchmark.trap_categories) || [];
  const difficultyLabels = (data.benchmark && data.benchmark.difficulties) || [];
  renderBreakdown("trap-breakdown", "by_trap_category", trapLabels);
  renderBreakdown("difficulty-breakdown", "by_difficulty", difficultyLabels);
  renderLegend();

  const caseSelect = document.getElementById("case-select");
  const caseTabs = document.getElementById("case-tabs");
  const caseDetail = document.getElementById("case-detail");
  let activeCaseId = cases.length ? cases[0].case_id : "";

  const escapeHtml = (value) => String(value)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");

  const renderChips = (values, className) => {
    if (!values || !values.length) return '<span class="id-chip muted">None</span>';
    return values.map((value) => '<span class="id-chip ' + (className || "") + '">' + escapeHtml(value) + "</span>").join("");
  };

  const renderAuthoritativeNumbers = (numbers) => {
    const entriesList = Object.entries(numbers || {});
    if (!entriesList.length) return '<span class="id-chip muted">None</span>';
    return '<div class="table-wrap" tabindex="0" role="region" aria-label="Expected authoritative numbers"><table class="small-table"><thead><tr><th scope="col">Authoritative key</th><th scope="col" class="numeric">Expected value</th></tr></thead><tbody>' +
      entriesList.map(([key, value]) => '<tr><td class="mono">' + escapeHtml(key) + '</td><td class="numeric mono">' + escapeHtml(Number(value).toFixed(2)) + "</td></tr>").join("") +
      "</tbody></table></div>";
  };

  const renderCaseDetail = (caseId) => {
    const selected = cases.find((item) => item.case_id === caseId) || cases[0];
    if (!selected) return;
    activeCaseId = selected.case_id;
    caseSelect.value = activeCaseId;
    const tabButtons = Array.from(caseTabs.querySelectorAll(".case-tab"));
    tabButtons.forEach((tab) => {
      const isActive = tab.dataset.caseId === activeCaseId;
      tab.setAttribute("aria-selected", isActive ? "true" : "false");
      tab.tabIndex = isActive ? 0 : -1;
      if (isActive) {
        caseDetail.setAttribute("aria-labelledby", tab.id);
      }
    });

    const classroom = selected.classroom || {};
    const students = classroom.students || [];
    const groundTruth = selected.ground_truth || {};
    const requiredSet = new Set(groundTruth.required_student_ids || []);
    const forbiddenSet = new Set(groundTruth.forbidden_student_ids || []);
    const studentRows = students.map((student) => {
      const studentId = String(student.student_id);
      const tags = [];
      if (requiredSet.has(studentId)) tags.push('<span class="id-chip">target</span>');
      if (forbiddenSet.has(studentId)) tags.push('<span class="id-chip muted">non-target</span>');
      const skills = (student.skills || []).map((skill) =>
        '<span class="skill-line"><span class="skill-code">' + escapeHtml(skill.skill_code) + "</span> " +
        escapeHtml(skill.mastery_score.toFixed(2)) +
        (skill.detected_misconception ? " (" + escapeHtml(skill.detected_misconception) + ")" : "") +
        "</span>"
      ).join("");
      return "<tr>" +
        '<td><span class="mono">' + escapeHtml(studentId) + "</span> " + tags.join(" ") + "</td>" +
        "<td>" + escapeHtml(student.student_alias) + "</td>" +
        '<td class="numeric">' + Number(student.attendance_rate).toFixed(2) + "</td>" +
        '<td class="mono">[' + (student.recent_scores || []).map((score) => Number(score).toFixed(1)).join(", ") + "]</td>" +
        '<td class="numeric">' + Number(student.mean_score).toFixed(2) + "</td>" +
        '<td class="numeric">' + (Number(student.score_trend_delta) >= 0 ? "+" : "") + Number(student.score_trend_delta).toFixed(2) + "</td>" +
        '<td class="skills-cell">' + skills + "</td>" +
        "</tr>";
    }).join("");
    const prompt = selected.prompt || {};
    const misconceptions = groundTruth.required_misconceptions || [];
    const validUniverse = groundTruth.valid_numeric_universe || [];

    caseDetail.innerHTML =
      '<div class="case-meta-row">' +
        '<span class="meta-tag primary">' + escapeHtml(selected.case_id) + "</span>" +
        '<span class="meta-tag">' + escapeHtml(selected.trap_category) + "</span>" +
        '<span class="meta-tag">difficulty: ' + escapeHtml(selected.difficulty) + "</span>" +
        '<span class="meta-tag">' + escapeHtml(studentRows ? String(students.length) + " students" : "Classroom") + "</span>" +
      "</div>" +
      "<h3>Teacher Request</h3>" +
      '<p class="query-box">' + escapeHtml(selected.teacher_query) + "</p>" +
      '<details class="prompt-details"><summary>Inspect rendered prompt (zero_shot, leak-free snapshot)</summary>' +
        "<h4>System prompt</h4><pre>" + escapeHtml(prompt.system || "") + "</pre>" +
        "<h4>User prompt</h4><pre>" + escapeHtml(prompt.user || "") + "</pre>" +
      "</details>" +
      '<h3 class="subsection-title">Observable Classroom Roster</h3>' +
      '<div class="table-wrap" tabindex="0" role="region" aria-label="Classroom student roster"><table class="small-table"><thead><tr>' +
        '<th scope="col">Student ID</th><th scope="col">Alias</th><th scope="col" class="numeric">Attendance</th><th scope="col">Recent scores</th>' +
        '<th scope="col" class="numeric">Mean</th><th scope="col" class="numeric">Trend delta</th><th scope="col">Skills &amp; recorded misconceptions</th>' +
      "</tr></thead><tbody>" + studentRows + "</tbody></table></div>" +
      '<div class="gt-box"><h3>Authoritative Ground Truth</h3>' +
        '<p class="gt-note">Deterministic audit target evaluated without an LLM judge.</p>' +
        '<div class="gt-grid">' +
          '<div class="gt-card"><h4>Required Student IDs</h4><div class="id-list">' + renderChips(groundTruth.required_student_ids, "") + "</div></div>" +
          '<div class="gt-card"><h4>Forbidden Student IDs</h4><div class="id-list">' + renderChips(groundTruth.forbidden_student_ids, "forbidden") + "</div></div>" +
          '<div class="gt-card"><h4>Required Misconceptions</h4><div class="id-list">' +
            (misconceptions.length ? misconceptions.map((label) => '<span class="id-chip">' + escapeHtml(label) + "</span>").join("") : '<span class="id-chip muted">None</span>') +
          "</div></div>" +
          '<div class="gt-card"><h4>Valid Numeric Universe</h4><div class="id-list"><span class="id-chip muted">' + validUniverse.length + " grounded values</span></div></div>" +
        "</div>" +
        '<h4 class="subsection-title">Expected Authoritative Numbers</h4>' +
        renderAuthoritativeNumbers(groundTruth.authoritative_numbers) +
      "</div>";
  };

  cases.forEach((item, idx) => {
    const option = document.createElement("option");
    option.value = item.case_id;
    option.textContent = item.case_id + " / " + item.trap_category.replace(/_/g, " ") + " (" + item.difficulty + ")";
    caseSelect.appendChild(option);

    const tab = document.createElement("button");
    tab.type = "button";
    tab.id = "tab-" + item.case_id;
    tab.className = "case-tab";
    tab.dataset.caseId = item.case_id;
    tab.setAttribute("role", "tab");
    tab.setAttribute("aria-selected", idx === 0 ? "true" : "false");
    tab.tabIndex = idx === 0 ? 0 : -1;
    tab.innerHTML = '<span class="case-tab-id">' + escapeHtml(item.case_id) + '</span><span class="case-tab-meta">' + escapeHtml(item.trap_category.replace(/_/g, " ")) + " · " + escapeHtml(item.difficulty) + "</span>";
    tab.addEventListener("click", () => {
      renderCaseDetail(item.case_id);
      tab.scrollIntoView({ block: "nearest", inline: "nearest" });
    });
    caseTabs.appendChild(tab);
  });

  caseTabs.addEventListener("keydown", (event) => {
    const tabButtons = Array.from(caseTabs.querySelectorAll(".case-tab"));
    const currentIndex = tabButtons.indexOf(document.activeElement);
    if (currentIndex === -1) return;
    let nextIndex = -1;
    if (event.key === "ArrowDown" || event.key === "ArrowRight") {
      nextIndex = (currentIndex + 1) % tabButtons.length;
    } else if (event.key === "ArrowUp" || event.key === "ArrowLeft") {
      nextIndex = (currentIndex - 1 + tabButtons.length) % tabButtons.length;
    } else if (event.key === "Home") {
      nextIndex = 0;
    } else if (event.key === "End") {
      nextIndex = tabButtons.length - 1;
    }
    if (nextIndex !== -1) {
      event.preventDefault();
      const targetTab = tabButtons[nextIndex];
      targetTab.focus();
      renderCaseDetail(targetTab.dataset.caseId);
      targetTab.scrollIntoView({ block: "nearest", inline: "nearest" });
    }
  });
  caseSelect.addEventListener("change", () => renderCaseDetail(caseSelect.value));

  applyLeaderboardOrder(false);
  if (activeCaseId) renderCaseDetail(activeCaseId);
})();
</script>
</body>
</html>
"""
    return (
        template.replace("__TOTAL_CASES__", str(total_cases))
        .replace("__DATA_JSON__", embedded_json)
    )


def export_static_site(
    results_dir: Path,
    dataset_path: Path,
    out_dir: Path,
) -> Path:
    """Export an offline, self-contained EduGround-Bench leaderboard website.

    The exporter loads every valid suite report in ``results_dir`` and the
    benchmark cases in ``dataset_path``, selects 15 stratified exemplar cases,
    writes ``leaderboard_data.json`` plus ``index.html``, and returns the path
    to the generated HTML entry point.
    """

    results_path = Path(results_dir)
    dataset_file = Path(dataset_path)
    output_directory = Path(out_dir)

    reports = load_reports_from_dir(results_path)
    if not reports:
        raise ValueError(f"No valid evaluation reports found in {results_path}")
    cases = load_jsonl(dataset_file)
    payload = _build_payload(reports, cases)

    output_directory.mkdir(parents=True, exist_ok=True)
    data_path = output_directory / _SITE_DATA_FILENAME
    data_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    html_path = output_directory / _SITE_HTML_FILENAME
    html_path.write_text(
        _render_html(payload, total_cases=len(cases)),
        encoding="utf-8",
    )
    return html_path
