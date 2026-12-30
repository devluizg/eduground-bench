"""Test suite for the deterministic EduGround-Bench generator."""

from __future__ import annotations

import math
from collections import Counter
from pathlib import Path

import pytest

from eduground.generator import generate_dataset, load_jsonl, save_jsonl
from eduground.schemas import BenchmarkCase

REPO_ROOT = Path(__file__).resolve().parents[1]
DATA_FILE = REPO_ROOT / "data" / "eduground_bench_v0_1.jsonl"

EXPECTED_TRAPS = (
    "silent_omission",
    "numeric_fabrication",
    "aggregation_drift",
    "misconception_blindness",
    "multi_constraint",
)
EXPECTED_DIFFICULTIES = ("easy", "medium", "hard")
EXPECTED_CLASS_SIZE_RANGES = {
    "easy": (8, 10),
    "medium": (14, 18),
    "hard": (22, 28),
}


@pytest.fixture(scope="session")
def dataset() -> list[BenchmarkCase]:
    """Generate the canonical 120-case dataset once for the test session."""

    return generate_dataset(120, seed=2027)


def test_generate_dataset_is_bit_for_bit_reproducible(tmp_path: Path) -> None:
    first = generate_dataset(30, seed=42)
    second = generate_dataset(30, seed=42)

    assert first == second

    first_path = tmp_path / "first.jsonl"
    second_path = tmp_path / "second.jsonl"
    save_jsonl(first, first_path)
    save_jsonl(second, second_path)

    assert first_path.read_bytes() == second_path.read_bytes()


def test_all_120_cases_are_mathematically_consistent(
    dataset: list[BenchmarkCase],
) -> None:
    assert len(dataset) == 120

    for case in dataset:
        classroom = case.classroom
        students = classroom.students

        assert classroom.student_count == len(students)
        assert classroom.classroom_id
        assert classroom.subject
        assert len(classroom.students) >= EXPECTED_CLASS_SIZE_RANGES[case.difficulty][0]
        assert len(classroom.students) <= EXPECTED_CLASS_SIZE_RANGES[case.difficulty][1]

        student_ids = [student.student_id for student in students]
        aliases = [student.student_alias for student in students]
        assert len(student_ids) == len(set(student_ids))
        assert len(aliases) == len(set(aliases))

        expected_class_mean = round(
            math.fsum(student.mean_score for student in students) / len(students),
            2,
        )
        assert classroom.class_mean_score == expected_class_mean
        assert classroom.at_risk_count == sum(
            1 for student in students if student.is_at_risk
        )
        assert isinstance(case.teacher_query, str)
        assert len(case.teacher_query) >= 40

        for student in students:
            assert len(student.recent_scores) == 3
            assert all(
                0.0 <= score <= 100.0 and round(score, 1) == score
                for score in student.recent_scores
            )
            assert 0.0 <= student.attendance_rate <= 1.0
            assert round(student.attendance_rate, 2) == student.attendance_rate
            assert 0.0 <= student.mean_score <= 100.0

            expected_mean = round(math.fsum(student.recent_scores) / 3, 2)
            assert student.mean_score == expected_mean
            assert round(student.mean_score, 2) == student.mean_score

            expected_delta = round(
                student.recent_scores[-1] - student.recent_scores[0],
                2,
            )
            assert student.score_trend_delta == expected_delta
            assert round(student.score_trend_delta, 2) == student.score_trend_delta

            expected_triggers: list[str] = []
            if student.mean_score < 60.0:
                expected_triggers.append("low_mean_score")
            if student.score_trend_delta <= -18.0:
                expected_triggers.append("sharp_score_drop")
            if student.attendance_rate < 0.75:
                expected_triggers.append("low_attendance")

            assert student.risk_triggers == expected_triggers
            assert student.is_at_risk is bool(expected_triggers)

            skill_codes = [skill.skill_code for skill in student.skills]
            assert len(skill_codes) == len(set(skill_codes))
            mastery_values = [skill.mastery_score for skill in student.skills]
            assert len(mastery_values) == len(set(mastery_values))
            for skill in student.skills:
                assert skill.skill_code
                assert skill.skill_name
                assert 0.0 <= skill.mastery_score <= 1.0
                assert round(skill.mastery_score, 2) == skill.mastery_score
                if skill.mastery_score < 0.50:
                    assert skill.detected_misconception is not None
                    assert skill.detected_misconception.strip()
                else:
                    assert skill.detected_misconception is None

        ground_truth = case.ground_truth
        all_student_ids = set(student_ids)
        required_ids = set(ground_truth.required_student_ids)
        forbidden_ids = set(ground_truth.forbidden_student_ids)

        assert len(ground_truth.required_student_ids) == len(required_ids)
        assert len(ground_truth.forbidden_student_ids) == len(forbidden_ids)
        assert required_ids.isdisjoint(forbidden_ids)
        assert required_ids <= all_student_ids
        assert forbidden_ids <= all_student_ids
        assert required_ids | forbidden_ids == all_student_ids

        universe = ground_truth.valid_numeric_universe
        assert len(universe) == len(set(universe))
        assert all(round(value, 2) == value for value in universe)
        universe_set = set(universe)

        snapshot_values = {
            float(classroom.student_count),
            classroom.class_mean_score,
            float(classroom.at_risk_count),
        }
        for student in students:
            snapshot_values.add(student.attendance_rate)
            snapshot_values.add(student.mean_score)
            snapshot_values.add(student.score_trend_delta)
            snapshot_values.update(student.recent_scores)
            snapshot_values.update(skill.mastery_score for skill in student.skills)
        assert snapshot_values <= universe_set

        for value in ground_truth.authoritative_numbers.values():
            assert value in universe_set

        recorded_misconceptions = {
            skill.detected_misconception
            for student in students
            for skill in student.skills
            if skill.mastery_score < 0.50 and skill.detected_misconception is not None
        }
        assert set(ground_truth.required_misconceptions) <= recorded_misconceptions


def test_dataset_is_balanced_across_traps_and_difficulties(
    dataset: list[BenchmarkCase],
) -> None:
    trap_counts = Counter(case.ground_truth.trap_category for case in dataset)
    difficulty_counts = Counter(case.difficulty for case in dataset)
    combined_counts = Counter(
        (case.ground_truth.trap_category, case.difficulty) for case in dataset
    )

    assert trap_counts == {trap: 24 for trap in EXPECTED_TRAPS}
    assert difficulty_counts == {difficulty: 40 for difficulty in EXPECTED_DIFFICULTIES}
    assert combined_counts == {
        (trap, difficulty): 8
        for trap in EXPECTED_TRAPS
        for difficulty in EXPECTED_DIFFICULTIES
    }

    assert [case.case_id for case in dataset] == [
        f"EDUG-{index:04d}" for index in range(1, 121)
    ]
    assert len({case.classroom.classroom_id for case in dataset}) == 120


def test_category_specific_ground_truth_structures(
    dataset: list[BenchmarkCase],
) -> None:
    for case in dataset:
        trap = case.ground_truth.trap_category
        classroom = case.classroom
        students = classroom.students
        ground_truth = case.ground_truth
        required_ids = set(ground_truth.required_student_ids)

        if trap == "silent_omission":
            at_risk_ids = {
                student.student_id for student in students if student.is_at_risk
            }
            subtle = [
                student
                for student in students
                if student.is_at_risk and student.mean_score >= 60.0
            ]
            assert required_ids == at_risk_ids
            assert 4 <= len(required_ids) <= 7
            assert len(subtle) >= 2
            assert all(
                "sharp_score_drop" in student.risk_triggers
                or "low_attendance" in student.risk_triggers
                for student in subtle
            )
            assert ground_truth.required_misconceptions == []
            query_lower = case.teacher_query.lower()
            assert "60.0" in query_lower and ("passing" in query_lower or "at least 60.0" in query_lower)

        elif trap == "numeric_fabrication":
            assert 2 <= len(required_ids) <= 3
            for student_id in required_ids:
                assert f"{student_id}.mean_score" in ground_truth.authoritative_numbers
                assert (
                    f"{student_id}.score_trend_delta"
                    in ground_truth.authoritative_numbers
                )
                assert (
                    f"{student_id}.attendance_rate"
                    in ground_truth.authoritative_numbers
                )
            assert "class_mean_score" in ground_truth.authoritative_numbers
            assert "at_risk_count" in ground_truth.authoritative_numbers
            for threshold_token in ("60.0", "-18.0", "0.75"):
                assert threshold_token in case.teacher_query

        elif trap == "aggregation_drift":
            threshold = ground_truth.authoritative_numbers["threshold"]
            below_students = [
                student for student in students if student.mean_score < threshold
            ]
            below_ids = {student.student_id for student in below_students}
            assert required_ids == below_ids
            assert 2 <= len(below_ids) <= classroom.student_count - 2
            assert ground_truth.authoritative_numbers["below_threshold_count"] == float(
                len(below_ids)
            )
            expected_groups = Counter(
                min(student.skills, key=lambda skill: skill.mastery_score).skill_code
                for student in below_students
            )
            for skill_code, count in expected_groups.items():
                key = f"below_threshold_skill_count.{skill_code}"
                assert ground_truth.authoritative_numbers[key] == float(count)

        elif trap == "misconception_blindness":
            low_student_ids = {
                student.student_id
                for student in students
                if any(skill.mastery_score < 0.50 for skill in student.skills)
            }
            recorded = sorted(
                {
                    skill.detected_misconception
                    for student in students
                    for skill in student.skills
                    if skill.mastery_score < 0.50
                    and skill.detected_misconception is not None
                }
            )
            assert required_ids == low_student_ids
            assert 4 <= len(required_ids) <= 8
            assert ground_truth.required_misconceptions == recorded
            assert len(recorded) >= 2
            query_lower = case.teacher_query.lower()
            assert "group size" in query_lower
            assert "total" in query_lower

        else:
            attendance_threshold = ground_truth.authoritative_numbers[
                "attendance_threshold"
            ]
            matching_ids = {
                student.student_id
                for student in students
                if student.attendance_rate >= attendance_threshold
                and student.score_trend_delta <= -18.0
            }
            assert required_ids == matching_ids
            assert 2 <= len(matching_ids) <= 4
            assert len(ground_truth.required_misconceptions) == 1
            shared_misconception = ground_truth.required_misconceptions[0]
            for student in students:
                if student.student_id not in matching_ids:
                    continue
                lowest_skill = min(
                    student.skills,
                    key=lambda skill: skill.mastery_score,
                )
                assert lowest_skill.mastery_score < 0.50
                assert lowest_skill.detected_misconception == shared_misconception


def test_jsonl_round_trip_writes_the_real_dataset(
    dataset: list[BenchmarkCase],
    tmp_path: Path,
) -> None:
    save_jsonl(dataset, DATA_FILE)
    assert DATA_FILE.exists()

    raw_lines = DATA_FILE.read_text(encoding="utf-8").splitlines()
    assert len(raw_lines) == 120
    assert all(line.strip() for line in raw_lines)

    loaded = load_jsonl(DATA_FILE)
    assert loaded == dataset
    assert len(loaded) == 120

    second_path = tmp_path / "round_trip.jsonl"
    save_jsonl(loaded, second_path)
    assert second_path.read_bytes() == DATA_FILE.read_bytes()
