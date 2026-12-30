"""Strict Pydantic v2 schemas for EduGround-Bench cases and ground truth.

The models in this module are intentionally strict: unknown fields are rejected,
numeric fields are not silently coerced from strings, and all aggregate values
are checked against the underlying student records.
"""

from __future__ import annotations

import math
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationInfo, field_validator, model_validator

RISK_MEAN_SCORE_THRESHOLD = 60.0
RISK_TREND_DELTA_THRESHOLD = -18.0
RISK_ATTENDANCE_THRESHOLD = 0.75
MISCONCEPTION_MASTERY_THRESHOLD = 0.50

TrapCategory = Literal[
    "silent_omission",
    "numeric_fabrication",
    "aggregation_drift",
    "misconception_blindness",
    "multi_constraint",
]
Difficulty = Literal["easy", "medium", "hard"]

ScoreValue = Annotated[float, Field(ge=0.0, le=100.0, strict=True)]


def compute_risk_triggers(
    mean_score: float,
    score_trend_delta: float,
    attendance_rate: float,
) -> list[str]:
    """Return the ordered risk triggers implied by the three benchmark rules.

    The order is fixed so that logically identical records serialize identically:
    ``low_mean_score``, ``sharp_score_drop``, then ``low_attendance``.
    """

    triggers: list[str] = []
    if mean_score < RISK_MEAN_SCORE_THRESHOLD:
        triggers.append("low_mean_score")
    if score_trend_delta <= RISK_TREND_DELTA_THRESHOLD:
        triggers.append("sharp_score_drop")
    if attendance_rate < RISK_ATTENDANCE_THRESHOLD:
        triggers.append("low_attendance")
    return triggers


def _require_precision(value: float, decimals: int, field_name: str) -> float:
    """Reject a float carrying more decimal places than the schema allows."""

    if round(value, decimals) != value:
        raise ValueError(f"{field_name} must be rounded to at most {decimals} decimal places")
    return value


class _StrictModel(BaseModel):
    """Shared strict configuration for every benchmark model."""

    model_config = ConfigDict(
        extra="forbid",
        strict=True,
        str_strip_whitespace=True,
        validate_assignment=True,
    )


class SkillMastery(_StrictModel):
    """A student's mastery of one skill and any detected misconception."""

    skill_code: str = Field(min_length=1)
    skill_name: str = Field(min_length=1)
    mastery_score: float = Field(ge=0.0, le=1.0)
    detected_misconception: str | None = Field(default=None, min_length=1)

    @field_validator("mastery_score")
    @classmethod
    def _validate_mastery_precision(cls, value: float) -> float:
        return _require_precision(value, 2, "mastery_score")


class StudentRecord(_StrictModel):
    """One synthetic student with deterministic metrics and risk indicators."""

    student_id: str = Field(min_length=1)
    student_alias: str = Field(min_length=1)
    attendance_rate: float = Field(ge=0.0, le=1.0)
    recent_scores: list[ScoreValue] = Field(min_length=3, max_length=3)
    mean_score: float = Field(ge=0.0, le=100.0)
    score_trend_delta: float = Field(ge=-100.0, le=100.0)
    is_at_risk: bool
    risk_triggers: list[str] = Field(default_factory=list)
    skills: list[SkillMastery] = Field(min_length=1)

    @field_validator("attendance_rate", "mean_score", "score_trend_delta")
    @classmethod
    def _validate_two_decimal_fields(cls, value: float, info: ValidationInfo) -> float:
        return _require_precision(value, 2, str(info.field_name))

    @field_validator("skills")
    @classmethod
    def _validate_unique_skill_codes(cls, skills: list[SkillMastery]) -> list[SkillMastery]:
        codes = [skill.skill_code for skill in skills]
        if len(codes) != len(set(codes)):
            raise ValueError("skills must not contain duplicate skill_code entries")
        return skills

    @model_validator(mode="after")
    def _validate_derived_fields(self) -> StudentRecord:
        for score in self.recent_scores:
            _require_precision(score, 1, "recent_scores")

        expected_mean = round(math.fsum(self.recent_scores) / len(self.recent_scores), 2)
        if self.mean_score != expected_mean:
            raise ValueError(f"mean_score must equal {expected_mean}, got {self.mean_score}")

        expected_delta = round(self.recent_scores[-1] - self.recent_scores[0], 2)
        if self.score_trend_delta != expected_delta:
            raise ValueError(
                f"score_trend_delta must equal {expected_delta}, got {self.score_trend_delta}"
            )

        expected_triggers = compute_risk_triggers(
            self.mean_score,
            self.score_trend_delta,
            self.attendance_rate,
        )
        if self.risk_triggers != expected_triggers:
            raise ValueError(
                f"risk_triggers must equal {expected_triggers}, got {self.risk_triggers}"
            )
        if self.is_at_risk != bool(expected_triggers):
            raise ValueError(
                f"is_at_risk must equal {bool(expected_triggers)} for the recorded metrics"
            )
        return self


class ClassroomSnapshot(_StrictModel):
    """A complete synthetic classroom snapshot with verified aggregates."""

    classroom_id: str = Field(min_length=1)
    subject: str = Field(min_length=1)
    student_count: int = Field(ge=1)
    class_mean_score: float = Field(ge=0.0, le=100.0)
    at_risk_count: int = Field(ge=0)
    students: list[StudentRecord] = Field(min_length=1)

    @field_validator("class_mean_score")
    @classmethod
    def _validate_class_mean_precision(cls, value: float) -> float:
        return _require_precision(value, 2, "class_mean_score")

    @model_validator(mode="after")
    def _validate_classroom_aggregates(self) -> ClassroomSnapshot:
        if self.student_count != len(self.students):
            raise ValueError(
                f"student_count must equal len(students) ({len(self.students)}), "
                f"got {self.student_count}"
            )

        student_ids = [student.student_id for student in self.students]
        if len(student_ids) != len(set(student_ids)):
            raise ValueError("students must not contain duplicate student_id entries")

        expected_mean = round(
            math.fsum(student.mean_score for student in self.students) / len(self.students),
            2,
        )
        if self.class_mean_score != expected_mean:
            raise ValueError(
                f"class_mean_score must equal {expected_mean}, got {self.class_mean_score}"
            )

        expected_at_risk = sum(1 for student in self.students if student.is_at_risk)
        if self.at_risk_count != expected_at_risk:
            raise ValueError(
                f"at_risk_count must equal {expected_at_risk}, got {self.at_risk_count}"
            )
        return self


class GroundTruthSpec(_StrictModel):
    """Ground truth used to audit an answer against a classroom snapshot.

    ``valid_numeric_universe`` is deduplicated and contains every number present
    in the snapshot, every valid derived aggregate, and every threshold stated
    explicitly in the teacher query.
    """

    trap_category: TrapCategory
    required_student_ids: list[str] = Field(default_factory=list)
    forbidden_student_ids: list[str] = Field(default_factory=list)
    authoritative_numbers: dict[str, float] = Field(min_length=1)
    valid_numeric_universe: list[float] = Field(min_length=1)
    required_misconceptions: list[str] = Field(default_factory=list)

    @field_validator("required_student_ids", "forbidden_student_ids")
    @classmethod
    def _validate_student_id_lists(cls, values: list[str]) -> list[str]:
        if any(not value.strip() for value in values):
            raise ValueError("student ID lists must not contain empty values")
        if len(values) != len(set(values)):
            raise ValueError("student ID lists must not contain duplicates")
        return values

    @field_validator("required_misconceptions")
    @classmethod
    def _validate_misconceptions(cls, values: list[str]) -> list[str]:
        if any(not value.strip() for value in values):
            raise ValueError("required_misconceptions must not contain empty values")
        if len(values) != len(set(values)):
            raise ValueError("required_misconceptions must not contain duplicates")
        return values

    @field_validator("authoritative_numbers")
    @classmethod
    def _validate_authoritative_numbers(cls, values: dict[str, float]) -> dict[str, float]:
        for key, value in values.items():
            if not key.strip():
                raise ValueError("authoritative_numbers keys must not be empty")
            _require_precision(value, 2, f"authoritative_numbers[{key}]")
        return values

    @field_validator("valid_numeric_universe")
    @classmethod
    def _validate_numeric_universe(cls, values: list[float]) -> list[float]:
        if len(values) != len(set(values)):
            raise ValueError("valid_numeric_universe must be deduplicated")
        for value in values:
            _require_precision(value, 2, "valid_numeric_universe")
        return values

    @model_validator(mode="after")
    def _validate_ground_truth_consistency(self) -> GroundTruthSpec:
        overlap = set(self.required_student_ids) & set(self.forbidden_student_ids)
        if overlap:
            raise ValueError(
                f"required_student_ids and forbidden_student_ids overlap: {sorted(overlap)}"
            )

        universe = set(self.valid_numeric_universe)
        missing = [
            key for key, value in self.authoritative_numbers.items() if value not in universe
        ]
        if missing:
            raise ValueError(
                f"authoritative_numbers values must appear in valid_numeric_universe: {missing}"
            )
        return self


class BenchmarkCase(_StrictModel):
    """A single teacher query, classroom snapshot, and auditable ground truth."""

    case_id: str = Field(min_length=1)
    difficulty: Difficulty
    teacher_query: str = Field(min_length=20)
    classroom: ClassroomSnapshot
    ground_truth: GroundTruthSpec

    @model_validator(mode="after")
    def _validate_ground_truth_references(self) -> BenchmarkCase:
        student_ids = {student.student_id for student in self.classroom.students}
        referenced_ids = set(self.ground_truth.required_student_ids) | set(
            self.ground_truth.forbidden_student_ids
        )
        unknown_ids = sorted(referenced_ids - student_ids)
        if unknown_ids:
            raise ValueError(
                f"ground_truth references student IDs missing from the classroom: {unknown_ids}"
            )

        recorded_misconceptions = {
            skill.detected_misconception
            for student in self.classroom.students
            for skill in student.skills
            if skill.mastery_score < MISCONCEPTION_MASTERY_THRESHOLD
            and skill.detected_misconception is not None
        }
        missing_misconceptions = sorted(
            set(self.ground_truth.required_misconceptions) - recorded_misconceptions
        )
        if missing_misconceptions:
            raise ValueError(
                "required_misconceptions must be recorded in a low-mastery skill: "
                f"{missing_misconceptions}"
            )
        return self
