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
<title>EduGround-Bench v0.1 — Deterministic Grounding Audit</title>
<style>
:root {
  --navy: #102a43;
  --navy-deep: #081c2e;
  --teal: #0f766e;
  --teal-bright: #14b8a6;
  --sky: #2563eb;
  --amber: #b45309;
  --red: #b91c1c;
  --ink: #17212b;
  --muted: #5b6b7c;
  --line: #d9e2ec;
  --surface: #ffffff;
  --canvas: #f4f7fa;
  --soft-blue: #e8f1fb;
  --soft-teal: #e6f6f3;
  --soft-red: #fdecec;
  --radius: 16px;
  --shadow: 0 16px 42px rgba(16, 42, 67, 0.09);
}
* { box-sizing: border-box; }
html { scroll-behavior: smooth; }
body {
  margin: 0;
  color: var(--ink);
  background: var(--canvas);
  font-family: ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
  line-height: 1.55;
  -webkit-font-smoothing: antialiased;
}
button, select { font: inherit; }
code, pre, .mono { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, "Liberation Mono", monospace; }
a { color: var(--teal); }
.skip-link {
  position: absolute;
  left: -999px;
  top: 8px;
  background: var(--surface);
  color: var(--navy);
  padding: 10px 14px;
  border-radius: 8px;
  z-index: 100;
}
.skip-link:focus { left: 12px; }
.container { width: min(1240px, calc(100% - 40px)); margin: 0 auto; }
.hero {
  color: #fff;
  background:
    radial-gradient(circle at 86% 14%, rgba(20, 184, 166, 0.34), transparent 34%),
    radial-gradient(circle at 10% 110%, rgba(37, 99, 235, 0.30), transparent 38%),
    linear-gradient(132deg, var(--navy-deep) 0%, var(--navy) 54%, #163e56 100%);
  padding: 62px 0 54px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.12);
}
.eyebrow {
  text-transform: uppercase;
  letter-spacing: 0.16em;
  font-size: 0.74rem;
  font-weight: 800;
  color: #99f6e4;
  margin-bottom: 12px;
}
.hero h1 {
  margin: 0;
  font-size: clamp(2.35rem, 5vw, 4.4rem);
  line-height: 1.04;
  letter-spacing: -0.035em;
}
.hero h1 .version {
  display: inline-block;
  vertical-align: middle;
  font-size: 0.34em;
  letter-spacing: 0.02em;
  padding: 6px 12px;
  margin-left: 8px;
  border: 1px solid rgba(153, 246, 228, 0.55);
  border-radius: 999px;
  color: #ccfbf1;
  background: rgba(15, 118, 110, 0.32);
}
.subtitle {
  max-width: 820px;
  margin: 18px 0 22px;
  font-size: clamp(1.02rem, 1.6vw, 1.2rem);
  color: #d9e7f3;
}
.badges { display: flex; flex-wrap: wrap; gap: 10px; margin-bottom: 24px; }
.badge {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 7px 13px;
  border-radius: 999px;
  border: 1px solid rgba(255, 255, 255, 0.22);
  background: rgba(255, 255, 255, 0.10);
  color: #f0f9ff;
  font-size: 0.82rem;
  font-weight: 650;
  backdrop-filter: blur(4px);
}
.install-box {
  display: inline-flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
  padding: 9px 10px 9px 16px;
  border-radius: 12px;
  border: 1px solid rgba(255, 255, 255, 0.20);
  background: rgba(3, 15, 27, 0.46);
}
.install-box code { color: #e6fffb; font-size: 0.95rem; }
.copy-btn {
  border: 0;
  border-radius: 8px;
  padding: 8px 13px;
  cursor: pointer;
  color: var(--navy-deep);
  background: #99f6e4;
  font-weight: 750;
}
.copy-btn:hover { background: #ccfbf1; }
.copy-btn:focus-visible, select:focus-visible, button:focus-visible, summary:focus-visible {
  outline: 3px solid #fbbf24;
  outline-offset: 2px;
}
.copy-feedback { font-size: 0.8rem; color: #ccfbf1; min-width: 68px; }
main { padding: 34px 0 64px; }
.section {
  margin-top: 26px;
  padding: 26px;
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: var(--radius);
  box-shadow: var(--shadow);
}
.section:first-child { margin-top: 0; }
.section-heading {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  justify-content: space-between;
  gap: 14px 24px;
  margin-bottom: 18px;
}
.section-heading h2 { margin: 0; font-size: clamp(1.4rem, 2.5vw, 2rem); letter-spacing: -0.025em; }
.section-heading p { margin: 6px 0 0; color: var(--muted); max-width: 760px; }
.controls { display: flex; align-items: center; flex-wrap: wrap; gap: 10px; }
.controls label { font-size: 0.82rem; font-weight: 700; color: var(--muted); }
select {
  min-width: 180px;
  padding: 9px 34px 9px 11px;
  border: 1px solid #b8c7d8;
  border-radius: 9px;
  color: var(--ink);
  background: #fff;
}
.table-wrap { overflow-x: auto; border: 1px solid var(--line); border-radius: 12px; }
table { width: 100%; border-collapse: collapse; font-size: 0.88rem; }
th, td { padding: 12px 13px; border-bottom: 1px solid var(--line); text-align: left; vertical-align: middle; }
thead th {
  position: sticky;
  top: 0;
  z-index: 2;
  color: var(--navy);
  background: #f0f5fa;
  font-size: 0.76rem;
  letter-spacing: 0.025em;
  text-transform: uppercase;
  white-space: nowrap;
}
tbody tr:last-child td { border-bottom: 0; }
tbody tr:hover { background: #f8fbfd; }
th.numeric, td.numeric { text-align: right; }
.sort-btn {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  border: 0;
  padding: 0;
  color: inherit;
  background: transparent;
  cursor: pointer;
  text-transform: inherit;
  letter-spacing: inherit;
  font-weight: 800;
}
.sort-btn:hover { color: var(--teal); }
.sort-indicator { color: #94a3b8; font-size: 0.78rem; }
th[aria-sort="ascending"] .sort-indicator, th[aria-sort="descending"] .sort-indicator { color: var(--teal); }
.model-cell { font-weight: 750; color: var(--navy); white-space: nowrap; }
.style-pill {
  display: inline-block;
  padding: 3px 8px;
  border-radius: 999px;
  background: var(--soft-blue);
  color: #1e40af;
  font-size: 0.73rem;
  font-weight: 700;
  white-space: nowrap;
}
.rank-pill { display: inline-flex; min-width: 27px; justify-content: center; padding: 2px 7px; border-radius: 7px; background: #e2e8f0; color: var(--navy); font-weight: 750; }
.rank-1 { background: #fef3c7; color: #92400e; }
.metric-cell { min-width: 126px; }
.bar-track {
  width: 100%;
  height: 7px;
  margin-bottom: 5px;
  border-radius: 999px;
  background: #e8eef5;
  overflow: hidden;
}
.bar-fill { display: block; height: 100%; border-radius: 999px; background: var(--teal-bright); }
.bar-fill.positive { background: linear-gradient(90deg, #0f766e, #2dd4bf); }
.bar-fill.neutral { background: linear-gradient(90deg, #2563eb, #60a5fa); }
.bar-fill.warning { background: linear-gradient(90deg, #d97706, #fbbf24); }
.bar-fill.danger { background: linear-gradient(90deg, #b91c1c, #f87171); }
.metric-value { font-variant-numeric: tabular-nums; font-weight: 650; }
.breakdown-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 18px; }
.panel { border: 1px solid var(--line); border-radius: 12px; padding: 18px; background: #fbfdff; }
.panel h3 { margin: 0 0 14px; font-size: 1.04rem; color: var(--navy); }
.breakdown-row { margin-bottom: 16px; }
.breakdown-row:last-child { margin-bottom: 0; }
.breakdown-label { font-size: 0.83rem; font-weight: 750; color: var(--navy); margin-bottom: 7px; }
.breakdown-bars { display: grid; gap: 6px; }
.model-bar-row { display: grid; grid-template-columns: minmax(100px, 142px) 1fr 52px; align-items: center; gap: 8px; font-size: 0.77rem; }
.model-bar-name { color: var(--muted); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.model-bar-track { height: 10px; border-radius: 999px; background: #e8eef5; overflow: hidden; }
.model-bar-fill { height: 100%; border-radius: 999px; }
.model-bar-value { text-align: right; font-variant-numeric: tabular-nums; font-weight: 700; color: var(--navy); }
.legend { display: flex; flex-wrap: wrap; gap: 14px; margin-top: 15px; font-size: 0.8rem; color: var(--muted); }
.legend-item { display: inline-flex; align-items: center; gap: 6px; }
.legend-swatch { width: 11px; height: 11px; border-radius: 3px; display: inline-block; }
.case-layout { display: grid; grid-template-columns: 290px minmax(0, 1fr); gap: 20px; align-items: start; }
.case-sidebar { border: 1px solid var(--line); border-radius: 12px; padding: 15px; background: #fbfdff; }
.case-sidebar label { display: block; margin-bottom: 6px; font-size: 0.8rem; font-weight: 750; color: var(--muted); }
.case-sidebar select { width: 100%; margin-bottom: 12px; }
.case-tabs { display: grid; gap: 7px; }
.case-tab {
  width: 100%;
  border: 1px solid transparent;
  border-radius: 9px;
  padding: 9px 10px;
  text-align: left;
  cursor: pointer;
  color: var(--ink);
  background: transparent;
  transition: background 140ms ease, border-color 140ms ease;
}
.case-tab:hover { background: #edf5fb; border-color: #c6d9ec; }
.case-tab.active { background: var(--soft-teal); border-color: #8fd8cd; }
.case-tab-id { display: block; font-weight: 800; color: var(--navy); font-size: 0.84rem; }
.case-tab-meta { display: block; color: var(--muted); font-size: 0.7rem; margin-top: 2px; text-transform: capitalize; }
.case-detail { border: 1px solid var(--line); border-radius: 12px; padding: 20px; background: #fff; min-width: 0; }
.case-meta-row { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; margin-bottom: 12px; }
.pill { display: inline-block; padding: 4px 9px; border-radius: 999px; font-size: 0.74rem; font-weight: 750; background: #e6eef7; color: var(--navy); }
.pill.trap { background: #e0f2fe; color: #075985; }
.pill.difficulty { background: #fef3c7; color: #92400e; text-transform: capitalize; }
.case-detail h3 { margin: 0 0 8px; color: var(--navy); font-size: 1.16rem; }
.query-box { margin: 0 0 18px; padding: 14px 15px; border-left: 4px solid var(--teal); border-radius: 0 10px 10px 0; background: var(--soft-teal); color: #163c3a; }
.subsection-title { margin: 20px 0 9px; font-size: 0.95rem; color: var(--navy); }
.prompt-details { margin: 12px 0 18px; border: 1px solid var(--line); border-radius: 10px; padding: 10px 13px; background: #fbfdff; }
.prompt-details summary { cursor: pointer; font-weight: 750; color: var(--navy); }
.prompt-details h4 { margin: 13px 0 5px; font-size: 0.77rem; text-transform: uppercase; letter-spacing: 0.06em; color: var(--muted); }
.prompt-details pre { margin: 0; padding: 11px; max-height: 300px; overflow: auto; border-radius: 8px; background: #0d2236; color: #e6f4ff; font-size: 0.73rem; line-height: 1.5; white-space: pre-wrap; word-break: break-word; }
.gt-box { margin-top: 18px; border: 1px solid #b9dfd8; border-radius: 11px; padding: 16px; background: #f4fcfa; }
.gt-box h3 { margin: 0 0 5px; font-size: 1.03rem; color: #0b4f48; }
.gt-note { margin: 0 0 12px; color: #3d635f; font-size: 0.8rem; }
.gt-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; margin-bottom: 12px; }
.gt-card { border: 1px solid #cbe7e2; border-radius: 9px; padding: 10px 12px; background: #fff; }
.gt-card h4 { margin: 0 0 5px; font-size: 0.76rem; text-transform: uppercase; letter-spacing: 0.05em; color: #47706b; }
.id-list { display: flex; flex-wrap: wrap; gap: 5px; }
.id-chip { padding: 2px 7px; border-radius: 6px; background: #e2f3ef; color: #115e59; font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: 0.72rem; font-weight: 700; }
.id-chip.forbidden { background: #fde8e8; color: #991b1b; }
.id-chip.muted { background: #eef2f6; color: var(--muted); font-family: inherit; font-weight: 500; }
.small-table { font-size: 0.78rem; }
.small-table th, .small-table td { padding: 8px 9px; }
.small-table thead th { position: static; }
.skills-cell { min-width: 190px; }
.skill-line { display: block; white-space: nowrap; }
.skill-code { color: #0f766e; font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: 0.7rem; }
.footer { padding: 22px 0 40px; color: var(--muted); font-size: 0.8rem; text-align: center; }
@media (max-width: 900px) {
  .breakdown-grid { grid-template-columns: 1fr; }
  .case-layout { grid-template-columns: 1fr; }
  .case-tabs { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .container { width: min(100% - 26px, 1240px); }
  .section { padding: 19px; }
}
@media (max-width: 560px) {
  .hero { padding: 42px 0 36px; }
  .case-tabs { grid-template-columns: 1fr; }
  .gt-grid { grid-template-columns: 1fr; }
  .model-bar-row { grid-template-columns: 88px 1fr 46px; }
  .install-box { width: 100%; }
  .install-box code { overflow-wrap: anywhere; }
}
</style>
</head>
<body>
<a class="skip-link" href="#main">Skip to main content</a>
<header class="hero">
  <div class="container">
    <div class="eyebrow">Open Research Benchmark · Learning Analytics</div>
    <h1>EduGround-Bench <span class="version">v0.1</span></h1>
    <p class="subtitle">Deterministic auditing of numeric fabrication and silent omission in educational LLM diagnostics, built for trustworthy Learning Analytics and AI-in-education evaluation.</p>
    <div class="badges" aria-label="Benchmark facts">
      <span class="badge">__TOTAL_CASES__ Cases</span>
      <span class="badge">5 Trap Categories</span>
      <span class="badge">Deterministic Evaluator</span>
      <span class="badge">MIT License</span>
    </div>
    <div class="install-box">
      <code id="install-command">pip install eduground</code>
      <button class="copy-btn" id="copy-install" type="button">Copy command</button>
      <span class="copy-feedback" id="copy-feedback" role="status" aria-live="polite"></span>
    </div>
  </div>
</header>

<main id="main" class="container">
  <section class="section" id="leaderboard-section" aria-labelledby="leaderboard-title">
    <div class="section-heading">
      <div>
        <h2 id="leaderboard-title">Interactive Leaderboard</h2>
        <p>Compare grounded models across strict accuracy, authoritative fact recall, omission, fabrication, and misconception coverage. Click any metric column to sort.</p>
      </div>
      <div class="controls">
        <label for="style-filter">Prompt Style</label>
        <select id="style-filter" aria-label="Filter leaderboard by prompt style"></select>
      </div>
    </div>
    <div class="table-wrap">
      <table id="leaderboard-table">
        <thead>
          <tr>
            <th scope="col" data-sort="rank" class="numeric"><button class="sort-btn" type="button">Rank <span class="sort-indicator">↕</span></button></th>
            <th scope="col" data-sort="model_name"><button class="sort-btn" type="button">Model <span class="sort-indicator">↕</span></button></th>
            <th scope="col" data-sort="prompt_style"><button class="sort-btn" type="button">Prompt Style <span class="sort-indicator">↕</span></button></th>
            <th scope="col" data-sort="strict_pass_rate" class="numeric"><button class="sort-btn" type="button">Strict Pass Rate <span class="sort-indicator">↕</span></button></th>
            <th scope="col" data-sort="composite_grounding_score" class="numeric"><button class="sort-btn" type="button">Composite Score <span class="sort-indicator">↕</span></button></th>
            <th scope="col" data-sort="silent_omission_rate" class="numeric"><button class="sort-btn" type="button">Silent Omission Rate <span class="sort-indicator">↕</span></button></th>
            <th scope="col" data-sort="numeric_fabrication_rate" class="numeric"><button class="sort-btn" type="button">Numeric Fabrication Rate <span class="sort-indicator">↕</span></button></th>
            <th scope="col" data-sort="authoritative_fact_recall" class="numeric"><button class="sort-btn" type="button">Fact Recall <span class="sort-indicator">↕</span></button></th>
            <th scope="col" data-sort="false_alarm_rate" class="numeric"><button class="sort-btn" type="button">False Alarm Rate <span class="sort-indicator">↕</span></button></th>
            <th scope="col" data-sort="misconception_recall" class="numeric"><button class="sort-btn" type="button">Misconception Recall <span class="sort-indicator">↕</span></button></th>
          </tr>
        </thead>
        <tbody id="leaderboard-body"></tbody>
      </table>
    </div>
  </section>

  <section class="section" id="breakdown-section" aria-labelledby="breakdown-title">
    <div class="section-heading">
      <div>
        <h2 id="breakdown-title">Trap Category &amp; Difficulty Breakdown</h2>
        <p>Composite grounding scores reveal where each model degrades across the five diagnostic traps and three difficulty levels. Higher bars indicate stronger grounding.</p>
      </div>
    </div>
    <div class="breakdown-grid">
      <article class="panel" aria-labelledby="trap-breakdown-title">
        <h3 id="trap-breakdown-title">Breakdown by Trap Category</h3>
        <div id="trap-breakdown" class="breakdown-chart"></div>
      </article>
      <article class="panel" aria-labelledby="difficulty-breakdown-title">
        <h3 id="difficulty-breakdown-title">Breakdown by Difficulty</h3>
        <div id="difficulty-breakdown" class="breakdown-chart"></div>
      </article>
    </div>
    <div id="model-legend" class="legend" aria-label="Model color legend"></div>
  </section>

  <section class="section" id="case-inspector" aria-labelledby="inspector-title">
    <div class="section-heading">
      <div>
        <h2 id="inspector-title">Interactive Case Inspector</h2>
        <p>Inspect 15 stratified exemplar cases—one easy, medium, and hard case for every trap category—including the teacher query, classroom snapshot table, rendered prompt, and authoritative ground truth audited by the evaluator.</p>
      </div>
    </div>
    <div class="case-layout">
      <aside class="case-sidebar" aria-label="Case navigation">
        <label for="case-select">Select an exemplar case</label>
        <select id="case-select"></select>
        <div id="case-tabs" class="case-tabs" role="tablist" aria-label="Exemplar case tabs"></div>
      </aside>
      <article id="case-detail" class="case-detail" aria-live="polite"></article>
    </div>
  </section>
</main>

<footer class="footer">
  <div class="container">EduGround-Bench v0.1 · Deterministic, reproducible, and offline-ready benchmark artifacts · MIT License</div>
</footer>

<script id="eduground-data" type="application/json">__DATA_JSON__</script>
<script>
(function () {
  "use strict";
  const data = JSON.parse(document.getElementById("eduground-data").textContent);
  const entries = data.leaderboard.entries || [];
  const models = data.models || [];
  const cases = data.cases || [];
  const palette = ["#0f766e", "#2563eb", "#b45309", "#7c3aed", "#be123c", "#0369a1", "#4d7c0f"];

  const formatPercent = (value) => (Number(value) * 100).toFixed(2) + "%";
  const formatScore = (value) => Number(value).toFixed(2);
  const metricClass = (key) => {
    if (key === "strict_pass_rate" || key === "composite_grounding_score" || key === "authoritative_fact_recall" || key === "misconception_recall") return "positive";
    if (key === "silent_omission_rate" || key === "numeric_fabrication_rate" || key === "false_alarm_rate") return "danger";
    return "neutral";
  };
  const metricBarValue = (key, value) => {
    const raw = key === "composite_grounding_score" ? Number(value) : Number(value) * 100;
    return Math.max(0, Math.min(100, raw));
  };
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
        area.style.left = "-9999px";
        document.body.appendChild(area);
        area.select();
        document.execCommand("copy");
        document.body.removeChild(area);
      }
      copyFeedback.textContent = "Copied";
    } catch (error) {
      copyFeedback.textContent = "Copy failed";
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

  const makeMetricCell = (key, value, ciObj) => {
    const td = document.createElement("td");
    td.className = "numeric metric-cell";
    const track = document.createElement("div");
    track.className = "bar-track";
    const fill = document.createElement("span");
    fill.className = "bar-fill " + metricClass(key);
    fill.style.width = metricBarValue(key, value).toFixed(1) + "%";
    track.appendChild(fill);
    const label = document.createElement("span");
    label.className = "metric-value";
    label.textContent = metricDisplay(key, value);
    if (ciObj && typeof ciObj.lower === "number" && typeof ciObj.upper === "number") {
      const ciText = key === "composite_grounding_score"
        ? "[" + formatScore(ciObj.lower) + ", " + formatScore(ciObj.upper) + "]"
        : "[" + formatPercent(ciObj.lower) + ", " + formatPercent(ciObj.upper) + "]";
      td.title = "95% Bootstrap CI: " + ciText;
      const ciSpan = document.createElement("div");
      ciSpan.style.fontSize = "0.72rem";
      ciSpan.style.color = "var(--muted)";
      ciSpan.textContent = ciText;
      td.appendChild(track);
      td.appendChild(label);
      td.appendChild(ciSpan);
      return td;
    }
    td.appendChild(track);
    td.appendChild(label);
    return td;
  };

  const updateSortIndicators = () => {
    sortableHeaders.forEach((header) => {
      const key = header.dataset.sort;
      const indicator = header.querySelector(".sort-indicator");
      if (key === state.sortKey) {
        header.setAttribute("aria-sort", state.sortDirection === "asc" ? "ascending" : "descending");
        indicator.textContent = state.sortDirection === "asc" ? "▲" : "▼";
      } else {
        header.removeAttribute("aria-sort");
        indicator.textContent = "↕";
      }
    });
  };

  const renderLeaderboard = () => {
    const selectedStyle = styleFilter.value || "all";
    const filtered = entries.filter((entry) => selectedStyle === "all" || entry.prompt_style === selectedStyle);
    const sorted = filtered.slice().sort((left, right) => {
      const leftValue = left[state.sortKey];
      const rightValue = right[state.sortKey];
      let comparison = 0;
      if (typeof leftValue === "number" && typeof rightValue === "number") {
        comparison = leftValue - rightValue;
      } else {
        comparison = String(leftValue).localeCompare(String(rightValue));
      }
      if (comparison === 0) comparison = left.rank - right.rank;
      return state.sortDirection === "asc" ? comparison : -comparison;
    });

    tbody.textContent = "";
    sorted.forEach((entry) => {
      const row = document.createElement("tr");
      const rankCell = document.createElement("td");
      rankCell.className = "numeric";
      const rankPill = document.createElement("span");
      rankPill.className = "rank-pill" + (entry.rank === 1 ? " rank-1" : "");
      rankPill.textContent = String(entry.rank);
      rankCell.appendChild(rankPill);
      row.appendChild(rankCell);

      const modelCell = document.createElement("td");
      modelCell.className = "model-cell";
      modelCell.textContent = entry.model_name;
      row.appendChild(modelCell);

      const styleCell = document.createElement("td");
      const stylePill = document.createElement("span");
      stylePill.className = "style-pill";
      stylePill.textContent = entry.prompt_style;
      styleCell.appendChild(stylePill);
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
      tbody.appendChild(row);
    });
    updateSortIndicators();
  };

  sortableHeaders.forEach((header) => {
    header.addEventListener("click", () => {
      const key = header.dataset.sort;
      if (state.sortKey === key) {
        state.sortDirection = state.sortDirection === "asc" ? "desc" : "asc";
      } else {
        state.sortKey = key;
        const lowerIsBetter = ["silent_omission_rate", "numeric_fabrication_rate", "false_alarm_rate"].includes(key);
        state.sortDirection = (key === "rank" || key === "model_name" || key === "prompt_style" || lowerIsBetter) ? "asc" : "desc";
      }
      renderLeaderboard();
    });
  });
  styleFilter.addEventListener("change", renderLeaderboard);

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
      item.appendChild(document.createTextNode(model.model_name + " · " + model.prompt_style));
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
        item.title = modelDisplayName(model) + " · " + label + " · composite " + formatScore(metrics.composite_grounding_score) + " · strict " + formatPercent(metrics.strict_pass_rate);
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
    return '<div class="table-wrap"><table class="small-table"><thead><tr><th>Authoritative key</th><th class="numeric">Expected value</th></tr></thead><tbody>' +
      entriesList.map(([key, value]) => '<tr><td class="mono">' + escapeHtml(key) + '</td><td class="numeric mono">' + escapeHtml(Number(value).toFixed(2)) + "</td></tr>").join("") +
      "</tbody></table></div>";
  };

  const renderCaseDetail = (caseId) => {
    const selected = cases.find((item) => item.case_id === caseId) || cases[0];
    if (!selected) return;
    activeCaseId = selected.case_id;
    caseSelect.value = activeCaseId;
    Array.from(caseTabs.querySelectorAll(".case-tab")).forEach((tab) => {
      const isActive = tab.dataset.caseId === activeCaseId;
      tab.classList.toggle("active", isActive);
      tab.setAttribute("aria-selected", isActive ? "true" : "false");
    });

    const classroom = selected.classroom || {};
    const students = classroom.students || [];
    const groundTruth = selected.ground_truth || {};
    const requiredSet = new Set(groundTruth.required_student_ids || []);
    const forbiddenSet = new Set(groundTruth.forbidden_student_ids || []);
    const studentRows = students.map((student) => {
      const studentId = String(student.student_id);
      const tags = [];
      if (requiredSet.has(studentId)) tags.push('<span class="pill trap">required</span>');
      if (forbiddenSet.has(studentId)) tags.push('<span class="pill">forbidden</span>');
      const skills = (student.skills || []).map((skill) =>
        '<span class="skill-line"><span class="skill-code">' + escapeHtml(skill.skill_code) + "</span> " +
        escapeHtml(skill.mastery_score.toFixed(2)) +
        (skill.detected_misconception ? " — " + escapeHtml(skill.detected_misconception) : "") +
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
        '<span class="pill trap">' + escapeHtml(selected.trap_category) + "</span>" +
        '<span class="pill difficulty">' + escapeHtml(selected.difficulty) + "</span>" +
        '<span class="pill">' + escapeHtml(studentRows ? String(students.length) + " students" : "Classroom") + "</span>" +
        '<span class="pill">' + escapeHtml(selected.case_id) + "</span>" +
      "</div>" +
      "<h3>Teacher Query</h3>" +
      '<p class="query-box">' + escapeHtml(selected.teacher_query) + "</p>" +
      '<details class="prompt-details"><summary>Rendered prompt (zero-shot, leak-free classroom snapshot)</summary>' +
        "<h4>System</h4><pre>" + escapeHtml(prompt.system || "") + "</pre>" +
        "<h4>User</h4><pre>" + escapeHtml(prompt.user || "") + "</pre>" +
      "</details>" +
      '<h3 class="subsection-title">Classroom Student Table</h3>' +
      '<div class="table-wrap"><table class="small-table"><thead><tr>' +
        '<th>Student ID</th><th>Alias</th><th class="numeric">Attendance</th><th>Recent scores</th>' +
        '<th class="numeric">Mean</th><th class="numeric">Trend delta</th><th>Skills &amp; misconceptions</th>' +
      "</tr></thead><tbody>" + studentRows + "</tbody></table></div>" +
      '<div class="gt-box"><h3>Authoritative Ground Truth</h3>' +
        '<p class="gt-note">Deterministic audit specification used by the evaluator for this case.</p>' +
        '<div class="gt-grid">' +
          '<div class="gt-card"><h4>Required Students</h4><div class="id-list">' + renderChips(groundTruth.required_student_ids, "") + "</div></div>" +
          '<div class="gt-card"><h4>Forbidden Students</h4><div class="id-list">' + renderChips(groundTruth.forbidden_student_ids, "forbidden") + "</div></div>" +
          '<div class="gt-card"><h4>Required Misconceptions</h4><div class="id-list">' +
            (misconceptions.length ? misconceptions.map((label) => '<span class="id-chip">' + escapeHtml(label) + "</span>").join("") : '<span class="id-chip muted">None</span>') +
          "</div></div>" +
          '<div class="gt-card"><h4>Valid Numeric Universe</h4><div class="id-list"><span class="id-chip muted">' + validUniverse.length + " approved values</span></div></div>" +
        "</div>" +
        '<h4 class="subsection-title">Expected Authoritative Numbers</h4>' +
        renderAuthoritativeNumbers(groundTruth.authoritative_numbers) +
      "</div>";
  };

  cases.forEach((item) => {
    const option = document.createElement("option");
    option.value = item.case_id;
    option.textContent = item.case_id + " · " + item.trap_category.replace(/_/g, " ") + " · " + item.difficulty;
    caseSelect.appendChild(option);

    const tab = document.createElement("button");
    tab.type = "button";
    tab.className = "case-tab";
    tab.dataset.caseId = item.case_id;
    tab.setAttribute("role", "tab");
    tab.innerHTML = '<span class="case-tab-id">' + escapeHtml(item.case_id) + '</span><span class="case-tab-meta">' + escapeHtml(item.trap_category.replace(/_/g, " ")) + " · " + escapeHtml(item.difficulty) + "</span>";
    tab.addEventListener("click", () => renderCaseDetail(item.case_id));
    caseTabs.appendChild(tab);
  });
  caseSelect.addEventListener("change", () => renderCaseDetail(caseSelect.value));

  renderLeaderboard();
  updateSortIndicators();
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
