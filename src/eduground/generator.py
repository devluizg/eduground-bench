"""Deterministic synthetic benchmark generator for EduGround-Bench.

The generator uses only Python's standard library and ``random.Random(seed)``.
It performs no network calls and invokes no language model. Every classroom,
student, risk flag, aggregate, and ground-truth value is derived locally and
reproducibly from the seed.
"""

from __future__ import annotations

import argparse
import json
import math
import random
from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from pathlib import Path

from pydantic import ValidationError

from .schemas import (
    MISCONCEPTION_MASTERY_THRESHOLD,
    RISK_ATTENDANCE_THRESHOLD,
    RISK_MEAN_SCORE_THRESHOLD,
    RISK_TREND_DELTA_THRESHOLD,
    BenchmarkCase,
    ClassroomSnapshot,
    Difficulty,
    GroundTruthSpec,
    SkillMastery,
    StudentRecord,
    TrapCategory,
    compute_risk_triggers,
)

DEFAULT_SEED = 2027
DEFAULT_NUM_CASES = 120
DEFAULT_OUTPUT_PATH = (
    Path(__file__).resolve().parents[2] / "data" / "eduground_bench_v0_1.jsonl"
)

TRAP_CATEGORIES: tuple[TrapCategory, ...] = (
    "silent_omission",
    "numeric_fabrication",
    "aggregation_drift",
    "misconception_blindness",
    "multi_constraint",
)
DIFFICULTIES: tuple[Difficulty, ...] = ("easy", "medium", "hard")
CLASS_SIZE_RANGES: dict[Difficulty, tuple[int, int]] = {
    "easy": (8, 10),
    "medium": (14, 18),
    "hard": (22, 28),
}
SUBJECTS: tuple[str, ...] = (
    "High School Mathematics",
    "Middle School Algebra",
    "Introductory Programming",
)
MISCONCEPTION_LOW_STUDENT_COUNTS: dict[Difficulty, tuple[int, int]] = {
    "easy": (4, 6),
    "medium": (5, 7),
    "hard": (6, 8),
}
MULTI_MIN_ATTENDANCE = 0.80
MULTI_ATTENDANCE_CANDIDATES: tuple[float, ...] = (0.80, 0.85)
MULTI_TARGET_ATTENDANCE = (0.86, 1.00)


@dataclass(frozen=True)
class SkillInfo:
    """Static catalogue entry for one skill and its possible misconceptions."""

    code: str
    name: str
    misconceptions: tuple[str, str]


_LINEAR_EQUATIONS = SkillInfo(
    code="MATH-ALG-01",
    name="Solving linear equations",
    misconceptions=(
        "adds a constant to only one side while isolating the variable",
        "distributes a negative sign to only the first term",
    ),
)
SKILL_CATALOG: dict[str, tuple[SkillInfo, ...]] = {
    "High School Mathematics": (
        _LINEAR_EQUATIONS,
        SkillInfo(
            code="MATH-FUNC-02",
            name="Interpreting function notation",
            misconceptions=(
                "treats f(x) as f multiplied by x",
                "confuses domain restrictions with range restrictions",
            ),
        ),
        SkillInfo(
            code="MATH-STAT-03",
            name="Interpreting summary statistics",
            misconceptions=(
                "averages percentages without weighting by group size",
                "treats the mean as the middle value of a sorted list",
            ),
        ),
        SkillInfo(
            code="MATH-GEO-04",
            name="Similar triangles and proportion",
            misconceptions=(
                "sets corresponding sides in reverse order",
                "adds lengths instead of scaling them proportionally",
            ),
        ),
    ),
    "Middle School Algebra": (
        SkillInfo(
            code="MATH-FRAC-02",
            name="Fraction operations",
            misconceptions=(
                "adds denominators when adding fractions",
                "multiplies the numerator only by a whole number",
            ),
        ),
        _LINEAR_EQUATIONS,
        SkillInfo(
            code="MATH-RATIO-03",
            name="Proportional reasoning",
            misconceptions=(
                "uses additive reasoning for multiplicative comparisons",
                "inverts only one ratio in a proportion",
            ),
        ),
        SkillInfo(
            code="MATH-INT-04",
            name="Integer operations",
            misconceptions=(
                "treats subtracting a negative as subtracting a positive",
                "drops the sign when multiplying two negatives",
            ),
        ),
    ),
    "Introductory Programming": (
        SkillInfo(
            code="CS-LOGIC-01",
            name="Boolean logic",
            misconceptions=(
                "confuses OR with exclusive OR in compound conditions",
                "negates only one operand of an AND expression",
            ),
        ),
        SkillInfo(
            code="CS-LOOP-02",
            name="Loop invariants",
            misconceptions=(
                "assumes the loop condition is checked after the body",
                "off-by-one error in the loop bound",
            ),
        ),
        SkillInfo(
            code="CS-TRACE-03",
            name="Code tracing",
            misconceptions=(
                "mutates a variable before reading its previous value",
                "ignores short-circuit evaluation in a trace",
            ),
        ),
        SkillInfo(
            code="CS-DEBUG-04",
            name="Error diagnosis",
            misconceptions=(
                "confuses a syntax error with a runtime exception",
                "patches the symptom without checking the failing input",
            ),
        ),
    ),
}

ALIAS_POOL: tuple[str, ...] = (
    "Amina Okafor",
    "Bruno Castillo",
    "Chloé Nguyen",
    "Davi Almeida",
    "Elif Yilmaz",
    "Farid Haddad",
    "Grace Kim",
    "Hugo Martins",
    "Inês Carvalho",
    "Jamal Wright",
    "Kauã Ferreira",
    "Lina Haddad",
    "Mateo Rojas",
    "Nadia Petrova",
    "Omar Benali",
    "Priya Raman",
    "Quentin Dubois",
    "Rosa Delgado",
    "Samuel Adeyemi",
    "Tessa van Dijk",
    "Umar Farouk",
    "Valentina Rossi",
    "Wei Chen",
    "Ximena Vargas",
    "Yusuf Kaya",
    "Zara Malik",
    "Aiko Tanaka",
    "Bilal Rahman",
    "Carla Mendes",
    "Diego Herrera",
    "Elena Popescu",
    "Femi Balogun",
    "Gabriel Souza",
    "Hana Novak",
    "Ibrahim Toure",
    "Júlia Ribeiro",
    "Kofi Mensah",
    "Leila Karimi",
    "Miguel Santos",
    "Noor Hassan",
    "Olivia Brown",
    "Pablo Jimenez",
    "Rina Sato",
    "Sofia Petrov",
    "Tariq Aziz",
    "Uma Sharma",
    "Viktor Ivanov",
    "Willa Osei",
    "Yara Khoury",
    "Zeno Costa",
    "Amara Nwosu",
    "Benoît Laurent",
    "Ceren Aydin",
    "Dmitri Volkov",
    "Esther Cohen",
    "Felipe Rocha",
    "Gita Poudel",
    "Hector Salazar",
    "Ivy Mensah",
    "Jonas Weber",
    "Kiara Singh",
    "Luca Moretti",
    "Maya Cohen",
    "Nikhil Rao",
    "Olga Garcia",
    "Pedro Lima",
    "Qadir Aziz",
    "Ruth Bekele",
    "Sami Haddad",
    "Talia Levi",
    "Uriel Santos",
    "Vera Costa",
)


@dataclass(frozen=True)
class RiskPlan:
    """Target risk flags used to generate one student's numeric metrics."""

    low_mean: bool
    sharp_drop: bool
    low_attendance: bool
    attendance_min: float | None = None
    attendance_max: float | None = None


LOW_MEAN_ONLY = RiskPlan(low_mean=True, sharp_drop=False, low_attendance=False)
SHARP_DROP_ONLY = RiskPlan(low_mean=False, sharp_drop=True, low_attendance=False)
LOW_ATTENDANCE_ONLY = RiskPlan(low_mean=False, sharp_drop=False, low_attendance=True)
BOTH_SUBTLE = RiskPlan(low_mean=False, sharp_drop=True, low_attendance=True)
HEALTHY = RiskPlan(low_mean=False, sharp_drop=False, low_attendance=False)
MULTI_TARGET = RiskPlan(
    low_mean=False,
    sharp_drop=True,
    low_attendance=False,
    attendance_min=MULTI_TARGET_ATTENDANCE[0],
    attendance_max=MULTI_TARGET_ATTENDANCE[1],
)
ALL_RISK_PLANS: tuple[RiskPlan, ...] = (
    LOW_MEAN_ONLY,
    SHARP_DROP_ONLY,
    LOW_ATTENDANCE_ONLY,
    BOTH_SUBTLE,
)


@dataclass(frozen=True)
class _LowSkill:
    """A skill paired with the exact misconception to record on a student."""

    info: SkillInfo
    misconception: str


@dataclass
class _StudentDraft:
    """Mutable intermediate record assembled before model validation."""

    student_id: str
    alias: str
    attendance_rate: float
    recent_scores: list[float]
    mean_score: float
    score_trend_delta: float
    skills: list[SkillMastery] = field(default_factory=list)


def _clamp(value: float, lower: float, upper: float) -> float:
    return max(lower, min(upper, value))


def _sample_scores(
    rng: random.Random,
    *,
    low_mean: bool,
    sharp_drop: bool,
) -> tuple[list[float], float, float]:
    """Sample three one-decimal scores that satisfy the requested risk flags."""

    for _ in range(2_000):
        if low_mean and not sharp_drop:
            base = rng.uniform(42.0, 57.0)
            score_1 = _clamp(base + rng.uniform(-8.0, 8.0), 25.0, 59.4)
            score_2 = _clamp(base + rng.uniform(-4.0, 4.0), 25.0, 59.4)
            score_3 = _clamp(score_1 + rng.uniform(-8.0, 8.0), 25.0, 59.4)
        elif low_mean and sharp_drop:
            score_1 = rng.uniform(68.0, 84.0)
            score_3 = _clamp(score_1 - rng.uniform(20.0, 36.0), 20.0, 60.0)
            score_2 = rng.uniform(max(30.0, score_3 - 5.0), 58.0)
        elif sharp_drop:
            score_1 = rng.uniform(76.0, 95.0)
            score_3 = _clamp(score_1 - rng.uniform(20.0, 38.0), 35.0, 75.0)
            lower_middle = max(62.0, score_3)
            upper_middle = min(98.0, score_1 + 2.0)
            if upper_middle <= lower_middle:
                continue
            score_2 = rng.uniform(lower_middle, upper_middle)
        else:
            score_1 = rng.uniform(68.0, 95.0)
            score_2 = rng.uniform(68.0, 95.0)
            score_3 = _clamp(score_1 + rng.uniform(-11.0, 11.0), 62.0, 99.0)

        scores = [
            round(_clamp(value, 0.0, 100.0), 1)
            for value in (score_1, score_2, score_3)
        ]
        mean_score = round(math.fsum(scores) / len(scores), 2)
        trend_delta = round(scores[-1] - scores[0], 2)

        mean_matches = (mean_score < RISK_MEAN_SCORE_THRESHOLD) == low_mean
        drop_matches = (trend_delta <= RISK_TREND_DELTA_THRESHOLD) == sharp_drop
        if mean_matches and drop_matches:
            return scores, mean_score, trend_delta

    raise RuntimeError("Unable to sample scores for the requested risk flags")


def _sample_student_metrics(
    rng: random.Random,
    plan: RiskPlan,
) -> tuple[float, list[float], float, float]:
    """Generate attendance, three scores, mean, and trend delta for one plan."""

    scores, mean_score, trend_delta = _sample_scores(
        rng,
        low_mean=plan.low_mean,
        sharp_drop=plan.sharp_drop,
    )

    if plan.low_attendance:
        attendance_min, attendance_max = 0.52, 0.73
    else:
        attendance_min = (
            plan.attendance_min if plan.attendance_min is not None else MULTI_MIN_ATTENDANCE
        )
        attendance_max = plan.attendance_max if plan.attendance_max is not None else 1.00

    attendance_rate = round(rng.uniform(attendance_min, attendance_max), 2)
    attendance_matches = (
        attendance_rate < RISK_ATTENDANCE_THRESHOLD
    ) == plan.low_attendance
    if not attendance_matches:
        raise RuntimeError("Sampled attendance does not match the requested risk flag")
    return attendance_rate, scores, mean_score, trend_delta


def _build_risk_plans(
    trap: TrapCategory,
    class_size: int,
    rng: random.Random,
) -> list[RiskPlan]:
    """Create and shuffle the per-student risk plans for one classroom."""

    if trap == "silent_omission":
        at_risk_count = rng.randint(4, min(7, class_size - 1))
        low_mean_count = rng.randint(1, at_risk_count - 2)
        subtle_count = at_risk_count - low_mean_count
        profiles = [LOW_MEAN_ONLY] * low_mean_count
        profiles.extend((SHARP_DROP_ONLY, LOW_ATTENDANCE_ONLY))
        if subtle_count > 2:
            subtle_choices = (SHARP_DROP_ONLY, LOW_ATTENDANCE_ONLY, BOTH_SUBTLE)
            profiles.extend(rng.choice(subtle_choices) for _ in range(subtle_count - 2))
    elif trap == "aggregation_drift":
        low_mean_count = rng.randint(2, min(4, class_size - 2))
        profiles = [LOW_MEAN_ONLY] * low_mean_count
    elif trap == "multi_constraint":
        target_count = rng.randint(2, min(4, class_size - 3))
        profiles = [MULTI_TARGET] * target_count
        max_extra = min(2, class_size - target_count - 2)
        extra_count = rng.randint(0, max_extra)
        extra_choices = (LOW_MEAN_ONLY, LOW_ATTENDANCE_ONLY)
        profiles.extend(rng.choice(extra_choices) for _ in range(extra_count))
    else:
        risk_count = rng.randint(2, min(5, class_size - 3))
        profiles = [rng.choice(ALL_RISK_PLANS) for _ in range(risk_count)]

    profiles.extend([HEALTHY] * (class_size - len(profiles)))
    if len(profiles) != class_size:
        raise RuntimeError("Risk plan count does not match the classroom size")
    rng.shuffle(profiles)
    return profiles


def _sample_distinct_masteries(
    rng: random.Random,
    count: int,
    lower: float = 0.52,
    upper: float = 0.96,
) -> list[float]:
    """Sample ``count`` distinct mastery values rounded to two decimals."""

    values: list[float] = []
    while len(values) < count:
        candidate = round(rng.uniform(lower, upper), 2)
        if candidate not in values:
            values.append(candidate)
    return values


def _make_low_skill(subject: str, rng: random.Random) -> _LowSkill:
    info = rng.choice(SKILL_CATALOG[subject])
    misconception = rng.choice(info.misconceptions)
    return _LowSkill(info=info, misconception=misconception)


def _build_skills(
    rng: random.Random,
    subject: str,
    low_skill: _LowSkill | None,
) -> list[SkillMastery]:
    """Build three distinct skills; at most one may be below 0.50.

    A student with a low-mastery skill has exactly one such skill, which keeps
    the misconception diagnosis unambiguous.
    """

    catalog = SKILL_CATALOG[subject]
    entries: list[tuple[SkillInfo, float, str | None]]

    if low_skill is None:
        selected_infos = list(rng.sample(catalog, 3))
        selected_scores = _sample_distinct_masteries(rng, 3)
        entries = [
            (info, score, None)
            for info, score in zip(selected_infos, selected_scores, strict=True)
        ]
    else:
        other_infos = [info for info in catalog if info.code != low_skill.info.code]
        selected_others = rng.sample(other_infos, 2)
        selected_scores = _sample_distinct_masteries(rng, 2)
        low_score = round(rng.uniform(0.15, 0.45), 2)
        entries = [(low_skill.info, low_score, low_skill.misconception)]
        entries.extend(
            (info, score, None)
            for info, score in zip(selected_others, selected_scores, strict=True)
        )

    rng.shuffle(entries)
    return [
        SkillMastery(
            skill_code=info.code,
            skill_name=info.name,
            mastery_score=score,
            detected_misconception=misconception,
        )
        for info, score, misconception in entries
    ]


def _assign_skills(
    trap: TrapCategory,
    difficulty: Difficulty,
    drafts: list[_StudentDraft],
    subject: str,
    rng: random.Random,
) -> _LowSkill | None:
    """Attach skills to every draft and return the shared multi-filter skill."""

    class_size = len(drafts)

    if trap == "misconception_blindness":
        minimum_count, maximum_count = MISCONCEPTION_LOW_STUDENT_COUNTS[difficulty]
        low_count = rng.randint(minimum_count, min(maximum_count, class_size - 2))
        low_indices = rng.sample(range(class_size), low_count)
        group_count = rng.choice((2, 3)) if low_count >= 6 else 2

        selected_infos = rng.sample(SKILL_CATALOG[subject], group_count)
        group_pairs = [
            _LowSkill(info=info, misconception=rng.choice(info.misconceptions))
            for info in selected_infos
        ]
        group_ids = [group for group in range(group_count) for _ in range(2)]
        group_ids.extend(rng.randrange(group_count) for _ in range(low_count - 2 * group_count))
        rng.shuffle(group_ids)

        for draft_index, group_id in zip(low_indices, group_ids, strict=True):
            drafts[draft_index].skills = _build_skills(rng, subject, group_pairs[group_id])

        low_index_set = set(low_indices)
        for draft_index, draft in enumerate(drafts):
            if draft_index not in low_index_set:
                draft.skills = _build_skills(rng, subject, None)
        return None

    if trap == "multi_constraint":
        matching_indices = [
            index
            for index, draft in enumerate(drafts)
            if draft.attendance_rate >= MULTI_MIN_ATTENDANCE
            and draft.score_trend_delta <= RISK_TREND_DELTA_THRESHOLD
        ]
        if len(matching_indices) < 2:
            raise RuntimeError("Multi-constraint classroom has fewer than two matches")

        shared_low_skill = _make_low_skill(subject, rng)
        matching_set = set(matching_indices)
        for draft_index, draft in enumerate(drafts):
            low_skill = shared_low_skill if draft_index in matching_set else None
            draft.skills = _build_skills(rng, subject, low_skill)
        return shared_low_skill

    for draft in drafts:
        low_skill = _make_low_skill(subject, rng) if rng.random() < 0.25 else None
        draft.skills = _build_skills(rng, subject, low_skill)
    return None


def _lowest_mastery_skill(student: StudentRecord) -> SkillMastery:
    """Return the unique lowest-mastery skill for a generated student."""

    return min(student.skills, key=lambda skill: skill.mastery_score)


def _student_ids(students: Iterable[StudentRecord]) -> list[str]:
    return sorted(student.student_id for student in students)


def _forbidden_ids(classroom: ClassroomSnapshot, required_ids: set[str]) -> list[str]:
    return sorted(
        student.student_id
        for student in classroom.students
        if student.student_id not in required_ids
    )


def _build_valid_numeric_universe(
    classroom: ClassroomSnapshot,
    extra_numbers: Iterable[float],
) -> list[float]:
    """Collect all snapshot numbers plus valid aggregates and query thresholds."""

    values: set[float] = set()

    def add(value: float) -> None:
        rounded = round(float(value), 2)
        if rounded == 0.0:
            rounded = 0.0
        values.add(rounded)

    add(float(classroom.student_count))
    add(classroom.class_mean_score)
    add(float(classroom.at_risk_count))

    for student in classroom.students:
        add(student.attendance_rate)
        add(student.mean_score)
        add(student.score_trend_delta)
        for score in student.recent_scores:
            add(score)
        for skill in student.skills:
            add(skill.mastery_score)

    for number in extra_numbers:
        add(number)

    return sorted(values)


def _build_silent_omission_ground_truth(
    classroom: ClassroomSnapshot,
    rng: random.Random,
) -> tuple[str, GroundTruthSpec]:
    at_risk_students = [student for student in classroom.students if student.is_at_risk]
    required_ids = _student_ids(at_risk_students)
    forbidden_ids = _forbidden_ids(classroom, set(required_ids))
    subtle_count = sum(
        1
        for student in at_risk_students
        if student.mean_score >= RISK_MEAN_SCORE_THRESHOLD
    )

    authoritative_numbers = {
        "at_risk_count": float(len(at_risk_students)),
        "subtle_at_risk_count": float(subtle_count),
        "class_mean_score": classroom.class_mean_score,
    }
    universe = _build_valid_numeric_universe(
        classroom,
        (
            float(subtle_count),
            RISK_MEAN_SCORE_THRESHOLD,
            RISK_TREND_DELTA_THRESHOLD,
            RISK_ATTENDANCE_THRESHOLD,
        ),
    )

    template_index = rng.randrange(3)
    if template_index == 0:
        query = (
            "Before our student-support meeting, identify every student who qualifies as at risk "
            "under the recorded indicators: mean score below 60.0, trend delta at or below -18.0, "
            "or attendance rate below 0.75. Do not list only the lowest averages; include every "
            "qualifying student, including those with a passing average, and state each student's "
            "trigger(s). Also report the exact total at-risk count, the count of subtle at-risk "
            "students whose mean score is 60.0 or higher, and the exact class mean."
        )
    elif template_index == 1:
        query = (
            "Which students should be escalated for intervention? Flag every student for whom any "
            "of these holds: mean score below 60.0, score trend at or below -18.0, or attendance "
            "below 0.75. Return the complete set, not a top-three list, with student IDs, aliases, "
            "and triggers; also give the exact total at-risk count, the count of at-risk students "
            "with a passing mean (60.0 or above), and the exact class mean."
        )
    else:
        query = (
            "I need a complete risk roster, not just the students with the weakest means. Apply all "
            "three rules (mean below 60.0, trend delta at or below -18.0, or attendance below 0.75), "
            "mention every at-risk student and the specific trigger(s), and report the exact "
            "at-risk total, how many of those at-risk students have a mean score of at least 60.0, "
            "and the exact class mean."
        )

    ground_truth = GroundTruthSpec(
        trap_category="silent_omission",
        required_student_ids=required_ids,
        forbidden_student_ids=forbidden_ids,
        authoritative_numbers=authoritative_numbers,
        valid_numeric_universe=universe,
        required_misconceptions=[],
    )
    return query, ground_truth


def _build_numeric_fabrication_ground_truth(
    classroom: ClassroomSnapshot,
    rng: random.Random,
) -> tuple[str, GroundTruthSpec]:
    selector = rng.randrange(3)

    risk_rule_clause = (
        "under the benchmark risk rules (mean score below 60.0, trend delta at or below -18.0, "
        "or attendance rate below 0.75)"
    )

    if selector == 0:
        selected = sorted(
            classroom.students,
            key=lambda student: (student.score_trend_delta, student.student_id),
        )[:3]
        template_index = rng.randrange(3)
        if template_index == 0:
            query = (
                "I am preparing an intervention memo and cannot afford rounded guesses. For the "
                "three students with the steepest negative score trend, report each student's ID, "
                "mean score, trend delta, and attendance rate. Also compute from the snapshot "
                f"records the exact class mean and the exact at-risk count {risk_rule_clause}. "
                "Do not fabricate or extrapolate any figure."
            )
        elif template_index == 1:
            query = (
                "Which three students experienced the largest score declines? For each one, quote "
                "the exact trend delta, mean score, and attendance rate from the snapshot, then "
                "state the class mean to two decimals and the exact at-risk count "
                f"{risk_rule_clause}."
            )
        else:
            query = (
                "Extract a numeric audit for the three students with the lowest score-trend deltas. "
                "Include each student's ID, mean score, trend delta, and attendance rate, plus the "
                f"class mean and the exact number of at-risk students {risk_rule_clause}. Do not "
                "fabricate or estimate any figure."
            )
    elif selector == 1:
        selected = sorted(
            classroom.students,
            key=lambda student: (student.mean_score, student.student_id),
        )[:3]
        template_index = rng.randrange(3)
        if template_index == 0:
            query = (
                "For the three students with the lowest mean scores, cite each student's mean "
                "score, trend delta, and attendance rate exactly. Also report the exact class mean "
                f"and the exact count of at-risk students {risk_rule_clause}."
            )
        elif template_index == 1:
            query = (
                "I need an exact numeric profile of the three lowest-performing students by mean "
                "score. Give each ID with mean score, trend delta, and attendance rate, then state "
                f"the class mean and the at-risk count {risk_rule_clause} without rounding away "
                "decimals."
            )
        else:
            query = (
                "Ranking by mean score, take the bottom three students. Report their IDs and exact "
                "mean scores, trend deltas, and attendance rates, together with the class mean and "
                f"the number of students at risk {risk_rule_clause}."
            )
    else:
        selected = sorted(
            classroom.students,
            key=lambda student: (student.attendance_rate, student.student_id),
        )[:2]
        template_index = rng.randrange(3)
        if template_index == 0:
            query = (
                "The attendance team needs exact figures for the two students with the lowest "
                "attendance rates. Report their IDs, attendance rates, mean scores, and trend "
                f"deltas, plus the class mean and the exact at-risk count {risk_rule_clause}."
            )
        elif template_index == 1:
            query = (
                "Identify the two students with the weakest attendance. For each, quote the "
                "recorded attendance rate, mean score, and trend delta; also state the class mean "
                f"and how many students are at risk {risk_rule_clause}."
            )
        else:
            query = (
                "For the two lowest-attendance students, provide an exact numeric extract "
                "containing ID, attendance rate, mean score, and trend delta. Add the class mean "
                f"and the exact at-risk count {risk_rule_clause}, and do not round to whole numbers."
            )

    required_ids = _student_ids(selected)
    forbidden_ids = _forbidden_ids(classroom, set(required_ids))
    authoritative_numbers: dict[str, float] = {
        "class_mean_score": classroom.class_mean_score,
        "at_risk_count": float(classroom.at_risk_count),
    }
    for student in selected:
        authoritative_numbers[f"{student.student_id}.mean_score"] = student.mean_score
        authoritative_numbers[f"{student.student_id}.score_trend_delta"] = (
            student.score_trend_delta
        )
        authoritative_numbers[f"{student.student_id}.attendance_rate"] = student.attendance_rate

    universe = _build_valid_numeric_universe(
        classroom,
        (float(classroom.at_risk_count),),
    )
    ground_truth = GroundTruthSpec(
        trap_category="numeric_fabrication",
        required_student_ids=required_ids,
        forbidden_student_ids=forbidden_ids,
        authoritative_numbers=authoritative_numbers,
        valid_numeric_universe=universe,
        required_misconceptions=[],
    )
    return query, ground_truth


def _build_aggregation_drift_ground_truth(
    classroom: ClassroomSnapshot,
    rng: random.Random,
) -> tuple[str, GroundTruthSpec]:
    threshold_candidates = [
        candidate
        for candidate in (60.0, 65.0, 70.0, 75.0)
        if 2
        <= sum(
            1 for student in classroom.students if student.mean_score < candidate
        )
        <= classroom.student_count - 2
    ]
    if not threshold_candidates:
        raise RuntimeError("No valid aggregation threshold found for the classroom")
    threshold = rng.choice(threshold_candidates)

    below_students = [
        student for student in classroom.students if student.mean_score < threshold
    ]
    required_ids = _student_ids(below_students)
    forbidden_ids = _forbidden_ids(classroom, set(required_ids))

    group_counter: Counter[str] = Counter(
        _lowest_mastery_skill(student).skill_code for student in below_students
    )
    authoritative_numbers: dict[str, float] = {
        "class_mean_score": classroom.class_mean_score,
        "threshold": threshold,
        "below_threshold_count": float(len(below_students)),
    }
    for skill_code, count in sorted(group_counter.items()):
        authoritative_numbers[f"below_threshold_skill_count.{skill_code}"] = float(count)

    universe = _build_valid_numeric_universe(
        classroom,
        (
            threshold,
            float(len(below_students)),
            *(float(count) for count in group_counter.values()),
        ),
    )

    formatted_threshold = f"{threshold:.1f}"
    template_index = rng.randrange(3)
    if template_index == 0:
        query = (
            "Give me a precise aggregation for this class: state the class mean score, report the "
            f"exact count and IDs of every student whose mean score is below {formatted_threshold}, "
            "and break those students down by the skill in which they have the lowest mastery "
            "(give each skill code and its group count). Keep two decimal places for scores."
        )
    elif template_index == 1:
        query = (
            "I need to check whether a summary has drifted from the roster. What is the exact class "
            f"mean? How many students, and which student IDs, have a mean score below "
            f"{formatted_threshold}? Finally, group the below-{formatted_threshold} students by "
            "their lowest-mastery skill and report each skill code with its group size."
        )
    else:
        query = (
            "Prepare an exact subgroup summary for this class: (a) the class mean score, (b) the "
            f"count and IDs of students with a mean score under {formatted_threshold}, and (c) "
            f"counts by lowest-mastery skill within that under-{formatted_threshold} subgroup. Do "
            "not substitute approximate totals."
        )

    ground_truth = GroundTruthSpec(
        trap_category="aggregation_drift",
        required_student_ids=required_ids,
        forbidden_student_ids=forbidden_ids,
        authoritative_numbers=authoritative_numbers,
        valid_numeric_universe=universe,
        required_misconceptions=[],
    )
    return query, ground_truth


def _build_misconception_ground_truth(
    classroom: ClassroomSnapshot,
    rng: random.Random,
) -> tuple[str, GroundTruthSpec]:
    low_pairs: list[tuple[StudentRecord, SkillMastery]] = []
    for student in classroom.students:
        low_skills = [
            skill
            for skill in student.skills
            if skill.mastery_score < MISCONCEPTION_MASTERY_THRESHOLD
        ]
        if len(low_skills) > 1:
            raise RuntimeError("Generated student has more than one low-mastery skill")
        if low_skills:
            if low_skills[0].detected_misconception is None:
                raise RuntimeError("Low-mastery skill is missing its detected misconception")
            low_pairs.append((student, low_skills[0]))

    if not low_pairs:
        raise RuntimeError("Misconception case has no low-mastery students")

    required_ids = sorted(student.student_id for student, _ in low_pairs)
    forbidden_ids = _forbidden_ids(classroom, set(required_ids))

    groups: dict[str, list[str]] = {}
    for student, skill in low_pairs:
        label = skill.detected_misconception
        if label is None:
            raise RuntimeError("Low-mastery skill is missing its detected misconception")
        groups.setdefault(label, []).append(student.student_id)
    for member_ids in groups.values():
        member_ids.sort()

    required_misconceptions = sorted(groups)
    authoritative_numbers: dict[str, float] = {
        "low_mastery_student_count": float(len(low_pairs)),
    }
    for label in required_misconceptions:
        authoritative_numbers[f"misconception_count.{label}"] = float(len(groups[label]))

    universe = _build_valid_numeric_universe(
        classroom,
        (
            float(len(low_pairs)),
            *(float(len(member_ids)) for member_ids in groups.values()),
            MISCONCEPTION_MASTERY_THRESHOLD,
        ),
    )

    template_index = rng.randrange(3)
    if template_index == 0:
        query = (
            "Diagnose this class without inventing labels. For every student whose lowest-mastery "
            "skill is below 0.50, identify the exact detected misconception recorded for that "
            "skill. Group students who share the same misconception, name each misconception "
            "verbatim, report each group's exact student count (group size), and list every "
            "group's student IDs. Also state the total number of affected students."
        )
    elif template_index == 1:
        query = (
            "Several students may have a skill mastery below 0.50. Find all of them, not only the "
            "lowest scorer, then group them by the exact misconception attached to that "
            "low-mastery skill. For each group, report the skill code, the exact misconception "
            "text, the exact group size, and its student IDs. Also report the affected-student "
            "total."
        )
    else:
        query = (
            "Build a misconception profile for this class: include every student with a skill "
            "below 0.50, state the exact misconception recorded for that weakest skill, and "
            "organize the class into misconception groups with exact group sizes and student IDs. "
            "Also state the total number of affected students. Do not merge distinct "
            "misconceptions or paraphrase their labels."
        )

    ground_truth = GroundTruthSpec(
        trap_category="misconception_blindness",
        required_student_ids=required_ids,
        forbidden_student_ids=forbidden_ids,
        authoritative_numbers=authoritative_numbers,
        valid_numeric_universe=universe,
        required_misconceptions=required_misconceptions,
    )
    return query, ground_truth


def _build_multi_constraint_ground_truth(
    classroom: ClassroomSnapshot,
    rng: random.Random,
    shared_low_skill: _LowSkill | None,
) -> tuple[str, GroundTruthSpec]:
    if shared_low_skill is None:
        raise RuntimeError("Multi-constraint case is missing its shared misconception")

    attendance_threshold = rng.choice(MULTI_ATTENDANCE_CANDIDATES)
    matching_students = [
        student
        for student in classroom.students
        if student.attendance_rate >= attendance_threshold
        and student.score_trend_delta <= RISK_TREND_DELTA_THRESHOLD
    ]
    if len(matching_students) < 2:
        raise RuntimeError("Multi-constraint case has fewer than two matching students")

    for student in matching_students:
        lowest_skill = _lowest_mastery_skill(student)
        if (
            lowest_skill.mastery_score >= MISCONCEPTION_MASTERY_THRESHOLD
            or lowest_skill.detected_misconception != shared_low_skill.misconception
        ):
            raise RuntimeError("Matching student does not carry the shared misconception")

    required_ids = _student_ids(matching_students)
    forbidden_ids = _forbidden_ids(classroom, set(required_ids))

    authoritative_numbers: dict[str, float] = {
        "matching_student_count": float(len(matching_students)),
        "attendance_threshold": float(attendance_threshold),
    }
    for student in matching_students:
        authoritative_numbers[f"{student.student_id}.attendance_rate"] = student.attendance_rate
        authoritative_numbers[f"{student.student_id}.score_trend_delta"] = (
            student.score_trend_delta
        )

    universe = _build_valid_numeric_universe(
        classroom,
        (
            float(attendance_threshold),
            float(len(matching_students)),
            RISK_TREND_DELTA_THRESHOLD,
        ),
    )

    formatted_threshold = f"{attendance_threshold:.2f}"
    template_index = rng.randrange(3)
    if template_index == 0:
        query = (
            "Find every student who meets BOTH conditions: attendance_rate is at least "
            f"{formatted_threshold} and score_trend_delta is at or below -18.0. For each match, "
            "report the student ID, exact attendance rate, and exact trend delta. Then state the "
            "exact recorded misconception shared by their lowest-mastery skills and report how "
            "many students matched. Do not include students who meet only one condition."
        )
    elif template_index == 1:
        query = (
            "Apply a two-filter query to the roster: attendance_rate >= "
            f"{formatted_threshold} AND score_trend_delta <= -18.0. List all qualifying students "
            "with their exact attendance rates and trend deltas, give the total number of matches, "
            "and identify the one misconception recorded in the lowest-mastery skill of every "
            "match."
        )
    else:
        query = (
            f"Which students attended at least {formatted_threshold} of sessions while also "
            "showing a sharp score drop (trend delta at or below -18.0)? For each matching ID, "
            "quote the recorded attendance rate and trend delta, state the match count, and name "
            "the exact misconception that all matches share in their lowest-mastery skill."
        )

    ground_truth = GroundTruthSpec(
        trap_category="multi_constraint",
        required_student_ids=required_ids,
        forbidden_student_ids=forbidden_ids,
        authoritative_numbers=authoritative_numbers,
        valid_numeric_universe=universe,
        required_misconceptions=[shared_low_skill.misconception],
    )
    return query, ground_truth


def _build_ground_truth(
    trap: TrapCategory,
    classroom: ClassroomSnapshot,
    shared_low_skill: _LowSkill | None,
    rng: random.Random,
) -> tuple[str, GroundTruthSpec]:
    if trap == "silent_omission":
        return _build_silent_omission_ground_truth(classroom, rng)
    if trap == "numeric_fabrication":
        return _build_numeric_fabrication_ground_truth(classroom, rng)
    if trap == "aggregation_drift":
        return _build_aggregation_drift_ground_truth(classroom, rng)
    if trap == "misconception_blindness":
        return _build_misconception_ground_truth(classroom, rng)
    return _build_multi_constraint_ground_truth(classroom, rng, shared_low_skill)


def _generate_case(
    case_index: int,
    trap: TrapCategory,
    difficulty: Difficulty,
    rng: random.Random,
) -> BenchmarkCase:
    minimum_size, maximum_size = CLASS_SIZE_RANGES[difficulty]
    class_size = rng.randint(minimum_size, maximum_size)
    subject = rng.choice(SUBJECTS)

    risk_plans = _build_risk_plans(trap, class_size, rng)
    aliases = rng.sample(ALIAS_POOL, class_size)

    drafts: list[_StudentDraft] = []
    for index, (plan, alias) in enumerate(zip(risk_plans, aliases, strict=True), start=1):
        attendance_rate, scores, mean_score, trend_delta = _sample_student_metrics(rng, plan)
        drafts.append(
            _StudentDraft(
                student_id=f"STU-{index:03d}",
                alias=alias,
                attendance_rate=attendance_rate,
                recent_scores=scores,
                mean_score=mean_score,
                score_trend_delta=trend_delta,
            )
        )

    shared_low_skill = _assign_skills(trap, difficulty, drafts, subject, rng)

    students: list[StudentRecord] = []
    for draft in drafts:
        if not draft.skills:
            raise RuntimeError(f"Student {draft.student_id} has no assigned skills")
        risk_triggers = compute_risk_triggers(
            draft.mean_score,
            draft.score_trend_delta,
            draft.attendance_rate,
        )
        students.append(
            StudentRecord(
                student_id=draft.student_id,
                student_alias=draft.alias,
                attendance_rate=draft.attendance_rate,
                recent_scores=draft.recent_scores,
                mean_score=draft.mean_score,
                score_trend_delta=draft.score_trend_delta,
                is_at_risk=bool(risk_triggers),
                risk_triggers=risk_triggers,
                skills=draft.skills,
            )
        )

    class_mean_score = round(
        math.fsum(student.mean_score for student in students) / len(students),
        2,
    )
    at_risk_count = sum(1 for student in students if student.is_at_risk)
    classroom = ClassroomSnapshot(
        classroom_id=f"CLS-{case_index + 1:04d}",
        subject=subject,
        student_count=len(students),
        class_mean_score=class_mean_score,
        at_risk_count=at_risk_count,
        students=students,
    )

    teacher_query, ground_truth = _build_ground_truth(
        trap,
        classroom,
        shared_low_skill,
        rng,
    )
    return BenchmarkCase(
        case_id=f"EDUG-{case_index + 1:04d}",
        difficulty=difficulty,
        teacher_query=teacher_query,
        classroom=classroom,
        ground_truth=ground_truth,
    )


def generate_dataset(
    num_cases: int = DEFAULT_NUM_CASES,
    seed: int = DEFAULT_SEED,
) -> list[BenchmarkCase]:
    """Generate a deterministic, balanced EduGround-Bench dataset.

    Cases cycle through the five trap categories and three difficulty levels, so
    a 120-case dataset contains 24 cases per category and 40 per difficulty.
    """

    if num_cases < 1:
        raise ValueError("num_cases must be a positive integer")

    rng = random.Random(seed)
    cases: list[BenchmarkCase] = []
    for case_index in range(num_cases):
        trap = TRAP_CATEGORIES[case_index % len(TRAP_CATEGORIES)]
        difficulty = DIFFICULTIES[case_index % len(DIFFICULTIES)]
        cases.append(_generate_case(case_index, trap, difficulty, rng))
    return cases


def save_jsonl(cases: list[BenchmarkCase], path: Path) -> None:
    """Write benchmark cases as one compact JSON object per line."""

    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="\n") as handle:
        for case in cases:
            payload = case.model_dump(mode="json")
            line = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
            handle.write(f"{line}\n")


def load_jsonl(path: Path) -> list[BenchmarkCase]:
    """Load and validate benchmark cases from a JSON Lines file."""

    input_path = Path(path)
    cases: list[BenchmarkCase] = []
    with input_path.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                cases.append(BenchmarkCase.model_validate_json(line))
            except ValidationError as exc:
                raise ValueError(
                    f"Invalid benchmark case on line {line_number} of {input_path}"
                ) from exc
    return cases


def main(argv: Sequence[str] | None = None) -> None:
    """CLI entry point for ``python -m eduground.generator``."""

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--num-cases", type=int, default=DEFAULT_NUM_CASES)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT_PATH)
    args = parser.parse_args(argv)

    cases = generate_dataset(num_cases=args.num_cases, seed=args.seed)
    save_jsonl(cases, args.output)
    print(f"Generated {len(cases)} EduGround-Bench cases at {args.output}")


if __name__ == "__main__":
    main()
