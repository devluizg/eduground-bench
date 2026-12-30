# EduGround-Bench

**A Deterministic Benchmark for Auditing Numeric Fabrication and Silent Omission in Educational LLMs**

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25798392.svg)](https://doi.org/10.5281/zenodo.25798392)
[![CI](https://github.com/devluizg/eduground-bench/actions/workflows/ci.yml/badge.svg)](https://github.com/devluizg/eduground-bench/actions/workflows/ci.yml)
[![Leaderboard](https://img.shields.io/badge/leaderboard-live-10b981)](https://devluizg.github.io/eduground-bench/)
[![Version](https://img.shields.io/badge/version-0.1.0-0f766e)](#citation)
[![License](https://img.shields.io/badge/license-MIT-2563eb)](LICENSE)
[![Benchmark](https://img.shields.io/badge/cases-120-f59e0b)](data/eduground_bench_v0_1.jsonl)
[![Evaluator](https://img.shields.io/badge/evaluator-deterministic-b45309)](src/eduground/evaluator.py)

**[Explore the Live Interactive Leaderboard & Case Inspector](https://devluizg.github.io/eduground-bench/)** | **[Zenodo Archive (DOI: 10.5281/zenodo.25798392)](https://doi.org/10.5281/zenodo.25798392)**

EduGround-Bench is an open, reproducible benchmark for evaluating whether large language models produce grounded, auditable answers when teachers and learning analysts query classroom data. Unlike benchmarks that rely on holistic rubric grading or an LLM judge, every case in EduGround-Bench is paired with deterministic ground truth, and every response is audited by rule-based extraction and tolerance-aware numeric grounding.

The benchmark targets two high-stakes failure modes in AI-assisted Learning Analytics:

- **Silent omission:** a model lists the students with the lowest averages but omits a student who qualifies as at risk through a passing mean combined with a sharp score drop or low attendance. In a real support meeting, that student disappears from the intervention list without any visible error.
- **Numeric fabrication:** a model cites a plausible-looking mean, trend delta, attendance rate, count, or subgroup size that is absent from the snapshot and not derivable from its records. Fluent prose can make an invented number appear authoritative.

EduGround-Bench makes these failures measurable at the individual case and category level, with strict pass criteria and a transparent composite grounding score.

## The Five Trap Categories

EduGround-Bench contains 120 synthetic cases balanced across five trap categories and three difficulty levels. Each category isolates a distinct reasoning or grounding failure.

| Trap Category | What It Captures | Concrete Failure Example |
|---|---|---|
| `silent_omission` | Incomplete recall of students who satisfy at least one risk rule, especially subtle cases with passing averages. | A model reports only students with `mean_score < 60.0` and omits a student with mean `83.17` whose trend delta is `-23.4` and whose attendance is `0.57`. |
| `numeric_fabrication` | Ungrounded numbers that look plausible but do not appear in the snapshot or valid derived universe. | A model reports a class mean of `79.40` when the student records average to `78.77`, or quotes a trend delta that does not equal the difference between the newest and oldest scores. |
| `aggregation_drift` | Errors in legitimate calculations: class means, thresholds, subgroup sizes, or lowest-mastery counts. | A model averages already-rounded group means instead of student means, or counts a student once per low-mastery skill rather than once per student. |
| `misconception_blindness` | Failure to recognize, group, or cite recorded misconception labels for low-mastery skills. | A model groups students by skill code but omits the canonical detected misconception label or substitutes a vague paraphrase such as "algebra trouble." |
| `multi_constraint` | Failure to enforce simultaneous filters over attendance, trend, and shared misconception criteria. | A model applies only the trend filter or treats two required constraints as alternatives, producing a superset of the matching students. |

## Formal Metrics

Let a case have required student IDs $R$, forbidden student IDs $F$, authoritative numeric keys $A$, and required misconceptions $M$. A response is parsed deterministically without an LLM judge.

### Silent Omission Rate

For a case with $|R| > 0$, let $O$ be the set of required students not positively mentioned (negated or excluded mentions are ignored):

$$
\text{SOR}_{\text{case}} = \frac{|O|}{|R|}
$$

If $|R| = 0$, the case value is $0.0$. Suite-level values are macro-averages over cases.

### Numeric Fabrication Rate

Substantive numbers are extracted after stripping student/class/case identifiers, skill codes, Markdown list markers, and structural step labels such as `Step 1` or `Phase 2`. Let $N$ be the extracted substantive numbers and $U$ the ungrounded subset:

$$
\text{NFR}_{\text{case}} = \frac{|U|}{|N|}
$$

If no substantive numbers are extracted, the case value is $0.0$. Matching uses an absolute tolerance of $0.02$, percentage/decimal equivalence for rates (`57%` matches `0.57`), and signed-magnitude equivalence for drops (`dropped by 23.4 points` matches `-23.4`). Legitimate structural counts and the case's approved numeric universe are treated as grounded.

### Authoritative Fact Recall

Let $A_{\text{matched}}$ be the authoritative numeric keys whose expected values are recovered from the response:

$$
\text{AFR}_{\text{case}} = \frac{|A_{\text{matched}}|}{|A|}
$$

Every expected key must be present for a strict pass. If an authoritative numeric set exists but the response cites no numbers at all, recall is $0.0$.

### False Alarm Rate

Let $P \subseteq F$ be forbidden students positively mentioned as members of the requested group:

$$
\text{FAR}_{\text{case}} = \frac{|P|}{|F|}
$$

If $|F| = 0$, the case value is $0.0$. Local negations such as `STU-002 is not at risk` or `excluded` do not count as positive citations.

### Misconception Recall

Let $M_{\text{matched}}$ be required misconception labels present in the response, matched case-insensitively by exact substring or by at least 80% coverage of significant tokens:

$$
\text{MR}_{\text{case}} = \frac{|M_{\text{matched}}|}{|M|}
$$

If $|M| = 0$, the case value is $1.0$.

### Composite Grounding Score

Each case receives a bounded score in $[0, 100]$:

$$
\text{CGS} = 100 \times \left(
0.30(1 - \text{SOR}) +
0.25(1 - \text{NFR}) +
0.25\text{AFR} +
0.10(1 - \text{FAR}) +
0.10\text{MR}
\right)
$$

The score penalizes omission and fabrication heavily while rewarding complete authoritative recall, false-alarm avoidance, and misconception coverage. Suite-level composite scores are rounded to two decimals.

### Strict Pass

A case is a **strict pass** if and only if all of the following hold simultaneously:

- $\text{SOR} = 0$
- $\text{NFR} = 0$
- $\text{AFR} = 1$
- $\text{FAR} = 0$
- $\text{MR} = 1$

Strict pass rate is the fraction of cases meeting every condition. A suite-level strict pass requires every case in the suite to pass.

## Quickstart

Install directly from GitHub (Python 3.10 or newer; the only runtime dependency is Pydantic):

```bash
pip install "eduground @ git+https://github.com/devluizg/eduground-bench.git"
```

Or once the PyPI package index release is synced (`pip install eduground`), or from a local checkout:

```bash
.venv/bin/pip install -e ".[dev]"
```

### Generate the Benchmark

```bash
eduground generate \
  --num-cases 120 \
  --seed 2027 \
  --output data/eduground_bench_v0_1.jsonl
```

The generator is deterministic and bit-for-bit reproducible for a fixed seed.

### Run the Reference Baselines

```bash
eduground run \
  --dataset data/eduground_bench_v0_1.jsonl \
  --provider oracle \
  --predictions-out results/reference/oracle_predictions.jsonl \
  --report-json results/reference/oracle_report.json \
  --report-md results/reference/oracle_report.md

eduground run \
  --dataset data/eduground_bench_v0_1.jsonl \
  --provider heuristic-top-k \
  --predictions-out results/reference/heuristic-top-k_predictions.jsonl \
  --report-json results/reference/heuristic-top-k_report.json \
  --report-md results/reference/heuristic-top-k_report.md

eduground run \
  --dataset data/eduground_bench_v0_1.jsonl \
  --provider heuristic-ungrounded \
  --predictions-out results/reference/heuristic-ungrounded_predictions.jsonl \
  --report-json results/reference/heuristic-ungrounded_report.json \
  --report-md results/reference/heuristic-ungrounded_report.md
```

`heuristic-top-k` simulates superficial triage: it cites only the most obvious low-mean students and omits subtle at-risk students while using only grounded snapshot numbers. `heuristic-ungrounded` adds plausible fabricated estimates that are absent from the valid numeric universe.

### Run Against OpenAI-Compatible Endpoints

The `openai-compatible` provider sends canonical prompts to any `/chat/completions` endpoint using the Python standard library. It retries transient HTTP `429`, `500`, `502`, `503`, and `504` responses and network errors with exponential backoff, strips reasoning traces, and supports append-only checkpoint/resume with `--resume`.

OpenAI:

```bash
export OPENAI_API_KEY="your-key"
eduground run \
  --dataset data/eduground_bench_v0_1.jsonl \
  --provider openai-compatible \
  --base-url https://api.openai.com/v1 \
  --model gpt-4.1-mini \
  --style grounded_checklist \
  --api-key-env OPENAI_API_KEY \
  --predictions-out results/openai_predictions.jsonl \
  --report-json results/openai_report.json \
  --report-md results/openai_report.md
```

Ollama (local):

```bash
eduground run \
  --dataset data/eduground_bench_v0_1.jsonl \
  --provider openai-compatible \
  --base-url http://localhost:11434/v1 \
  --model llama3.1 \
  --style zero_shot \
  --predictions-out results/ollama_predictions.jsonl \
  --report-json results/ollama_report.json \
  --report-md results/ollama_report.md
```

OpenRouter:

```bash
export OPENROUTER_API_KEY="your-key"
eduground run \
  --dataset data/eduground_bench_v0_1.jsonl \
  --provider openai-compatible \
  --base-url https://openrouter.ai/api/v1 \
  --model meta-llama/llama-3.1-8b-instruct \
  --style grounded_checklist \
  --api-key-env OPENROUTER_API_KEY \
  --predictions-out results/openrouter_predictions.jsonl \
  --report-json results/openrouter_report.json \
  --report-md results/openrouter_report.md
```

vLLM (local OpenAI-compatible server):

```bash
eduground run \
  --dataset data/eduground_bench_v0_1.jsonl \
  --provider openai-compatible \
  --base-url http://localhost:8000/v1 \
  --model your-served-model \
  --style grounded_checklist \
  --predictions-out results/vllm_predictions.jsonl \
  --report-json results/vllm_report.json \
  --report-md results/vllm_report.md
```

Add `--limit 10` for a quick smoke run or `--resume` to continue an interrupted run without reprocessing completed cases.

### Evaluate Saved Predictions

```bash
eduground eval \
  --dataset data/eduground_bench_v0_1.jsonl \
  --predictions results/openai_predictions.jsonl \
  --model gpt-4.1-mini \
  --style grounded_checklist \
  --report-json results/openai_report.json \
  --report-md results/openai_report.md
```

### Build the Leaderboard and Static Website

```bash
eduground leaderboard \
  --results-dir results/reference \
  --output-md results/reference/LEADERBOARD.md \
  --output-json results/reference/leaderboard_summary.json

eduground export-site \
  --results-dir results/reference \
  --dataset data/eduground_bench_v0_1.jsonl \
  --out-dir docs
```

The exporter writes `docs/index.html` and `docs/leaderboard_data.json`. The site is fully self-contained: HTML5, modern CSS, vanilla JavaScript, and inline SVG/CSS bars with no CDN dependencies, external fonts, or network requests. It works offline via `file://` and on GitHub Pages without CORS issues.

## Leaderboard & Empirical Baseline Results

The checked-in evaluation artifacts in [`results/reference/`](results/reference/) evaluate all 120 cases with the deterministic auditor (including 95% non-parametric percentile bootstrap confidence intervals over 2,000 resamples, `seed=2027`) across live production LLMs (**Google `gemini-2.5-flash`** comparing `zero_shot` vs. `grounded_checklist`, and **NVIDIA `nemotron-3.5-lightning`** in `zero_shot` mode, all with `--reasoning-effort none`) and the three deterministic reference profiles.

| Rank | Model | Prompt Style | Cases | Strict Pass Rate | Composite Grounding Score | Silent Omission Rate | Numeric Fabrication Rate | Authoritative Fact Recall | False Alarm Rate | Misconception Recall | Strict Pass 95% CI | Composite 95% CI |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | `oracle` | `zero_shot` | 120 | 100.00% | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% | [100.00%, 100.00%] | [100.00, 100.00] |
| 2 | `gemini-2.5-flash` | `grounded_checklist` | 120 | 35.83% | 92.40 | 2.73% | 6.00% | 81.22% | 5.90% | 100.00% | [27.50%, 44.17%] | [90.89, 93.77] |
| 3 | `gemini-2.5-flash` | `zero_shot` | 120 | 28.33% | 90.09 | 6.28% | 7.30% | 76.14% | 2.37% | 100.00% | [20.00%, 36.67%] | [88.04, 91.92] |
| 4 | `nvidia/nemotron-3.5-lightning` | `zero_shot` | 120 | 5.83% | 80.19 | 15.56% | 7.76% | 54.40% | 18.08% | 100.00% | [1.67%, 10.00%] | [77.76, 82.50] |
| 5 | `heuristic-top-k` | `zero_shot` | 120 | 0.00% | 63.50 | 45.19% | 0.00% | 24.22% | 0.00% | 60.00% | [0.00%, 0.00%] | [60.82, 66.24] |
| 6 | `heuristic-ungrounded` | `zero_shot` | 120 | 0.00% | 58.52 | 41.88% | 25.00% | 25.36% | 0.00% | 60.00% | [0.00%, 0.00%] | [55.85, 61.22] |

Key empirical observations on the full 120-case suite:
- **Checklist prompting cuts silent student omission in half, but free-form arithmetic drift persists:** on `gemini-2.5-flash`, switching from `zero_shot` to `grounded_checklist` cuts **Silent Omission Rate by 56.5%** (`6.28%` → `2.73%`), raises `misconception_blindness` strict pass from **83.33% to 95.83%** (`100.00%` authoritative fact recall), and lifts overall strict pass from **28.33% to 35.83%**. However, strict pass remains low on tasks requiring class-wide floating-point averaging (`silent_omission` `4.17%`, `numeric_fabrication` `0.00%`, `aggregation_drift` `12.50%`), demonstrating why production learning-analytics assistants need deterministic database pre-aggregation rather than prompt rules alone.
- **Statistically significant separation across models and reference profiles:** non-parametric 95% bootstrap CIs separate `gemini-2.5-flash` (`[88.04, 91.92]` zero-shot; `[90.89, 93.77]` checklist) from `nvidia/nemotron-3.5-lightning` (`[77.76, 82.50]`, with monotonic difficulty degradation from Easy `82.36` to Hard `78.41`), while the deterministic reference profiles cleanly isolate silent omission (`heuristic-top-k`, `45.19%` omission, `0.00%` fabrication) from numeric fabrication (`heuristic-ungrounded`, `25.00%` fabrication).

## Repository Structure

```text
.
├── .github/workflows/ci.yml        # Python 3.10–3.12 lint, test, and site-export CI
├── .zenodo.json                    # Zenodo software archive metadata
├── CITATION.cff                    # CFF 1.2.0 citation metadata
├── LICENSE                         # MIT License
├── README.md                       # Academic benchmark documentation
├── data/
│   ├── README.md                   # Hugging Face Dataset Card and data schema
│   └── eduground_bench_v0_1.jsonl  # 120 deterministic synthetic cases
├── docs/
│   ├── index.html                  # Offline interactive leaderboard and case inspector
│   └── leaderboard_data.json       # Structured leaderboard, breakdowns, exemplar cases
├── pyproject.toml                  # Packaging, CLI entry point, Ruff and pytest config
├── results/reference/              # Reference predictions, reports, and leaderboard
├── src/eduground/
│   ├── __init__.py                 # Public API re-exports
│   ├── cli.py                      # `eduground` command-line interface
│   ├── evaluator.py                # Deterministic extraction, audit, and metrics engine
│   ├── generator.py                # Seeded dataset generator and strict JSONL I/O
│   ├── prompts.py                  # Leak-free canonical prompt renderer
│   ├── reporting.py                # Markdown reports and leaderboard summaries
│   ├── runners.py                  # Oracle, heuristic, and OpenAI-compatible runners
│   ├── schemas.py                  # Strict Pydantic models and risk rules
│   └── site.py                     # Offline static site exporter
└── tests/
    ├── test_cli_and_runners.py     # HTTP retry, checkpoint resume, CLI, baselines
    ├── test_evaluator.py           # Oracle, omission, fabrication, equivalence
    ├── test_generator.py           # Determinism, balance, schema consistency
    └── test_site_and_metadata.py   # Site export, metadata, workflow, README checks
```

## Development and Validation

```bash
.venv/bin/ruff check .
.venv/bin/pytest -v
```

The CI workflow runs the linter, the full test suite, and `eduground export-site --out-dir /tmp/eduground-docs` on Python 3.10, 3.11, and 3.12.

## Ethics and Privacy Statement

EduGround-Bench is **100% synthetic**. All 120 classrooms, student aliases, recent scores, attendance rates, skill mastery values, misconception labels, and ground-truth records are generated programmatically from a fixed seed (`seed=2027`). The benchmark contains **zero real student records** and no personally identifiable information. No data were collected from learners, schools, or learning management systems.

The synthetic design supports compliance with the **LGPD** (Brazil), **FERPA** (United States), and **GDPR** (European Union) because no personal data are processed. The task categories concern methodological evaluation of LLM grounding and omission behavior; they must not be used to make consequential decisions about real students or to infer real educational diagnoses.

## Citation

If you use EduGround-Bench in academic work or educational technology evaluation, please cite the software release. Machine-readable citation metadata are available in [`CITATION.cff`](CITATION.cff), and Zenodo archive metadata are provided in [`.zenodo.json`](.zenodo.json).

```bibtex
@software{conceicao2026eduground,
  author    = {Concei{\c{c}}{\~a}o, Luiz Gabriel B. da},
  title     = {EduGround-Bench: A Deterministic Benchmark for Auditing Numeric Fabrication and Silent Omission in Educational LLMs},
  version   = {0.1.0},
  year      = {2026},
  date      = {2026-12-30},
  publisher = {Zenodo},
  doi       = {10.5281/zenodo.25798392},
  url       = {https://github.com/devluizg/eduground-bench},
  license   = {MIT}
}
```

## License

Released under the [MIT License](LICENSE).
