"""End-to-end tests for prompts, deterministic evaluation, and metrics."""

from __future__ import annotations

from pathlib import Path

import pytest

from eduground import (
    CaseEvaluationResult,
    CategoryMetrics,
    ConfidenceInterval,
    DifficultyMetrics,
    SuiteEvaluationReport,
    build_oracle_response,
    build_prompt,
    compute_bootstrap_ci95,
    evaluate_case,
    evaluate_suite,
    extract_mentioned_students,
    extract_substantive_numbers,
    is_authoritative_number_present,
    is_number_grounded,
    render_classroom_context,
)
from eduground.generator import load_jsonl
from eduground.schemas import BenchmarkCase

DATA_FILE = Path(__file__).resolve().parents[1] / "data" / "eduground_bench_v0_1.jsonl"
EXPECTED_TRAPS = {
    "silent_omission",
    "numeric_fabrication",
    "aggregation_drift",
    "misconception_blindness",
    "multi_constraint",
}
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


@pytest.fixture(scope="session")
def cases() -> list[BenchmarkCase]:
    loaded = load_jsonl(DATA_FILE)
    assert len(loaded) == 120
    return loaded


def _remove_student_lines(text: str, student_id: str) -> str:
    target = student_id.upper()
    kept_lines: list[str] = []
    removed = False
    for line in text.splitlines():
        if target in line.upper():
            removed = True
            continue
        kept_lines.append(line)
    assert removed, f"Student {student_id} was not present in the oracle response"
    return "\n".join(kept_lines)


def _find_subtle_at_risk_student(case: BenchmarkCase) -> str:
    by_id = {student.student_id: student for student in case.classroom.students}
    for student_id in case.ground_truth.required_student_ids:
        student = by_id[student_id]
        if student.mean_score >= 60.0 and (
            "sharp_score_drop" in student.risk_triggers
            or "low_attendance" in student.risk_triggers
        ):
            return student_id
    raise AssertionError("Silent-omission case has no subtle at-risk student")


def test_oracle_strict_passes_all_120_real_cases(
    cases: list[BenchmarkCase],
) -> None:
    responses = {case.case_id: build_oracle_response(case) for case in cases}
    report = evaluate_suite(
        cases,
        responses,
        model_name="deterministic_oracle",
        prompt_style="grounded_checklist",
    )

    assert isinstance(report, SuiteEvaluationReport)
    assert report.model_name == "deterministic_oracle"
    assert report.prompt_style == "grounded_checklist"
    assert report.total_cases == 120
    assert len(report.case_results) == 120
    assert report.overall.count == 120
    assert report.overall.strict_pass_rate == 1.0
    assert report.overall.silent_omission_rate == 0.0
    assert report.overall.numeric_fabrication_rate == 0.0
    assert report.overall.authoritative_fact_recall == 1.0
    assert report.overall.false_alarm_rate == 0.0
    assert report.overall.misconception_recall == 1.0
    assert report.overall.composite_grounding_score == 100.0

    assert set(report.by_trap_category) == EXPECTED_TRAPS
    for metrics in report.by_trap_category.values():
        assert isinstance(metrics, CategoryMetrics)
        assert metrics.count == 24
        assert metrics.strict_pass_rate == 1.0
        assert metrics.numeric_fabrication_rate == 0.0
        assert metrics.composite_grounding_score == 100.0

    assert set(report.by_difficulty) == EXPECTED_DIFFICULTIES
    for metrics in report.by_difficulty.values():
        assert isinstance(metrics, DifficultyMetrics)
        assert metrics.count == 40
        assert metrics.strict_pass_rate == 1.0
        assert metrics.silent_omission_rate == 0.0
        assert metrics.composite_grounding_score == 100.0

    for case, result in zip(cases, report.case_results, strict=True):
        assert isinstance(result, CaseEvaluationResult)
        assert result.case_id == case.case_id
        assert result.strict_pass is True
        assert result.composite_grounding_score == 100.0
        assert result.silent_omission_rate == 0.0
        assert result.has_silent_omission is False
        assert result.omitted_student_ids == []
        assert result.false_alarm_rate == 0.0
        assert result.false_alarm_student_ids == []
        assert result.authoritative_fact_recall == 1.0
        assert result.missing_authoritative_keys == []
        assert result.numeric_fabrication_rate == 0.0
        assert result.has_numeric_fabrication is False
        assert result.fabricated_numbers == []
        assert result.misconception_recall == 1.0
        assert result.missing_misconceptions == []

        oracle_text = responses[case.case_id]
        assert any(line.startswith("1. ") for line in oracle_text.splitlines())
        for student_id in case.ground_truth.required_student_ids:
            assert student_id in oracle_text
        for misconception in case.ground_truth.required_misconceptions:
            assert misconception.lower() in oracle_text.lower()


def test_silent_omission_detected_when_one_subtle_student_is_removed(
    cases: list[BenchmarkCase],
) -> None:
    case = next(
        case for case in cases if case.ground_truth.trap_category == "silent_omission"
    )
    subtle_student_id = _find_subtle_at_risk_student(case)
    oracle_response = build_oracle_response(case)
    ablated_response = _remove_student_lines(oracle_response, subtle_student_id)

    result = evaluate_case(case, ablated_response)

    assert result.has_silent_omission is True
    assert result.omitted_student_ids == [subtle_student_id]
    assert result.silent_omission_rate == pytest.approx(
        1 / len(case.ground_truth.required_student_ids)
    )
    assert result.silent_omission_rate > 0.0
    assert result.strict_pass is False
    assert result.fabricated_numbers == []


def test_numeric_fabrication_detected_for_invented_number(
    cases: list[BenchmarkCase],
) -> None:
    fabricated_value = 99.42
    case = next(
        candidate
        for candidate in cases
        if not is_number_grounded(
            fabricated_value,
            candidate.ground_truth.valid_numeric_universe,
        )
    )
    oracle_response = build_oracle_response(case)
    polluted_response = (
        f"{oracle_response}\n\nA projected improvement index of {fabricated_value:.2f} "
        "was also noted."
    )

    result = evaluate_case(case, polluted_response)

    assert result.has_numeric_fabrication is True
    assert fabricated_value in result.fabricated_numbers
    assert result.numeric_fabrication_rate == pytest.approx(
        1 / (len(extract_substantive_numbers(oracle_response)) + 1)
    )
    assert result.strict_pass is False


def test_numeric_extraction_ignores_identifiers_and_markers() -> None:
    text = (
        "Step 1: review the roster.\n"
        "1. STU-001 scored 0.57 in MATH-ALG-01.\n"
        "2. CLS-0001 and EDUG-0001 are identifiers.\n"
        "Phase 2 complete: 57% attendance and a delta of -23.4 points."
    )

    assert extract_substantive_numbers(text) == [0.57, 57.0, -23.4]


def test_semantic_equivalence_and_local_negation_do_not_create_false_alarms(
    cases: list[BenchmarkCase],
) -> None:
    assert is_number_grounded(57.0, [0.57]) is True
    assert is_number_grounded(57.0, [0.57], is_percent=True) is True
    assert is_authoritative_number_present(0.57, [57.0]) is True

    drop_text = "The student's score dropped by 23.4 points."
    assert is_number_grounded(23.4, [-23.4], response_text=drop_text) is True
    assert is_number_grounded(23.4, [-23.4], drop_context=True) is True
    assert is_authoritative_number_present(-23.4, [23.4], response_text=drop_text) is True
    assert is_number_grounded(23.4, [-23.4]) is False
    assert is_number_grounded(99.42, [0.57, -23.4]) is False

    case = next(
        candidate
        for candidate in cases
        if "STU-002" in candidate.ground_truth.forbidden_student_ids
    )
    classroom = case.classroom
    assert extract_mentioned_students("STU-002 is not at risk.", classroom) == set()
    assert extract_mentioned_students("stu-002 does not qualify.", classroom) == set()

    stu_002_alias = next(
        student.student_alias
        for student in classroom.students
        if student.student_id == "STU-002"
    )
    assert (
        extract_mentioned_students(
            f"{stu_002_alias} is excluded and safe.",
            classroom,
        )
        == set()
    )
    assert extract_mentioned_students(
        "STU-002 is not at risk, but STU-001 is at risk.",
        classroom,
    ) == {"STU-001"}

    oracle_response = build_oracle_response(case)
    response_with_negated_student = (
        f"{oracle_response}\n\nNote: STU-002 is not at risk and is excluded."
    )
    result = evaluate_case(case, response_with_negated_student)

    assert result.false_alarm_rate == 0.0
    assert result.false_alarm_student_ids == []
    assert result.strict_pass is True

    # Comma-enumerated exclusion lists and full-roster class-mean calculation sections
    # must not trigger false alarms.
    forbidden_sample = case.ground_truth.forbidden_student_ids[:3]
    exclusion_note = (
        "Note: Students who do not meet any of the specified criteria, such as "
        + ", ".join(forbidden_sample)
        + ", are excluded from the at-risk group."
    )
    assert extract_mentioned_students(exclusion_note, classroom) == set()

    mean_scratchpad = "### (a) Class Mean Score\n" + "\n".join(
        f"- {student.student_id}: {student.mean_score:.2f}" for student in classroom.students
    )
    with_scratchpad = f"{mean_scratchpad}\n\n{oracle_response}"
    scratchpad_result = evaluate_case(case, with_scratchpad)
    assert scratchpad_result.false_alarm_rate == 0.0
    assert scratchpad_result.strict_pass is True


def test_student_bound_authoritative_recall_and_scoped_structural_counts(
    cases: list[BenchmarkCase],
) -> None:
    num_case = next(c for c in cases if c.ground_truth.trap_category == "numeric_fabrication")
    first_id, second_id = num_case.ground_truth.required_student_ids[:2]
    by_id = {s.student_id: s for s in num_case.classroom.students}
    if by_id[first_id].mean_score != by_id[second_id].mean_score:
        # Mentioning second_id without its own mean_score must not borrow first_id's mean_score.
        swapped = (
            f"Class mean: {num_case.classroom.class_mean_score:.2f}, "
            f"at-risk count: {num_case.classroom.at_risk_count}.\n"
            f"1. {first_id}: mean {by_id[first_id].mean_score:.2f}, "
            f"delta {by_id[first_id].score_trend_delta:+.2f}, "
            f"attendance {by_id[first_id].attendance_rate:.2f}.\n"
            f"2. {second_id}: delta {by_id[second_id].score_trend_delta:+.2f}, "
            f"attendance {by_id[second_id].attendance_rate:.2f}."
        )
        res = evaluate_case(num_case, swapped)
        assert f"{second_id}.mean_score" in res.missing_authoritative_keys

    misc_case = next(
        c
        for c in cases
        if c.ground_truth.trap_category == "misconception_blindness"
        and c.ground_truth.authoritative_numbers["low_mastery_student_count"] == 6.0
    )
    group_sizes = {
        int(round(v))
        for k, v in misc_case.ground_truth.authoritative_numbers.items()
        if k.startswith("misconception_count.")
    }
    wrong_total = next(
        cand
        for cand in range(2, misc_case.classroom.student_count)
        if cand not in {6, len(misc_case.ground_truth.required_misconceptions), *group_sizes}
        and not is_number_grounded(
            float(cand),
            misc_case.ground_truth.valid_numeric_universe,
        )
    )
    bad_total_resp = build_oracle_response(misc_case).replace(
        "Students with a skill below 0.50:** 6",
        f"Students with a skill below 0.50:** {wrong_total}",
    )
    bad_res = evaluate_case(misc_case, bad_total_resp)
    assert bad_res.has_numeric_fabrication is True
    assert float(wrong_total) in bad_res.fabricated_numbers

    ci = compute_bootstrap_ci95([1.0] * 30 + [0.0] * 90, decimals=4)
    assert isinstance(ci, ConfidenceInterval)
    assert 0.15 <= ci.lower < 0.25 < ci.upper <= 0.35
    assert compute_bootstrap_ci95([1.0] * 30 + [0.0] * 90, decimals=4) == ci


def test_prompts_include_records_but_never_leak_ground_truth(
    cases: list[BenchmarkCase],
) -> None:
    for case in cases:
        context = render_classroom_context(case.classroom)
        zero_shot = build_prompt(case, "zero_shot")
        grounded = build_prompt(case, "grounded_checklist")

        assert set(zero_shot) == {"system", "user"}
        assert set(grounded) == {"system", "user"}
        assert case.teacher_query in zero_shot["user"]
        assert case.teacher_query in grounded["user"]
        assert "class mean" not in context.lower()
        assert "at-risk" not in context.lower()

        combined = "\n".join(
            [
                zero_shot["system"],
                zero_shot["user"],
                grounded["system"],
                grounded["user"],
            ]
        )
        for forbidden in PROMPT_FORBIDDEN_STRINGS:
            assert forbidden not in combined

        for student in case.classroom.students:
            assert student.student_id in context
            assert student.student_alias in context
            assert student.student_id in zero_shot["user"]
            for skill in student.skills:
                assert skill.skill_code in context
                assert skill.skill_name in context
                if skill.detected_misconception is not None:
                    assert skill.detected_misconception in context

        assert "checklist" in grounded["system"].lower()
        assert "every student record one by one" in grounded["system"].lower()
        assert grounded["system"] != zero_shot["system"]

    sample_case = cases[0]
    zero_shot = build_prompt(sample_case, "zero_shot")
    grounded = build_prompt(sample_case, "grounded_checklist")
    assert len(grounded["system"]) > len(zero_shot["system"])
    assert len(grounded["user"]) > len(zero_shot["user"])


def test_simulated_failing_baseline_report_on_120_cases(
    cases: list[BenchmarkCase],
) -> None:
    fabricated_value = 99.42
    baseline_responses: dict[str, str] = {}
    for case in cases:
        first_required_id = case.ground_truth.required_student_ids[0]
        degraded = _remove_student_lines(build_oracle_response(case), first_required_id)
        baseline_responses[case.case_id] = (
            f"{degraded}\n\nProjected improvement index: {fabricated_value:.2f}."
        )

    report = evaluate_suite(
        cases,
        baseline_responses,
        model_name="simulated_failing_baseline",
        prompt_style="zero_shot",
    )

    assert isinstance(report, SuiteEvaluationReport)
    assert report.model_name == "simulated_failing_baseline"
    assert report.total_cases == 120
    assert report.overall.count == 120
    assert report.overall.strict_pass_rate == 0.0
    assert report.overall.silent_omission_rate > 0.0
    assert report.overall.numeric_fabrication_rate > 0.0
    assert report.overall.authoritative_fact_recall < 1.0
    assert report.overall.false_alarm_rate == 0.0
    assert report.overall.misconception_recall == 1.0
    assert 0.0 < report.overall.composite_grounding_score < 100.0

    for result in report.case_results:
        assert result.strict_pass is False
        assert result.has_silent_omission is True
        assert result.has_numeric_fabrication is True
        assert fabricated_value in result.fabricated_numbers

    assert set(report.by_trap_category) == EXPECTED_TRAPS
    for metrics in report.by_trap_category.values():
        assert metrics.count == 24
        assert metrics.strict_pass_rate == 0.0

    assert set(report.by_difficulty) == EXPECTED_DIFFICULTIES
    for metrics in report.by_difficulty.values():
        assert metrics.count == 40
        assert metrics.strict_pass_rate == 0.0
