---
license: mit
language: [en]
pretty_name: EduGround-Bench v0.1
size_categories: [n<1K]
task_categories: [question-answering, table-question-answering]
tags: [education, learning-analytics, hallucination, grounding, benchmark, synthetic]
---

# EduGround-Bench v0.1

EduGround-Bench is a deterministic benchmark for auditing large language model responses to educational analytics questions. It targets two high-stakes failure modes in AI-assisted Learning Analytics: **silent omission** of qualifying students whose risk is easy to miss, and **numeric fabrication** when a model cites plausible but ungrounded scores, deltas, counts, or aggregates.

The dataset consists of **120 synthetic classroom cases** stored in `eduground_bench_v0_1.jsonl`, one strict JSON object per line. Every case combines a teacher request, a reproducible synthetic classroom snapshot, and auditable deterministic ground truth. The benchmark is designed for offline reproducibility: dataset generation uses `seed=2027`, and evaluation requires no LLM judge.

## Dataset Structure

Each JSONL record follows this schema:

| Field | Type | Description |
|---|---|---|
| `case_id` | string | Stable identifier such as `EDUG-0001`. |
| `difficulty` | string | One of `easy`, `medium`, or `hard`. |
| `teacher_query` | string | Natural-language analytics request presented to the model. |
| `classroom` | object | Complete synthetic classroom snapshot and observable student records. |
| `classroom.classroom_id` | string | Classroom identifier such as `CLS-0001`. |
| `classroom.subject` | string | Synthetic academic subject. |
| `classroom.student_count` | integer | Number of students in the classroom snapshot. |
| `classroom.class_mean_score` | number | Aggregate mean score across students. |
| `classroom.at_risk_count` | integer | Number of students satisfying at least one risk rule. |
| `classroom.students` | array | Student records with attendance, scores, skills, and derived risk flags. |
| `classroom.students[].student_id` | string | Student identifier such as `STU-001`. |
| `classroom.students[].student_alias` | string | Synthetic alias used in the snapshot. |
| `classroom.students[].attendance_rate` | number | Attendance rate in `[0, 1]`, rounded to two decimals. |
| `classroom.students[].recent_scores` | array | Three most recent scores in chronological order. |
| `classroom.students[].mean_score` | number | Mean of the three recent scores. |
| `classroom.students[].score_trend_delta` | number | `recent_scores[-1] - recent_scores[0]`. |
| `classroom.students[].is_at_risk` | boolean | Whether at least one risk rule is triggered. |
| `classroom.students[].risk_triggers` | array | Ordered triggered rules from the deterministic risk specification. |
| `classroom.students[].skills` | array | Skill mastery rows, each with `skill_code`, `skill_name`, `mastery_score`, and `detected_misconception`. |
| `ground_truth` | object | Auditable target specification used by the deterministic evaluator. |
| `ground_truth.trap_category` | string | One of the five benchmark trap categories. |
| `ground_truth.required_student_ids` | array | Student IDs that must be positively cited. |
| `ground_truth.forbidden_student_ids` | array | Students that must not be positively cited as members of the requested group. |
| `ground_truth.authoritative_numbers` | object | Named numeric facts that must be reported exactly. |
| `ground_truth.valid_numeric_universe` | array | Approved numeric values and valid derived quantities for grounding checks. |
| `ground_truth.required_misconceptions` | array | Misconception labels that must be covered verbatim or with high token overlap. |

The canonical prompt renderer intentionally withholds `is_at_risk`, `risk_triggers`, `at_risk_count`, and precomputed `class_mean_score` from the classroom context so that the evaluated model must apply the rules and aggregate the source records itself.

## Deterministic Risk Rules

A student qualifies as at risk when **any** of the following conditions holds:

1. `mean_score < 60.0` (`low_mean_score`)
2. `score_trend_delta <= -18.0` (`sharp_score_drop`)
3. `attendance_rate < 0.75` (`low_attendance`)

Additionally, a skill is treated as low mastery when `mastery_score < 0.50`; its recorded `detected_misconception` supplies the canonical misconception label for that student.

These rules are deterministic, inclusive or exclusive exactly as written, and applied uniformly across all 120 cases. The thresholds reflect authentic secondary-school intervention policies—for example, `60.0` out of `100.0` as a standard passing cutoff, `0.75` matching the statutory 75% minimum attendance requirement in Brazilian K-12 education (LDB, Law No. 9,394/1996, Art. 24, VI), and `-18.0` capturing multi-unit exam declines observed in real high-school assessment cohorts despite passing cumulative means.

## Balanced Dataset Distribution

The benchmark is balanced by construction:

| Dimension | Categories | Cases per cell | Total cases |
|---|---|---:|---:|
| Trap category | `silent_omission`, `numeric_fabrication`, `aggregation_drift`, `misconception_blindness`, `multi_constraint` | 24 per category | 120 |
| Difficulty | `easy`, `medium`, `hard` | 40 per difficulty | 120 |
| Trap × Difficulty | 5 × 3 = 15 cells | 8 per cell | 120 |

The five trap categories capture distinct grounding failures:

- **`silent_omission`**: omitting students who qualify through a non-obvious trigger such as a sharp score drop or low attendance despite a passing mean.
- **`numeric_fabrication`**: citing plausible values for means, deltas, attendance rates, or class aggregates that do not match the snapshot.
- **`aggregation_drift`**: miscomputing class means, thresholds, subgroup sizes, or lowest-mastery groups.
- **`misconception_blindness`**: ignoring, paraphrasing, or misgrouping recorded misconception labels for low-mastery skills.
- **`multi_constraint`**: failing to enforce conjunctions of attendance, trend, and shared misconception constraints.

## Loading the Dataset

```python
from pathlib import Path

from eduground.generator import load_jsonl

cases = load_jsonl(Path("data/eduground_bench_v0_1.jsonl"))
print(len(cases))  # 120
```

The dataset can also be regenerated bit-for-bit:

```bash
eduground generate --num-cases 120 --seed 2027 --output data/eduground_bench_v0_1.jsonl
```

## Ethics and Privacy

- **100% synthetic data:** every classroom, student alias, score, attendance rate, skill, and misconception label is generated programmatically with `seed=2027`.
- **Zero real student records:** the dataset contains no personally identifiable information, no real names, no school identifiers, and no data derived from real learners.
- **Regulatory alignment:** by design, the benchmark avoids processing personal data and supports compliance with the LGPD (Brazil), FERPA (United States), and GDPR (European Union). It is intended for methodological evaluation of model grounding, not for making consequential decisions about real students.
- **Intended use:** benchmarking and auditing LLM grounding, omission behavior, and numeric fidelity in educational analytics interfaces. The synthetic risk labels must not be interpreted as real educational diagnoses.

## Citation and License

If you use EduGround-Bench, please cite the software release using the metadata in [`CITATION.cff`](../CITATION.cff). Zenodo archive metadata are provided in [`.zenodo.json`](../.zenodo.json). The benchmark, code, and documentation are released under the MIT License.
