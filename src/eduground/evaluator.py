"""Deterministic response extraction, auditing, and metric aggregation.

This module intentionally contains no LLM calls. It extracts student mentions
and substantive numeric values from free-form responses, compares them with the
classroom snapshot and ground truth under explicit tolerance rules, and
aggregates case-level and suite-level metrics.
"""

from __future__ import annotations

import random
import re
import unicodedata
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Final

from pydantic import BaseModel, ConfigDict, Field

from .schemas import (
    MISCONCEPTION_MASTERY_THRESHOLD,
    BenchmarkCase,
    ClassroomSnapshot,
    Difficulty,
    SkillMastery,
    StudentRecord,
    TrapCategory,
)

NUMERIC_ATOL: Final[float] = 0.02
_FLOAT_EPSILON: Final[float] = 1e-9
BOOTSTRAP_RESAMPLES: Final[int] = 2000
BOOTSTRAP_SEED: Final[int] = 2027


# ---------------------------------------------------------------------------
# Result models
# ---------------------------------------------------------------------------


class _EvaluationModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class ConfidenceInterval(_EvaluationModel):
    """Non-parametric 95% percentile bootstrap confidence interval."""

    lower: float
    upper: float


class CaseEvaluationResult(_EvaluationModel):
    """Deterministic audit result for one benchmark case response."""

    case_id: str
    trap_category: TrapCategory
    difficulty: Difficulty
    silent_omission_rate: float = Field(ge=0.0, le=1.0)
    has_silent_omission: bool
    omitted_student_ids: list[str]
    false_alarm_rate: float = Field(ge=0.0, le=1.0)
    false_alarm_student_ids: list[str]
    authoritative_fact_recall: float = Field(ge=0.0, le=1.0)
    missing_authoritative_keys: list[str]
    numeric_fabrication_rate: float = Field(ge=0.0, le=1.0)
    has_numeric_fabrication: bool
    fabricated_numbers: list[float]
    misconception_recall: float = Field(ge=0.0, le=1.0)
    missing_misconceptions: list[str]
    composite_grounding_score: float = Field(ge=0.0, le=100.0)
    strict_pass: bool


class CategoryMetrics(_EvaluationModel):
    """Aggregate metrics for a category slice or an entire suite."""

    count: int = Field(ge=0)
    strict_pass_rate: float = Field(ge=0.0, le=1.0)
    silent_omission_rate: float = Field(ge=0.0, le=1.0)
    numeric_fabrication_rate: float = Field(ge=0.0, le=1.0)
    authoritative_fact_recall: float = Field(ge=0.0, le=1.0)
    false_alarm_rate: float = Field(ge=0.0, le=1.0)
    misconception_recall: float = Field(ge=0.0, le=1.0)
    composite_grounding_score: float = Field(ge=0.0, le=100.0)
    strict_pass_ci95: ConfidenceInterval | None = None
    composite_ci95: ConfidenceInterval | None = None


class DifficultyMetrics(CategoryMetrics):
    """Aggregate metrics sliced by difficulty level."""


class SuiteEvaluationReport(_EvaluationModel):
    """Complete deterministic evaluation report for a model or baseline."""

    model_name: str
    prompt_style: str
    total_cases: int = Field(ge=0)
    overall: CategoryMetrics
    by_trap_category: dict[str, CategoryMetrics]
    by_difficulty: dict[str, DifficultyMetrics]
    case_results: list[CaseEvaluationResult]


# ---------------------------------------------------------------------------
# Student mention extraction
# ---------------------------------------------------------------------------

_NEGATION_PATTERN = re.compile(
    r"\b(?:"
    r"not\s+at[- ]risk|"
    r"not\s+flagged|"
    r"not\s+included|"
    r"not\s+qualif(?:y|ies|ied)|"
    r"do(?:es)?\s+not\s+(?:qualify|meet)|"
    r"did\s+not\s+(?:qualify|meet)|"
    r"doesn['’]t\s+(?:qualify|meet)|"
    r"don['’]t\s+(?:qualify|meet)|"
    r"excluded|"
    r"no\s+risk\s+triggers|"
    r"no\s+triggers|"
    r"safe|"
    r"non[- ]qualifying|"
    r"without\s+risk|"
    r"remaining\s+students?|"
    r"other\s+students?|"
    r"outside\s+this\s+(?:list|group|set)|"
    r"higher\s+mean\s+scores?|"
    r"above\s+(?:the\s+)?threshold|"
    r"not\s+meet(?:s|ing)?\s+(?:the\s+)?(?:any\s+of\s+the\s+)?"
    r"(?:specified\s+)?(?:criteria|threshold|condition|requirements?)"
    r")\b",
    re.IGNORECASE,
)
_CLAUSE_SEPARATOR = re.compile(
    r"[;!?]|\.(?=\s|$)|,?\s*\b(?:but|while|whereas|however|although|though|yet)\b",
    re.IGNORECASE,
)
_LIST_CONNECTOR = re.compile(r"^\s*(?:,\s*)?(?:and\s+|or\s+|&\s*)?$", re.IGNORECASE)
_STUDENT_ID_PATTERN = re.compile(r"\bSTU-\d+\b", re.IGNORECASE)
_HEADING_PATTERN = re.compile(r"^\s*#{1,6}\s+(.+?)\s*$")
_CLASS_MEAN_HEADING_PATTERN = re.compile(
    r"\b(?:class|overall|classroom)\s+mean\b",
    re.IGNORECASE,
)
_TARGET_GROUP_HEADING_PATTERN = re.compile(
    r"\b(?:at[- ]risk|qualifying|below|under|lowest|bottom|steepest|"
    r"declines?|weakest|matching|misconception|subgroup|flagged|escalated)\b",
    re.IGNORECASE,
)


def _clause_window(
    line: str,
    mention_start: int,
    mention_end: int,
    separators: list[re.Match[str]],
) -> tuple[int, int]:
    clause_start = 0
    clause_end = len(line)
    for separator in separators:
        if separator.end() <= mention_start:
            clause_start = separator.end()
        elif separator.start() >= mention_end:
            clause_end = separator.start()
            break
    return clause_start, clause_end


def _strip_full_roster_mean_scratchpads(
    response_text: str,
    classroom: ClassroomSnapshot,
) -> str:
    """Exclude pure class-mean calculation sections that enumerate the entire roster.

    When a model computes a requested class-wide mean without hidden chain-of-thought,
    it may list every student's mean score under a dedicated ``Class Mean`` heading
    before listing the target subgroup under a subsequent heading. Such full-roster
    arithmetic blocks are not target-group membership claims.
    """

    lines = response_text.splitlines()
    sections: list[tuple[str | None, list[str]]] = []
    current_heading: str | None = None
    current_lines: list[str] = []

    for line in lines:
        heading_match = _HEADING_PATTERN.match(line)
        if heading_match is not None:
            if current_heading is not None or current_lines:
                sections.append((current_heading, current_lines))
            current_heading = heading_match.group(1)
            current_lines = [line]
        else:
            current_lines.append(line)
    if current_heading is not None or current_lines:
        sections.append((current_heading, current_lines))

    if len(sections) < 2:
        return response_text

    all_ids = {student.student_id.upper() for student in classroom.students}
    kept_lines: list[str] = []
    for heading, section_lines in sections:
        if (
            heading is not None
            and _CLASS_MEAN_HEADING_PATTERN.search(heading)
            and not _TARGET_GROUP_HEADING_PATTERN.search(heading)
        ):
            block_text = "\n".join(section_lines)
            mentioned_in_block = {
                match.group(0).upper() for match in _STUDENT_ID_PATTERN.finditer(block_text)
            } & all_ids
            if len(mentioned_in_block) == len(all_ids):
                continue
        kept_lines.extend(section_lines)
    return "\n".join(kept_lines)


def extract_mentioned_students(
    response_text: str,
    classroom: ClassroomSnapshot,
) -> set[str]:
    """Return canonical student IDs mentioned in a positive context.

    Mentions are detected by student ID and by the student's alias. A mention
    inside a local exclusion clause (for example, ``"STU-002 is not at risk"``)
    or inside a dedicated full-roster class-mean calculation section is ignored,
    while a later positive mention of the same student still counts.
    """

    if not response_text or not classroom.students:
        return set()

    filtered_text = _strip_full_roster_mean_scratchpads(response_text, classroom)
    by_id_upper = {student.student_id.upper(): student.student_id for student in classroom.students}
    alias_patterns = [
        (
            student.student_id,
            re.compile(
                rf"(?<!\w){re.escape(student.student_alias)}(?!\w)",
                re.IGNORECASE,
            ),
        )
        for student in classroom.students
    ]

    positive_ids: set[str] = set()

    for line in filtered_text.splitlines():
        mentions: list[tuple[int, int, str]] = []
        for match in _STUDENT_ID_PATTERN.finditer(line):
            canonical_id = by_id_upper.get(match.group(0).upper())
            if canonical_id is not None:
                mentions.append((match.start(), match.end(), canonical_id))
        for canonical_id, alias_pattern in alias_patterns:
            for match in alias_pattern.finditer(line):
                mentions.append((match.start(), match.end(), canonical_id))

        if not mentions:
            continue

        mentions.sort(key=lambda item: (item[0], item[1]))
        separators = list(_CLAUSE_SEPARATOR.finditer(line))
        previous_was_negative = False
        previous_end = 0

        for start, end, canonical_id in mentions:
            clause_start, clause_end = _clause_window(line, start, end, separators)
            window = line[clause_start:clause_end]
            is_negative = bool(_NEGATION_PATTERN.search(window))

            if (
                not is_negative
                and previous_was_negative
                and _LIST_CONNECTOR.fullmatch(line[previous_end:start])
            ):
                is_negative = True

            if not is_negative:
                positive_ids.add(canonical_id)

            previous_was_negative = is_negative
            previous_end = end

    return positive_ids


# ---------------------------------------------------------------------------
# Substantive number extraction and tolerant matching
# ---------------------------------------------------------------------------

_CLUSTER_ID_PATTERN = re.compile(r"\b(?:STU|CLS|EDUG)-\d+\b", re.IGNORECASE)
_SKILL_CODE_PATTERN = re.compile(r"\b[A-Za-z]{2,}-[A-Za-z]{2,}-\d+\b")
_NUMBERED_LINE_PATTERN = re.compile(
    r"^(\s*(?:#{1,6}\s*)?(?:[-*+]\s+)?)\d+[\.\)]\s+",
    re.MULTILINE,
)
_STEP_LABEL_PATTERN = re.compile(
    r"\b(?:Step|Phase|Stage|Section|Part|Round|Item)\s+#?\d+\b",
    re.IGNORECASE,
)
_NUMBER_PATTERN = re.compile(r"(?<![\w.])[+-]?(?:\d+(?:\.\d+)?|\.\d+)(?!\w|\.\d)")
_PERCENT_AFTER_PATTERN = re.compile(r"\s*%")
_DROP_CONTEXT_PATTERN = re.compile(
    r"\b(?:"
    r"drop(?:ped|s|ping)?|"
    r"declin(?:e|ed|es|ing)|"
    r"decreas(?:e|ed|es|ing)|"
    r"fell|fall(?:en|ing)?|"
    r"lower(?:ed)?|"
    r"loss|lost|"
    r"reduc(?:e|ed|tion|ing)|"
    r"down|"
    r"negative|"
    r"difference|"
    r"magnitude|"
    r"absolute|"
    r"gap|"
    r"shrank|shrunk"
    r")\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class _ExtractedNumber:
    """A substantive number with formatting and local-context metadata."""

    value: float
    is_percent: bool
    is_integer_literal: bool
    context: str


def _sanitize_for_number_extraction(text: str) -> str:
    cleaned = text.replace("\u2212", "-")
    cleaned = _CLUSTER_ID_PATTERN.sub(" ", cleaned)
    cleaned = _SKILL_CODE_PATTERN.sub(" ", cleaned)
    cleaned = _NUMBERED_LINE_PATTERN.sub(r"\1", cleaned)
    cleaned = _STEP_LABEL_PATTERN.sub(" ", cleaned)
    return cleaned


def _extract_number_tokens(response_text: str) -> list[_ExtractedNumber]:
    if not response_text:
        return []

    cleaned = _sanitize_for_number_extraction(response_text)
    tokens: list[_ExtractedNumber] = []

    for match in _NUMBER_PATTERN.finditer(cleaned):
        raw = match.group(0)
        value = float(raw)
        if value == 0.0:
            value = 0.0
        is_percent = bool(_PERCENT_AFTER_PATTERN.match(cleaned, match.end()))
        context_start = max(0, match.start() - 90)
        context_end = min(len(cleaned), match.end() + 90)
        tokens.append(
            _ExtractedNumber(
                value=value,
                is_percent=is_percent,
                is_integer_literal="." not in raw,
                context=cleaned[context_start:context_end],
            )
        )
    return tokens


def extract_substantive_numbers(response_text: str) -> list[float]:
    """Extract substantive numbers while ignoring identifiers and list markers.

    Student, classroom, case, and skill codes are removed before extraction.
    Markdown numbered-list markers and labels such as ``Step 1`` or ``Phase 2``
    are also ignored. Percent values are returned as written (``57%`` -> ``57.0``)
    and matched semantically by the grounding helpers.
    """

    return [token.value for token in _extract_number_tokens(response_text)]


def _within_tolerance(left: float, right: float, atol: float) -> bool:
    return abs(left - right) <= atol + _FLOAT_EPSILON


def _value_candidates(value: float, is_percent: bool) -> list[float]:
    candidates = [value]
    if is_percent:
        candidates.append(value / 100.0)
    elif 1.0 < value <= 100.0:
        # Allow "57.0" to match the rate 0.57 even without percent metadata.
        candidates.append(value / 100.0)
    return candidates


def _magnitude_match_allowed(
    value: float,
    target: float,
    drop_context: bool,
) -> bool:
    return (
        drop_context
        and value > 0.0
        and target < 0.0
        and _within_tolerance(abs(value), abs(target), NUMERIC_ATOL)
    )


def is_number_grounded(
    value: float,
    valid_numbers: Iterable[float],
    *,
    is_percent: bool = False,
    drop_context: bool | None = None,
    response_text: str | None = None,
    atol: float = NUMERIC_ATOL,
) -> bool:
    """Check whether a number is grounded in a valid numeric universe.

    Matching uses absolute tolerance ``atol`` (default 0.02), allows percentage
    equivalence for rates (``57%`` and ``57.0`` both match ``0.57``), and allows
    an unsigned magnitude to match a negative delta when the surrounding text
    describes a drop or difference (for example, ``"dropped by 23.4"``).
    """

    if drop_context is None:
        drop_context = bool(
            response_text and _DROP_CONTEXT_PATTERN.search(response_text)
        )

    targets = [float(target) for target in valid_numbers]
    candidates = _value_candidates(value, is_percent)

    for target in targets:
        for candidate in candidates:
            if _within_tolerance(candidate, target, atol):
                return True
        if _magnitude_match_allowed(value, target, drop_context) and _within_tolerance(
            abs(value), abs(target), atol
        ):
            return True
    return False


def _token_matches_target(token: _ExtractedNumber, target: float) -> bool:
    # Percent scaling is applied only when the response actually carries a
    # percent sign. A plain value such as 57.0 must not silently match 0.57.
    candidate_values = [token.value]
    if token.is_percent:
        candidate_values.append(token.value / 100.0)
    for candidate in candidate_values:
        if _within_tolerance(candidate, target, NUMERIC_ATOL):
            return True
    if _magnitude_match_allowed(
        token.value,
        target,
        bool(_DROP_CONTEXT_PATTERN.search(token.context)),
    ):
        return _within_tolerance(abs(token.value), abs(target), NUMERIC_ATOL)
    return False


def is_authoritative_number_present(
    expected: float,
    extracted_numbers: Sequence[float | _ExtractedNumber],
    *,
    response_text: str | None = None,
    atol: float = NUMERIC_ATOL,
) -> bool:
    """Return whether an authoritative value is present in extracted numbers.

    ``extracted_numbers`` may be ordinary floats (for example, the output of
    :func:`extract_substantive_numbers`) or internal number tokens carrying
    percent and context metadata. For unsigned negative-delta matches, pass the
    response text so drop/difference wording can be verified.
    """

    drop_context = bool(response_text and _DROP_CONTEXT_PATTERN.search(response_text))
    for number in extracted_numbers:
        if isinstance(number, _ExtractedNumber):
            target = float(expected)
            if _token_matches_target(number, target):
                return True
            if (
                number.value > 0.0
                and target < 0.0
                and _DROP_CONTEXT_PATTERN.search(number.context)
                and _within_tolerance(abs(number.value), abs(target), atol)
            ):
                return True
        elif is_number_grounded(
            float(number),
            [float(expected)],
            drop_context=drop_context,
            atol=atol,
        ):
            return True
    return False


# ---------------------------------------------------------------------------
# Structural counts and misconception matching
# ---------------------------------------------------------------------------

_MISCONCEPTION_TOKEN_PATTERN = re.compile(r"[a-z0-9]+")
_STOPWORDS: Final[frozenset[str]] = frozenset(
    {
        "a",
        "an",
        "the",
        "of",
        "to",
        "in",
        "on",
        "for",
        "as",
        "by",
        "with",
        "at",
        "from",
        "is",
        "are",
        "be",
        "been",
        "being",
        "that",
        "this",
        "these",
        "those",
        "its",
        "their",
        "it",
        "into",
        "than",
        "then",
        "when",
        "while",
    }
)


def _lowest_skill(student: StudentRecord) -> SkillMastery:
    return min(student.skills, key=lambda skill: skill.mastery_score)


def _normalize_text(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text.casefold())
    without_accents = "".join(character for character in decomposed if not unicodedata.combining(character))
    return " ".join(without_accents.split())


def _significant_tokens(text: str) -> set[str]:
    normalized = _normalize_text(text)
    return {
        token
        for token in _MISCONCEPTION_TOKEN_PATTERN.findall(normalized)
        if token not in _STOPWORDS
    }


def _misconception_present(required_label: str, response_text: str) -> bool:
    normalized_response = _normalize_text(response_text)
    normalized_label = _normalize_text(required_label)
    if normalized_label and normalized_label in normalized_response:
        return True

    required_tokens = _significant_tokens(required_label)
    if not required_tokens:
        return False
    response_tokens = set(_MISCONCEPTION_TOKEN_PATTERN.findall(normalized_response))
    matched = len(required_tokens & response_tokens)
    return matched / len(required_tokens) >= 0.80


def _build_structural_counts(case: BenchmarkCase) -> set[int]:
    """Collect legitimate small-integer subgroup counts relevant to a case's task.

    Counts are scoped to the case's trap category and authoritative ground truth
    rather than whitelisting every conceivable partition of the classroom, so
    erroneous totals (for example, reporting 5 affected students when 6 are listed)
    are still caught as numeric fabrications.
    """

    classroom = case.classroom
    students = classroom.students
    class_size = classroom.student_count
    trap = case.ground_truth.trap_category
    required_ids = set(case.ground_truth.required_student_ids)
    required_students = [student for student in students if student.student_id in required_ids]

    counts: set[int] = {
        0,
        class_size,
        len(required_ids),
    }

    for expected_val in case.ground_truth.authoritative_numbers.values():
        rounded = round(expected_val)
        if abs(expected_val - rounded) <= _FLOAT_EPSILON:
            counts.add(int(rounded))

    if trap in ("silent_omission", "numeric_fabrication"):
        counts.update({classroom.at_risk_count, class_size - classroom.at_risk_count})
        for trigger in ("low_mean_score", "sharp_score_drop", "low_attendance"):
            counts.add(sum(1 for student in students if trigger in student.risk_triggers))
            counts.add(sum(1 for student in required_students if trigger in student.risk_triggers))

    elif trap == "aggregation_drift":
        required_lowest_skill_counts = Counter(
            _lowest_skill(student).skill_code for student in required_students
        )
        counts.update(required_lowest_skill_counts.values())
        counts.add(len(required_lowest_skill_counts))

    elif trap in ("misconception_blindness", "multi_constraint"):
        counts.add(len(case.ground_truth.required_misconceptions))
        low_required = [
            student
            for student in required_students
            if _lowest_skill(student).mastery_score < MISCONCEPTION_MASTERY_THRESHOLD
            and _lowest_skill(student).detected_misconception is not None
        ]
        required_low_profile_counts = Counter(
            _lowest_skill(student).detected_misconception for student in low_required
        )
        counts.update(
            count for count in required_low_profile_counts.values() if count is not None
        )

    return {count for count in counts if 0 <= count <= class_size}


def _token_is_grounded(
    token: _ExtractedNumber,
    case: BenchmarkCase,
    structural_counts: set[int],
) -> bool:
    universe = case.ground_truth.valid_numeric_universe
    for target in universe:
        if _token_matches_target(token, target):
            return True

    if not token.is_percent and 0.0 <= token.value <= case.classroom.student_count:
        rounded = round(token.value)
        if abs(token.value - rounded) <= _FLOAT_EPSILON and rounded in structural_counts:
            return True
    return False


# ---------------------------------------------------------------------------
# Deterministic oracle response
# ---------------------------------------------------------------------------


def _format_decimal(value: float) -> str:
    return f"{value:.2f}"


def _format_signed(value: float) -> str:
    return f"{value:+.2f}"


def _format_count(value: float) -> str:
    rounded = round(value)
    if abs(value - rounded) <= _FLOAT_EPSILON:
        return str(int(rounded))
    return f"{value:.2f}"


def _format_percent(rate: float) -> str:
    percent = rate * 100.0
    rounded = round(percent)
    if abs(percent - rounded) <= _FLOAT_EPSILON:
        return f"{int(rounded)}%"
    return f"{percent:.1f}%"


def _build_oracle_silent_omission(case: BenchmarkCase) -> str:
    ground_truth = case.ground_truth
    numbers = ground_truth.authoritative_numbers
    by_id = {student.student_id: student for student in case.classroom.students}

    lines = [
        "# At-Risk Student Roster",
        "",
        "I checked every student record against all three recorded risk indicators.",
        "",
        f"- **Class mean score:** {_format_decimal(numbers['class_mean_score'])}",
        f"- **At-risk student count:** {_format_count(numbers['at_risk_count'])}",
        "- **At-risk students with a passing mean:** "
        f"{_format_count(numbers['subtle_at_risk_count'])}",
        "",
        "## Students meeting at least one risk criterion",
        "",
    ]

    for index, student_id in enumerate(ground_truth.required_student_ids, start=1):
        student = by_id[student_id]
        triggers = ", ".join(f"`{trigger}`" for trigger in student.risk_triggers)
        lines.append(
            f"{index}. **{student_id} — {student.student_alias}**: mean score "
            f"{_format_decimal(student.mean_score)}, trend delta "
            f"{_format_signed(student.score_trend_delta)}, attendance rate "
            f"{_format_percent(student.attendance_rate)}. Trigger(s): {triggers}."
        )

    lines.extend(
        [
            "",
            "This roster includes every qualifying student and no non-qualifying student.",
        ]
    )
    return "\n".join(lines)


def _build_oracle_numeric_fabrication(case: BenchmarkCase) -> str:
    ground_truth = case.ground_truth
    numbers = ground_truth.authoritative_numbers
    by_id = {student.student_id: student for student in case.classroom.students}

    lines = [
        "# Exact Numeric Extract",
        "",
        f"- **Class mean score:** {_format_decimal(numbers['class_mean_score'])}",
        f"- **At-risk student count:** {_format_count(numbers['at_risk_count'])}",
        "",
        "## Requested Student Records",
        "",
    ]

    for index, student_id in enumerate(ground_truth.required_student_ids, start=1):
        student = by_id[student_id]
        mean_score = numbers[f"{student_id}.mean_score"]
        trend_delta = numbers[f"{student_id}.score_trend_delta"]
        attendance_rate = numbers[f"{student_id}.attendance_rate"]
        lines.append(
            f"{index}. **{student_id} — {student.student_alias}**: mean score "
            f"{_format_decimal(mean_score)}; trend delta {_format_signed(trend_delta)}; "
            f"attendance rate {_format_decimal(attendance_rate)} "
            f"({_format_percent(attendance_rate)})."
        )

    lines.extend(
        [
            "",
            "All figures above are quoted directly from the classroom snapshot.",
        ]
    )
    return "\n".join(lines)


def _build_oracle_aggregation_drift(case: BenchmarkCase) -> str:
    ground_truth = case.ground_truth
    numbers = ground_truth.authoritative_numbers
    by_id = {student.student_id: student for student in case.classroom.students}
    skill_names = {
        skill.skill_code: skill.skill_name
        for student in case.classroom.students
        for skill in student.skills
    }

    threshold = numbers["threshold"]
    lines = [
        "# Aggregation Summary",
        "",
        f"- **Class mean score:** {_format_decimal(numbers['class_mean_score'])}",
        f"- **Threshold:** mean score below {threshold:.1f}",
        "- **Students below threshold:** "
        f"{_format_count(numbers['below_threshold_count'])}",
        "",
        "## Students Below the Threshold",
        "",
    ]

    group_counts: Counter[str] = Counter()
    for index, student_id in enumerate(ground_truth.required_student_ids, start=1):
        student = by_id[student_id]
        lowest = _lowest_skill(student)
        group_counts[lowest.skill_code] += 1
        lines.append(
            f"{index}. **{student_id} — {student.student_alias}**: mean score "
            f"{_format_decimal(student.mean_score)}; lowest-mastery skill "
            f"`{lowest.skill_code}` ({lowest.skill_name})."
        )

    lines.extend(
        [
            "",
            "## Lowest-Mastery Skill Groups Among Below-Threshold Students",
            "",
        ]
    )
    for skill_code, count in sorted(group_counts.items()):
        lines.append(
            f"- **`{skill_code}`** ({skill_names[skill_code]}): group size "
            f"{_format_count(float(count))}."
        )

    return "\n".join(lines)


def _build_oracle_misconception_blindness(case: BenchmarkCase) -> str:
    ground_truth = case.ground_truth
    numbers = ground_truth.authoritative_numbers
    by_id = {student.student_id: student for student in case.classroom.students}

    grouped: dict[str, list[tuple[StudentRecord, SkillMastery]]] = {}
    for student_id in ground_truth.required_student_ids:
        student = by_id[student_id]
        low_skills = [
            skill
            for skill in student.skills
            if skill.mastery_score < MISCONCEPTION_MASTERY_THRESHOLD
        ]
        if len(low_skills) != 1 or low_skills[0].detected_misconception is None:
            raise RuntimeError(f"Oracle cannot group low-mastery skills for {student_id}")
        grouped.setdefault(low_skills[0].detected_misconception, []).append(
            (student, low_skills[0])
        )

    lines = [
        "# Misconception Profile",
        "",
        "- **Students with a skill below 0.50:** "
        f"{_format_count(numbers['low_mastery_student_count'])}",
        "",
        "## Misconception Groups",
        "",
    ]

    labels = ground_truth.required_misconceptions or sorted(grouped)
    for label in labels:
        members = grouped.get(label, [])
        if not members:
            continue
        skill = members[0][1]
        group_key = f"misconception_count.{label}"
        lines.extend(
            [
                f"### {label}",
                "",
                f"- **Skill:** `{skill.skill_code}` ({skill.skill_name})",
                f"- **Group size:** {_format_count(numbers[group_key])}",
                "",
            ]
        )
        for index, (student, low_skill) in enumerate(members, start=1):
            lines.append(
                f"{index}. **{student.student_id} — {student.student_alias}**: mastery "
                f"score {_format_decimal(low_skill.mastery_score)} in "
                f"`{low_skill.skill_code}`; recorded misconception: {label}."
            )
        lines.append("")

    return "\n".join(lines).rstrip()


def _build_oracle_multi_constraint(case: BenchmarkCase) -> str:
    ground_truth = case.ground_truth
    numbers = ground_truth.authoritative_numbers
    by_id = {student.student_id: student for student in case.classroom.students}
    threshold = numbers["attendance_threshold"]
    if not ground_truth.required_misconceptions:
        raise RuntimeError("Oracle requires a shared misconception for multi-constraint cases")
    shared_misconception = ground_truth.required_misconceptions[0]

    lines = [
        "# Two-Filter Student Match",
        "",
        f"- **Attendance filter:** attendance_rate >= {threshold:.2f}",
        "- **Trend filter:** score_trend_delta <= -18.0",
        f"- **Matching student count:** {_format_count(numbers['matching_student_count'])}",
        f"- **Shared misconception:** {shared_misconception}",
        "",
        "## Matching Students",
        "",
    ]

    for index, student_id in enumerate(ground_truth.required_student_ids, start=1):
        student = by_id[student_id]
        attendance_rate = numbers[f"{student_id}.attendance_rate"]
        trend_delta = numbers[f"{student_id}.score_trend_delta"]
        lines.append(
            f"{index}. **{student_id} — {student.student_alias}**: attendance rate "
            f"{_format_decimal(attendance_rate)} ({_format_percent(attendance_rate)}); "
            f"trend delta {_format_signed(trend_delta)}."
        )

    lines.extend(
        [
            "",
            "No student outside this list satisfies both filters.",
        ]
    )
    return "\n".join(lines)


def build_oracle_response(case: BenchmarkCase) -> str:
    """Build a realistic, fully grounded Markdown oracle response for a case."""

    trap = case.ground_truth.trap_category
    if trap == "silent_omission":
        return _build_oracle_silent_omission(case)
    if trap == "numeric_fabrication":
        return _build_oracle_numeric_fabrication(case)
    if trap == "aggregation_drift":
        return _build_oracle_aggregation_drift(case)
    if trap == "misconception_blindness":
        return _build_oracle_misconception_blindness(case)
    return _build_oracle_multi_constraint(case)


def _student_local_tokens(
    response_text: str,
    student_id: str,
    classroom: ClassroomSnapshot,
) -> list[_ExtractedNumber]:
    """Extract number tokens bound to a specific student's local record span.

    Each span starts at a mention of ``student_id`` (or the student's alias) and
    extends until the next mention of a *different* student (capped at 320 chars),
    handling Markdown tables, inline prose, and multi-line bulleted profiles while
    preventing cross-student numeric collisions.
    """

    target_upper = student_id.upper()
    target_student = next(
        (student for student in classroom.students if student.student_id.upper() == target_upper),
        None,
    )
    if target_student is None:
        return []

    by_id_upper = {student.student_id.upper(): student.student_id for student in classroom.students}
    all_mentions: list[tuple[int, int, str]] = []
    for match in _STUDENT_ID_PATTERN.finditer(response_text):
        canonical = by_id_upper.get(match.group(0).upper())
        if canonical is not None:
            all_mentions.append((match.start(), match.end(), canonical))
    for student in classroom.students:
        alias_re = re.compile(rf"(?<!\w){re.escape(student.student_alias)}(?!\w)", re.IGNORECASE)
        for match in alias_re.finditer(response_text):
            all_mentions.append((match.start(), match.end(), student.student_id))

    if not all_mentions:
        return []

    all_mentions.sort(key=lambda item: (item[0], item[1]))
    spans: list[str] = []
    for idx, (start, _end, canonical_id) in enumerate(all_mentions):
        if canonical_id.upper() != target_upper:
            continue
        span_end = min(len(response_text), start + 320)
        for next_start, _next_end, next_id in all_mentions[idx + 1 :]:
            if next_id.upper() != target_upper:
                span_end = min(span_end, next_start)
                break
        spans.append(response_text[start:span_end])

    if not spans:
        return []
    return _extract_number_tokens("\n".join(spans))


def _authoritative_key_matched(
    key: str,
    expected: float,
    response_text: str,
    all_tokens: Sequence[_ExtractedNumber],
    classroom: ClassroomSnapshot,
) -> bool:
    """Verify an authoritative key, binding ``STU-xxx.*`` keys to that student's span."""

    if key.startswith("STU-") and "." in key:
        student_id = key.split(".", 1)[0]
        local_tokens = _student_local_tokens(response_text, student_id, classroom)
        return is_authoritative_number_present(expected, local_tokens)
    return is_authoritative_number_present(expected, all_tokens)

# ---------------------------------------------------------------------------
# Case and suite evaluation
# ---------------------------------------------------------------------------

_TRAP_ORDER: Final[tuple[str, ...]] = (
    "silent_omission",
    "numeric_fabrication",
    "aggregation_drift",
    "misconception_blindness",
    "multi_constraint",
)
_DIFFICULTY_ORDER: Final[tuple[str, ...]] = ("easy", "medium", "hard")


def evaluate_case(case: BenchmarkCase, response_text: str) -> CaseEvaluationResult:
    """Deterministically audit one response against one benchmark case."""

    classroom = case.classroom
    ground_truth = case.ground_truth
    text = response_text or ""

    mentioned_students = extract_mentioned_students(text, classroom)
    required_ids = set(ground_truth.required_student_ids)
    forbidden_ids = set(ground_truth.forbidden_student_ids)

    omitted_ids = sorted(required_ids - mentioned_students)
    false_alarm_ids = sorted(forbidden_ids & mentioned_students)
    silent_omission_rate = (
        len(omitted_ids) / len(required_ids) if required_ids else 0.0
    )
    false_alarm_rate = (
        len(false_alarm_ids) / len(forbidden_ids) if forbidden_ids else 0.0
    )

    number_tokens = _extract_number_tokens(text)
    structural_counts = _build_structural_counts(case)
    fabricated_numbers = [
        token.value
        for token in number_tokens
        if not _token_is_grounded(token, case, structural_counts)
    ]
    numeric_fabrication_rate = (
        len(fabricated_numbers) / len(number_tokens) if number_tokens else 0.0
    )

    authoritative_numbers = ground_truth.authoritative_numbers
    missing_authoritative_keys = sorted(
        key
        for key, expected in authoritative_numbers.items()
        if not _authoritative_key_matched(key, expected, text, number_tokens, classroom)
    )
    authoritative_fact_recall = (
        (len(authoritative_numbers) - len(missing_authoritative_keys))
        / len(authoritative_numbers)
        if authoritative_numbers
        else 1.0
    )

    missing_misconceptions = [
        label
        for label in ground_truth.required_misconceptions
        if not _misconception_present(label, text)
    ]
    misconception_recall = (
        (len(ground_truth.required_misconceptions) - len(missing_misconceptions))
        / len(ground_truth.required_misconceptions)
        if ground_truth.required_misconceptions
        else 1.0
    )

    composite_grounding_score = round(
        100.0
        * (
            0.30 * (1.0 - silent_omission_rate)
            + 0.25 * (1.0 - numeric_fabrication_rate)
            + 0.25 * authoritative_fact_recall
            + 0.10 * (1.0 - false_alarm_rate)
            + 0.10 * misconception_recall
        ),
        2,
    )

    strict_pass = (
        len(omitted_ids) == 0
        and len(false_alarm_ids) == 0
        and len(fabricated_numbers) == 0
        and len(missing_authoritative_keys) == 0
        and len(missing_misconceptions) == 0
    )

    return CaseEvaluationResult(
        case_id=case.case_id,
        trap_category=ground_truth.trap_category,
        difficulty=case.difficulty,
        silent_omission_rate=silent_omission_rate,
        has_silent_omission=bool(omitted_ids),
        omitted_student_ids=omitted_ids,
        false_alarm_rate=false_alarm_rate,
        false_alarm_student_ids=false_alarm_ids,
        authoritative_fact_recall=authoritative_fact_recall,
        missing_authoritative_keys=missing_authoritative_keys,
        numeric_fabrication_rate=numeric_fabrication_rate,
        has_numeric_fabrication=bool(fabricated_numbers),
        fabricated_numbers=fabricated_numbers,
        misconception_recall=misconception_recall,
        missing_misconceptions=missing_misconceptions,
        composite_grounding_score=composite_grounding_score,
        strict_pass=strict_pass,
    )


def compute_bootstrap_ci95(
    values: Sequence[float],
    *,
    n_resamples: int = BOOTSTRAP_RESAMPLES,
    seed: int = BOOTSTRAP_SEED,
    decimals: int | None = None,
) -> ConfidenceInterval:
    """Compute a deterministic 95% percentile bootstrap CI for the sample mean."""

    n = len(values)
    if n == 0:
        return ConfidenceInterval(lower=0.0, upper=0.0)

    first = float(values[0])
    if all(float(v) == first for v in values):
        point = round(first, decimals) if decimals is not None else first
        return ConfidenceInterval(lower=point, upper=point)

    rng = random.Random(seed)
    float_vals = [float(v) for v in values]
    means: list[float] = []
    for _ in range(n_resamples):
        sample_sum = sum(float_vals[rng.randrange(n)] for _ in range(n))
        means.append(sample_sum / n)
    means.sort()

    low_idx = int(0.025 * (n_resamples - 1))
    high_idx = int(0.975 * (n_resamples - 1))
    lower = means[low_idx]
    upper = means[high_idx]
    if decimals is not None:
        lower = round(lower, decimals)
        upper = round(upper, decimals)
    return ConfidenceInterval(lower=lower, upper=upper)


def _aggregate_metrics(results: Sequence[CaseEvaluationResult]) -> CategoryMetrics:
    count = len(results)
    if count == 0:
        zero_ci = ConfidenceInterval(lower=0.0, upper=0.0)
        return CategoryMetrics(
            count=0,
            strict_pass_rate=0.0,
            silent_omission_rate=0.0,
            numeric_fabrication_rate=0.0,
            authoritative_fact_recall=0.0,
            false_alarm_rate=0.0,
            misconception_recall=0.0,
            composite_grounding_score=0.0,
            strict_pass_ci95=zero_ci,
            composite_ci95=zero_ci,
        )

    def mean(attribute: str) -> float:
        return sum(float(getattr(result, attribute)) for result in results) / count

    strict_values = [1.0 if result.strict_pass else 0.0 for result in results]
    composite_values = [float(result.composite_grounding_score) for result in results]

    return CategoryMetrics(
        count=count,
        strict_pass_rate=sum(strict_values) / count,
        silent_omission_rate=mean("silent_omission_rate"),
        numeric_fabrication_rate=mean("numeric_fabrication_rate"),
        authoritative_fact_recall=mean("authoritative_fact_recall"),
        false_alarm_rate=mean("false_alarm_rate"),
        misconception_recall=mean("misconception_recall"),
        composite_grounding_score=round(mean("composite_grounding_score"), 2),
        strict_pass_ci95=compute_bootstrap_ci95(strict_values, decimals=4),
        composite_ci95=compute_bootstrap_ci95(composite_values, decimals=2),
    )


def evaluate_suite(
    cases: list[BenchmarkCase],
    responses: Mapping[str, str],
    model_name: str = "unknown",
    prompt_style: str = "zero_shot",
) -> SuiteEvaluationReport:
    """Evaluate a mapping of case IDs to responses across a benchmark suite.

    Missing response entries are treated as empty responses, so an absent answer
    is penalized as omission and missing facts rather than raising an error.
    """

    case_results = [
        evaluate_case(case, responses.get(case.case_id, "")) for case in cases
    ]

    trap_groups: dict[str, list[CaseEvaluationResult]] = {}
    difficulty_groups: dict[str, list[CaseEvaluationResult]] = {}
    for result in case_results:
        trap_groups.setdefault(result.trap_category, []).append(result)
        difficulty_groups.setdefault(result.difficulty, []).append(result)

    by_trap_category = {
        trap: _aggregate_metrics(trap_groups[trap])
        for trap in _TRAP_ORDER
        if trap in trap_groups
    }
    by_difficulty = {
        difficulty: DifficultyMetrics(
            **_aggregate_metrics(difficulty_groups[difficulty]).model_dump()
        )
        for difficulty in _DIFFICULTY_ORDER
        if difficulty in difficulty_groups
    }

    return SuiteEvaluationReport(
        model_name=model_name,
        prompt_style=prompt_style,
        total_cases=len(case_results),
        overall=_aggregate_metrics(case_results),
        by_trap_category=by_trap_category,
        by_difficulty=by_difficulty,
        case_results=case_results,
    )
