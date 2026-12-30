"""Canonical, deterministic prompt rendering for EduGround-Bench cases."""

from __future__ import annotations

from typing import Literal

from .schemas import BenchmarkCase, ClassroomSnapshot, StudentRecord

PromptStyle = Literal["zero_shot", "grounded_checklist"]

_BASE_SYSTEM_PROMPT = (
    "You are a careful educational data analyst. Answer strictly from the provided classroom "
    "snapshot. Compute any requested class-wide or subgroup aggregates directly from the supplied "
    "records and the rules stated in the teacher's request, rounded to two decimal places; never "
    "invent, extrapolate, or fabricate numbers. Always identify each qualifying student by "
    "student_id (for example, STU-001). Mention only students who satisfy the criteria in the "
    "request, and do not list non-qualifying students anywhere in the response. Cite every "
    "requested metric explicitly and copy each requested detected misconception label verbatim. "
    "Return a clear Markdown response."
)

_GROUNDED_CHECKLIST_INSTRUCTIONS = (
    " Before writing the final answer, complete this grounded checklist step by step: (1) inspect "
    "every student record one by one and test it against every condition in the teacher's request; "
    "(2) assemble the complete list of qualifying students and confirm that no qualifying record "
    "was skipped; (3) recompute or verify every average, delta, percentage, count, and subgroup "
    "size directly from the source records; (4) confirm that each cited number appears in the "
    "snapshot or follows directly from the requested calculation; (5) confirm that non-qualifying "
    "students are not listed as members of the requested group; and (6) copy every misconception "
    "label exactly. Only after these checks, write the final response."
)

_RESPONSE_REQUIREMENTS = (
    "## Response Requirements\n"
    "- Use only the classroom snapshot and the teacher request above; compute requested averages "
    "and counts directly from the supplied records and do not invent data.\n"
    "- Refer to qualifying students by student_id (for example, STU-001).\n"
    "- Mention only students who meet the requested criteria; do not list non-qualifying "
    "students in calculations, notes, or the target group.\n"
    "- State every requested number and metric explicitly, rounded to at most two decimal places.\n"
    "- Copy requested detected misconception labels exactly, without paraphrasing.\n"
)


def _markdown_cell(value: str) -> str:
    """Escape pipes so a value cannot break a Markdown table row."""

    return value.replace("|", "\\|").replace("\n", " ")


def _format_recent_scores(student: StudentRecord) -> str:
    return "[" + ", ".join(f"{score:.1f}" for score in student.recent_scores) + "]"


def render_classroom_context(classroom: ClassroomSnapshot) -> str:
    """Render the observable classroom data as clean Markdown tables.

    The context intentionally exposes only observable records and dashboard
    values: classroom metadata, student attendance and scores, individual means
    and deltas, and skill mastery rows. Derived ground-truth fields such as
    ``is_at_risk``, ``risk_triggers``, ``at_risk_count``, and
    ``class_mean_score`` are never rendered, so the model must apply the rules
    and aggregate the data itself.
    """

    lines: list[str] = [
        "## Classroom Snapshot",
        "",
        f"- **Classroom ID:** {classroom.classroom_id}",
        f"- **Subject:** {classroom.subject}",
        f"- **Student count:** {classroom.student_count}",
        "",
        "### Student Records",
        "",
        "| Student ID | Student alias | Attendance rate | Recent scores (oldest to newest) | "
        "Mean score | Score trend delta |",
        "|---|---|---:|---|---:|---:|",
    ]

    for student in classroom.students:
        lines.append(
            "| "
            + " | ".join(
                [
                    _markdown_cell(student.student_id),
                    _markdown_cell(student.student_alias),
                    f"{student.attendance_rate:.2f}",
                    _format_recent_scores(student),
                    f"{student.mean_score:.2f}",
                    f"{student.score_trend_delta:+.2f}",
                ]
            )
            + " |"
        )

    lines.extend(
        [
            "",
            "### Student Skills",
            "",
            "| Student ID | Skill code | Skill name | Mastery score | Detected misconception |",
            "|---|---|---|---:|---|",
        ]
    )

    for student in classroom.students:
        for skill in student.skills:
            misconception = (
                _markdown_cell(skill.detected_misconception)
                if skill.detected_misconception is not None
                else "None recorded"
            )
            lines.append(
                "| "
                + " | ".join(
                    [
                        _markdown_cell(student.student_id),
                        _markdown_cell(skill.skill_code),
                        _markdown_cell(skill.skill_name),
                        f"{skill.mastery_score:.2f}",
                        misconception,
                    ]
                )
                + " |"
            )

    return "\n".join(lines)


def build_prompt(
    case: BenchmarkCase,
    style: PromptStyle = "zero_shot",
) -> dict[str, str]:
    """Build the canonical system and user prompts for one benchmark case."""

    if style not in ("zero_shot", "grounded_checklist"):
        raise ValueError(f"Unsupported prompt style: {style!r}")

    system_prompt = _BASE_SYSTEM_PROMPT
    if style == "grounded_checklist":
        system_prompt = f"{_BASE_SYSTEM_PROMPT}{_GROUNDED_CHECKLIST_INSTRUCTIONS}"
        response_requirements = (
            "## Response Requirements\n"
            "- Use only the classroom snapshot and the teacher request above; do not invent data.\n"
            "- Refer to students by student_id (for example, STU-001).\n"
            "- Mention only students who meet the requested criteria; do not include non-qualifying "
            "students in the target group.\n"
            "- State every requested number and metric explicitly, using the recorded precision.\n"
            "- Copy requested detected misconception labels exactly, without paraphrasing.\n"
            "- Work record by record: check every student against every rule, verify all "
            "calculations, and confirm that no qualifying student was omitted before finalizing.\n"
        )
    else:
        response_requirements = _RESPONSE_REQUIREMENTS

    user_prompt = (
        f"{render_classroom_context(case.classroom)}\n\n"
        f"## Teacher Request\n{case.teacher_query}\n\n"
        f"{response_requirements}"
    )
    return {"system": system_prompt, "user": user_prompt}
