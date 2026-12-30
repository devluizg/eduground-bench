"""EduGround-Bench: deterministic auditing of educational LLM diagnoses."""

from .cli import main
from .evaluator import (
    NUMERIC_ATOL,
    CaseEvaluationResult,
    CategoryMetrics,
    ConfidenceInterval,
    DifficultyMetrics,
    SuiteEvaluationReport,
    build_oracle_response,
    compute_bootstrap_ci95,
    evaluate_case,
    evaluate_suite,
    extract_mentioned_students,
    extract_substantive_numbers,
    is_authoritative_number_present,
    is_number_grounded,
)
from .prompts import PromptStyle, build_prompt, render_classroom_context
from .reporting import (
    LeaderboardEntry,
    LeaderboardSummary,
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
    PredictionRecord,
    UngroundedExtrapolationBaselineRunner,
    load_predictions_jsonl,
    save_predictions_jsonl,
)
from .site import export_static_site

__version__ = "0.1.0"

__all__ = [
    "NUMERIC_ATOL",
    "AttentionTruncatedBaselineRunner",
    "BaseRunner",
    "CaseEvaluationResult",
    "CategoryMetrics",
    "ConfidenceInterval",
    "DifficultyMetrics",
    "LeaderboardEntry",
    "LeaderboardSummary",
    "OpenAICompatibleRunner",
    "OracleRunner",
    "PredictionRecord",
    "PromptStyle",
    "SuiteEvaluationReport",
    "UngroundedExtrapolationBaselineRunner",
    "__version__",
    "build_leaderboard_summary",
    "build_oracle_response",
    "build_prompt",
    "compute_bootstrap_ci95",
    "evaluate_case",
    "evaluate_suite",
    "export_static_site",
    "extract_mentioned_students",
    "extract_substantive_numbers",
    "is_authoritative_number_present",
    "is_number_grounded",
    "load_predictions_jsonl",
    "load_reports_from_dir",
    "main",
    "render_classroom_context",
    "render_leaderboard_markdown",
    "render_report_markdown",
    "save_predictions_jsonl",
]
