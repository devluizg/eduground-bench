"""Tests for the offline static site, open-science metadata, and CI workflow."""

from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

from eduground import export_static_site, main

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_FILE = PROJECT_ROOT / "data" / "eduground_bench_v0_1.jsonl"
REFERENCE_DIR = PROJECT_ROOT / "results" / "reference"
EXPECTED_TRAPS = (
    "silent_omission",
    "numeric_fabrication",
    "aggregation_drift",
    "misconception_blindness",
    "multi_constraint",
)
EXPECTED_DIFFICULTIES = {"easy", "medium", "hard"}
PROMPT_FORBIDDEN_STRINGS = (
    "is_at_risk",
    "risk_triggers",
    "at_risk_count",
    "class_mean_score",
    "ground_truth",
    "authoritative_numbers",
    "valid_numeric_universe",
    "required_student_ids",
    "forbidden_student_ids",
    "required_misconceptions",
)


def _extract_embedded_payload(html: str) -> dict[str, object]:
    match = re.search(
        r'<script id="eduground-data" type="application/json">(.*?)</script>',
        html,
        flags=re.DOTALL,
    )
    assert match is not None, "Embedded leaderboard data script tag is missing"
    payload = json.loads(match.group(1))
    assert isinstance(payload, dict)
    return payload


def _frontmatter_block(markdown: str) -> tuple[list[str], str]:
    assert markdown.startswith("---\n"), "Dataset card must begin with a YAML frontmatter delimiter"
    closing = markdown.find("\n---\n", 4)
    assert closing != -1, "Dataset card frontmatter must be closed with ---"
    frontmatter_lines = markdown[4:closing].splitlines()
    body = markdown[closing + 5 :]
    return frontmatter_lines, body


def _assert_no_tabs(path: Path) -> None:
    assert "\t" not in path.read_text(encoding="utf-8"), f"{path} must use spaces, not tabs"


def test_export_static_site_builds_offline_bundle_with_15_cases(tmp_path: Path) -> None:
    out_dir = tmp_path / "docs"
    index_path = export_static_site(REFERENCE_DIR, DATA_FILE, out_dir)

    assert index_path == out_dir / "index.html"
    assert index_path.is_file()
    data_path = out_dir / "leaderboard_data.json"
    assert data_path.is_file()

    payload = json.loads(data_path.read_text(encoding="utf-8"))
    assert payload["schema_version"] == "1.0"
    benchmark = payload["benchmark"]
    assert benchmark["name"] == "EduGround-Bench"
    assert benchmark["version"] == "0.1.0"
    assert benchmark["total_cases"] == 120
    assert benchmark["trap_categories"] == list(EXPECTED_TRAPS)
    assert benchmark["difficulties"] == ["easy", "medium", "hard"]
    assert benchmark["exemplar_case_count"] == 15

    entries = payload["leaderboard"]["entries"]
    entry_names = {entry["model_name"] for entry in entries}
    assert {"oracle", "gemini-2.5-flash", "heuristic-top-k", "heuristic-ungrounded"} <= entry_names
    assert entries[0]["model_name"] == "oracle"
    assert [entry["rank"] for entry in entries] == list(range(1, len(entries) + 1))

    models = payload["models"]
    assert len(models) == len(entries) >= 5
    for model in models:
        assert set(model["by_trap_category"]) == set(EXPECTED_TRAPS)
        assert set(model["by_difficulty"]) == EXPECTED_DIFFICULTIES
        assert model["overall"]["count"] == 120
        for metrics in model["by_trap_category"].values():
            assert metrics["count"] == 24
        for metrics in model["by_difficulty"].values():
            assert metrics["count"] == 40

    cases = payload["cases"]
    assert len(cases) == 15
    assert len({case["case_id"] for case in cases}) == 15
    assert "EDUG-0001" in {case["case_id"] for case in cases}
    by_trap = Counter(case["trap_category"] for case in cases)
    assert by_trap == Counter({trap: 3 for trap in EXPECTED_TRAPS})
    for trap in EXPECTED_TRAPS:
        trap_cases = [case for case in cases if case["trap_category"] == trap]
        assert {case["difficulty"] for case in trap_cases} == EXPECTED_DIFFICULTIES

    for case in cases:
        prompt = case["prompt"]
        assert set(prompt) == {"style", "system", "user"}
        assert prompt["style"] == "zero_shot"
        assert prompt["system"].strip()
        assert prompt["user"].strip()
        rendered_prompt = json.dumps(prompt)
        for forbidden in PROMPT_FORBIDDEN_STRINGS:
            assert forbidden not in rendered_prompt
        assert "STU-" in prompt["user"]
        ground_truth = case["ground_truth"]
        assert set(ground_truth) == {
            "required_student_ids",
            "forbidden_student_ids",
            "required_misconceptions",
            "authoritative_numbers",
            "valid_numeric_universe",
        }
        assert ground_truth["authoritative_numbers"]
        assert ground_truth["valid_numeric_universe"]
        classroom = case["classroom"]
        assert classroom["student_count"] == len(classroom["students"])
        assert classroom["students"]

    html = index_path.read_text(encoding="utf-8")
    assert html.startswith("<!DOCTYPE html>")
    assert '<html lang="en">' in html
    assert "EduGround-Bench <span class=\"version\">v0.1</span>" in html
    assert "Deterministic auditing of numeric fabrication and silent omission" in html
    for badge in ("120 Cases", "5 Trap Categories", "Deterministic Evaluator", "MIT License"):
        assert badge in html
    assert "pip install eduground" in html
    assert "Interactive Leaderboard" in html
    assert "Trap Category &amp; Difficulty Breakdown" in html
    assert "Interactive Case Inspector" in html
    assert "Authoritative Ground Truth" in html
    assert "http://" not in html
    assert "https://" not in html
    assert "<script src=" not in html
    assert '<link rel="stylesheet"' not in html

    embedded = _extract_embedded_payload(html)
    assert embedded == payload


def test_cli_export_site_writes_requested_directory(
    tmp_path: Path,
    capsys: object,
) -> None:
    out_dir = tmp_path / "exported-site"
    exit_code = main(
        [
            "export-site",
            "--results-dir",
            str(REFERENCE_DIR),
            "--dataset",
            str(DATA_FILE),
            "--out-dir",
            str(out_dir),
        ]
    )

    assert exit_code == 0
    assert (out_dir / "index.html").is_file()
    assert (out_dir / "leaderboard_data.json").is_file()
    captured = capsys.readouterr()
    assert "Exported static leaderboard site" in captured.out


def test_open_science_metadata_and_ci_workflow_are_valid() -> None:
    citation_path = PROJECT_ROOT / "CITATION.cff"
    zenodo_path = PROJECT_ROOT / ".zenodo.json"
    dataset_readme_path = PROJECT_ROOT / "data" / "README.md"
    workflow_path = PROJECT_ROOT / ".github" / "workflows" / "ci.yml"
    readme_path = PROJECT_ROOT / "README.md"
    pyproject_path = PROJECT_ROOT / "pyproject.toml"

    for path in (
        citation_path,
        zenodo_path,
        dataset_readme_path,
        workflow_path,
        readme_path,
        pyproject_path,
    ):
        assert path.is_file(), f"Missing required file: {path}"

    # CITATION.cff: validate the CFF 1.2.0 header and required scalar metadata.
    _assert_no_tabs(citation_path)
    citation = citation_path.read_text(encoding="utf-8")
    citation_lines = [line for line in citation.splitlines() if line.strip()]
    assert citation_lines[0] == "cff-version: 1.2.0"
    citation_required = (
        'title: "EduGround-Bench: A Deterministic Benchmark for Auditing Numeric Fabrication '
        'and Silent Omission in Educational LLMs"',
        'version: "0.1.0"',
        'date-released: "2026-12-30"',
        "license: MIT",
        '- family-names: "Conceição"',
        'given-names: "Luiz Gabriel B. da"',
        'affiliation: "Federal University of Pará (UFPA)"',
    )
    stripped_citation_lines = [line.strip() for line in citation_lines]
    for expected_line in citation_required:
        assert expected_line in stripped_citation_lines
    for keyword in (
        "learning-analytics",
        "ai-in-education",
        "llm-evaluation",
        "hallucination",
        "grounding",
        "benchmark",
    ):
        assert f"  - {keyword}" in citation_lines
    assert 'message: "' in citation
    assert "type: software" in citation_lines

    # .zenodo.json: parse as strict JSON and verify archive metadata.
    zenodo = json.loads(zenodo_path.read_text(encoding="utf-8"))
    assert isinstance(zenodo, dict)
    assert zenodo["upload_type"] == "software"
    assert zenodo["license"] == "MIT"
    assert zenodo["title"].startswith("EduGround-Bench:")
    assert len(zenodo["description"]) > 200
    assert zenodo["creators"] == [
        {
            "name": "Conceição, Luiz Gabriel B. da",
            "affiliation": "Federal University of Pará (UFPA)",
        }
    ]
    assert {
        "learning-analytics",
        "ai-in-education",
        "llm-evaluation",
        "hallucination",
        "grounding",
        "benchmark",
    }.issubset(set(zenodo["keywords"]))

    # data/README.md: validate YAML frontmatter and required dataset documentation.
    _assert_no_tabs(dataset_readme_path)
    dataset_readme = dataset_readme_path.read_text(encoding="utf-8")
    frontmatter_lines, dataset_body = _frontmatter_block(dataset_readme)
    assert frontmatter_lines == [
        "license: mit",
        "language: [en]",
        "pretty_name: EduGround-Bench v0.1",
        "size_categories: [n<1K]",
        "task_categories: [question-answering, table-question-answering]",
        "tags: [education, learning-analytics, hallucination, grounding, benchmark, synthetic]",
    ]
    for expected_fragment in (
        "eduground_bench_v0_1.jsonl",
        "mean_score < 60.0",
        "score_trend_delta <= -18.0",
        "attendance_rate < 0.75",
        "5 × 3 = 15 cells",
        "120",
        "seed=2027",
        "LGPD",
        "FERPA",
        "GDPR",
        "100% synthetic",
    ):
        assert expected_fragment in dataset_body

    # GitHub Actions workflow: validate triggers, matrix, and required commands.
    _assert_no_tabs(workflow_path)
    workflow = workflow_path.read_text(encoding="utf-8")
    assert "\non:\n  push:\n  pull_request:\n" in workflow
    assert 'python-version: ["3.10", "3.11", "3.12"]' in workflow
    assert "runs-on: ubuntu-latest" in workflow
    assert 'pip install -e ".[dev]"' in workflow
    assert "ruff check ." in workflow
    assert "pytest -v" in workflow
    assert "eduground export-site --out-dir /tmp/eduground-docs" in workflow

    # Root README: validate academic content, commands, leaderboard, and ethics.
    readme = readme_path.read_text(encoding="utf-8")
    for expected_fragment in (
        "# EduGround-Bench",
        "silent omission",
        "numeric fabrication",
        "`silent_omission`",
        "`numeric_fabrication`",
        "`aggregation_drift`",
        "`misconception_blindness`",
        "`multi_constraint`",
        "Silent Omission Rate",
        "Numeric Fabrication Rate",
        "Authoritative Fact Recall",
        "False Alarm Rate",
        "Misconception Recall",
        "Composite Grounding Score",
        "Strict Pass",
        "pip install eduground",
        "eduground generate",
        "eduground run",
        "eduground leaderboard",
        "eduground export-site",
        "--provider heuristic-top-k",
        "--provider heuristic-ungrounded",
        "--provider openai-compatible",
        "https://api.openai.com/v1",
        "http://localhost:11434/v1",
        "https://openrouter.ai/api/v1",
        "http://localhost:8000/v1",
        "| `oracle` | `zero_shot` | 120 | 100.00% | 100.00 |",
        "| `heuristic-top-k` | `zero_shot` | 120 | 0.00% | 63.50 |",
        "| `heuristic-ungrounded` | `zero_shot` | 120 | 0.00% | 58.52 |",
        "Ethics and Privacy Statement",
        "seed=2027",
        "LGPD",
        "FERPA",
        "GDPR",
        "```bibtex",
        "@software{conceicao2026eduground",
    ):
        assert expected_fragment in readme
    lowered_readme = readme.lower()
    for forbidden_placeholder in ("todo", "tbd", "lorem ipsum", "placeholder"):
        assert forbidden_placeholder not in lowered_readme

    # Packaging metadata: runtime dependency remains Pydantic only and PyPI-ready.
    pyproject = pyproject_path.read_text(encoding="utf-8")
    assert 'readme = "README.md"' in pyproject
    assert 'license = "MIT"' in pyproject
    assert 'dependencies = ["pydantic>=2.5"]' in pyproject
    assert 'eduground = "eduground.cli:main"' in pyproject
    assert 'authors = [{ name = "Luiz Gabriel B. da Conceição" }]' in pyproject
    for keyword in (
        "education",
        "learning-analytics",
        "llm-evaluation",
        "hallucination",
        "grounding",
        "benchmark",
    ):
        assert f'"{keyword}"' in pyproject
    for version in ("3.10", "3.11", "3.12"):
        assert f'"Programming Language :: Python :: {version}"' in pyproject
