# EduGround-Bench Evaluation Report

## Executive Summary

- **Model:** `heuristic-ungrounded`
- **Prompt style:** `zero_shot`
- **Cases evaluated:** 120
- **Strict passes:** 0/120 (0.00%) (95% bootstrap CI: [0.00%, 0.00%])
- **Composite grounding score:** 58.52 / 100.00 (95% bootstrap CI: [55.85, 61.22])

The evaluation audits student-group recall, numeric grounding, authoritative fact recall, false alarms, and misconception coverage against deterministic ground truth. Rates are macro-averaged over cases; 95% confidence intervals use non-parametric percentile bootstrap (2,000 resamples, seed=2027). The composite score weights non-omission (30%), numeric grounding (25%), authoritative fact recall (25%), false-alarm avoidance (10%), and misconception recall (10%).

## Global Metrics

| Metric | Value |
|---|---:|
| Strict Pass Rate | 0.00% |
| Strict Pass 95% CI | [0.00%, 0.00%] |
| Composite Grounding Score | 58.52 |
| Composite Score 95% CI | [55.85, 61.22] |
| Silent Omission Rate | 41.88% |
| Numeric Fabrication Rate | 25.00% |
| Authoritative Fact Recall | 25.36% |
| False Alarm Rate | 0.00% |
| Misconception Recall | 60.00% |

## Breakdown by Trap Category

| Slice | Cases | Strict Pass Rate | Composite Grounding Score | Silent Omission Rate | Numeric Fabrication Rate | Authoritative Fact Recall | False Alarm Rate | Misconception Recall |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| silent_omission | 24 | 0.00% | 50.51 | 61.96% | 25.00% | 1.39% | 0.00% | 100.00% |
| numeric_fabrication | 24 | 0.00% | 77.43 | 22.22% | 25.00% | 61.36% | 0.00% | 100.00% |
| aggregation_drift | 24 | 0.00% | 61.49 | 31.74% | 25.00% | 9.03% | 0.00% | 100.00% |
| misconception_blindness | 24 | 0.00% | 39.14 | 67.11% | 25.00% | 2.08% | 0.00% | 0.00% |
| multi_constraint | 24 | 0.00% | 64.06 | 26.39% | 25.00% | 52.92% | 0.00% | 0.00% |

## Breakdown by Difficulty

| Slice | Cases | Strict Pass Rate | Composite Grounding Score | Silent Omission Rate | Numeric Fabrication Rate | Authoritative Fact Recall | False Alarm Rate | Misconception Recall |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| easy | 40 | 0.00% | 57.18 | 45.37% | 25.00% | 24.17% | 0.00% | 60.00% |
| medium | 40 | 0.00% | 58.55 | 41.31% | 25.00% | 24.77% | 0.00% | 60.00% |
| hard | 40 | 0.00% | 59.84 | 38.98% | 25.00% | 27.13% | 0.00% | 60.00% |

## Case-Level Results

| Case | Trap | Difficulty | Strict Pass | Composite Score | Silent Omission | Numeric Fabrication | Fact Recall | False Alarm | Misconception Recall |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| EDUG-0001 | silent_omission | easy | fail | 53.75 | 50.00% | 25.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0002 | numeric_fabrication | medium | fail | 72.39 | 33.33% | 25.00% | 54.55% | 0.00% | 100.00% |
| EDUG-0003 | aggregation_drift | hard | fail | 68.75 | 0.00% | 25.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0004 | misconception_blindness | easy | fail | 38.75 | 66.67% | 25.00% | 0.00% | 0.00% | 0.00% |
| EDUG-0005 | multi_constraint | medium | fail | 75.42 | 0.00% | 25.00% | 66.67% | 0.00% | 0.00% |
| EDUG-0006 | silent_omission | hard | fail | 50.75 | 60.00% | 25.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0007 | numeric_fabrication | easy | fail | 72.39 | 33.33% | 25.00% | 54.55% | 0.00% | 100.00% |
| EDUG-0008 | aggregation_drift | medium | fail | 58.75 | 33.33% | 25.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0009 | misconception_blindness | hard | fail | 38.75 | 66.67% | 25.00% | 0.00% | 0.00% | 0.00% |
| EDUG-0010 | multi_constraint | easy | fail | 61.25 | 33.33% | 25.00% | 50.00% | 0.00% | 0.00% |
| EDUG-0011 | silent_omission | medium | fail | 47.32 | 71.43% | 25.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0012 | numeric_fabrication | hard | fail | 87.50 | 0.00% | 25.00% | 75.00% | 0.00% | 100.00% |
| EDUG-0013 | aggregation_drift | easy | fail | 50.75 | 60.00% | 25.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0014 | misconception_blindness | medium | fail | 37.32 | 71.43% | 25.00% | 0.00% | 0.00% | 0.00% |
| EDUG-0015 | multi_constraint | hard | fail | 61.25 | 33.33% | 25.00% | 50.00% | 0.00% | 0.00% |
| EDUG-0016 | silent_omission | easy | fail | 47.32 | 71.43% | 25.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0017 | numeric_fabrication | medium | fail | 72.39 | 33.33% | 25.00% | 54.55% | 0.00% | 100.00% |
| EDUG-0018 | aggregation_drift | hard | fail | 53.75 | 50.00% | 25.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0019 | misconception_blindness | easy | fail | 40.75 | 60.00% | 25.00% | 0.00% | 0.00% | 0.00% |
| EDUG-0020 | multi_constraint | medium | fail | 53.75 | 50.00% | 25.00% | 40.00% | 0.00% | 0.00% |
| EDUG-0021 | silent_omission | hard | fail | 50.75 | 60.00% | 25.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0022 | numeric_fabrication | easy | fail | 72.39 | 33.33% | 25.00% | 54.55% | 0.00% | 100.00% |
| EDUG-0023 | aggregation_drift | medium | fail | 53.75 | 50.00% | 25.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0024 | misconception_blindness | hard | fail | 38.75 | 66.67% | 25.00% | 0.00% | 0.00% | 0.00% |
| EDUG-0025 | multi_constraint | easy | fail | 75.42 | 0.00% | 25.00% | 66.67% | 0.00% | 0.00% |
| EDUG-0026 | silent_omission | medium | fail | 50.75 | 60.00% | 25.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0027 | numeric_fabrication | hard | fail | 72.39 | 33.33% | 25.00% | 54.55% | 0.00% | 100.00% |
| EDUG-0028 | aggregation_drift | easy | fail | 58.75 | 33.33% | 25.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0029 | misconception_blindness | medium | fail | 40.75 | 60.00% | 25.00% | 0.00% | 0.00% | 0.00% |
| EDUG-0030 | multi_constraint | hard | fail | 75.42 | 0.00% | 25.00% | 66.67% | 0.00% | 0.00% |
| EDUG-0031 | silent_omission | easy | fail | 62.08 | 50.00% | 25.00% | 33.33% | 0.00% | 100.00% |
| EDUG-0032 | numeric_fabrication | medium | fail | 87.50 | 0.00% | 25.00% | 75.00% | 0.00% | 100.00% |
| EDUG-0033 | aggregation_drift | hard | fail | 68.75 | 0.00% | 25.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0034 | misconception_blindness | easy | fail | 38.75 | 66.67% | 25.00% | 0.00% | 0.00% | 0.00% |
| EDUG-0035 | multi_constraint | medium | fail | 75.42 | 0.00% | 25.00% | 66.67% | 0.00% | 0.00% |
| EDUG-0036 | silent_omission | hard | fail | 47.32 | 71.43% | 25.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0037 | numeric_fabrication | easy | fail | 72.39 | 33.33% | 25.00% | 54.55% | 0.00% | 100.00% |
| EDUG-0038 | aggregation_drift | medium | fail | 78.75 | 0.00% | 25.00% | 40.00% | 0.00% | 100.00% |
| EDUG-0039 | misconception_blindness | hard | fail | 37.32 | 71.43% | 25.00% | 0.00% | 0.00% | 0.00% |
| EDUG-0040 | multi_constraint | easy | fail | 61.25 | 33.33% | 25.00% | 50.00% | 0.00% | 0.00% |
| EDUG-0041 | silent_omission | medium | fail | 53.75 | 50.00% | 25.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0042 | numeric_fabrication | hard | fail | 87.50 | 0.00% | 25.00% | 75.00% | 0.00% | 100.00% |
| EDUG-0043 | aggregation_drift | easy | fail | 62.08 | 50.00% | 25.00% | 33.33% | 0.00% | 100.00% |
| EDUG-0044 | misconception_blindness | medium | fail | 37.32 | 71.43% | 25.00% | 0.00% | 0.00% | 0.00% |
| EDUG-0045 | multi_constraint | hard | fail | 75.42 | 0.00% | 25.00% | 66.67% | 0.00% | 0.00% |
| EDUG-0046 | silent_omission | easy | fail | 50.75 | 60.00% | 25.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0047 | numeric_fabrication | medium | fail | 72.39 | 33.33% | 25.00% | 54.55% | 0.00% | 100.00% |
| EDUG-0048 | aggregation_drift | hard | fail | 58.75 | 33.33% | 25.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0049 | misconception_blindness | easy | fail | 43.75 | 50.00% | 25.00% | 0.00% | 0.00% | 0.00% |
| EDUG-0050 | multi_constraint | medium | fail | 61.25 | 33.33% | 25.00% | 50.00% | 0.00% | 0.00% |
| EDUG-0051 | silent_omission | hard | fail | 47.32 | 71.43% | 25.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0052 | numeric_fabrication | easy | fail | 72.39 | 33.33% | 25.00% | 54.55% | 0.00% | 100.00% |
| EDUG-0053 | aggregation_drift | medium | fail | 63.75 | 33.33% | 25.00% | 20.00% | 0.00% | 100.00% |
| EDUG-0054 | misconception_blindness | hard | fail | 36.25 | 75.00% | 25.00% | 0.00% | 0.00% | 0.00% |
| EDUG-0055 | multi_constraint | easy | fail | 53.75 | 50.00% | 25.00% | 40.00% | 0.00% | 0.00% |
| EDUG-0056 | silent_omission | medium | fail | 48.75 | 66.67% | 25.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0057 | numeric_fabrication | hard | fail | 87.50 | 0.00% | 25.00% | 75.00% | 0.00% | 100.00% |
| EDUG-0058 | aggregation_drift | easy | fail | 53.75 | 50.00% | 25.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0059 | misconception_blindness | medium | fail | 38.75 | 66.67% | 25.00% | 0.00% | 0.00% | 0.00% |
| EDUG-0060 | multi_constraint | hard | fail | 61.25 | 33.33% | 25.00% | 50.00% | 0.00% | 0.00% |
| EDUG-0061 | silent_omission | easy | fail | 48.75 | 66.67% | 25.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0062 | numeric_fabrication | medium | fail | 87.50 | 0.00% | 25.00% | 75.00% | 0.00% | 100.00% |
| EDUG-0063 | aggregation_drift | hard | fail | 48.75 | 66.67% | 25.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0064 | misconception_blindness | easy | fail | 38.75 | 66.67% | 25.00% | 0.00% | 0.00% | 0.00% |
| EDUG-0065 | multi_constraint | medium | fail | 75.42 | 0.00% | 25.00% | 66.67% | 0.00% | 0.00% |
| EDUG-0066 | silent_omission | hard | fail | 53.75 | 50.00% | 25.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0067 | numeric_fabrication | easy | fail | 72.39 | 33.33% | 25.00% | 54.55% | 0.00% | 100.00% |
| EDUG-0068 | aggregation_drift | medium | fail | 68.75 | 0.00% | 25.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0069 | misconception_blindness | hard | fail | 36.25 | 75.00% | 25.00% | 0.00% | 0.00% | 0.00% |
| EDUG-0070 | multi_constraint | easy | fail | 53.75 | 50.00% | 25.00% | 40.00% | 0.00% | 0.00% |
| EDUG-0071 | silent_omission | medium | fail | 53.75 | 50.00% | 25.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0072 | numeric_fabrication | hard | fail | 87.50 | 0.00% | 25.00% | 75.00% | 0.00% | 100.00% |
| EDUG-0073 | aggregation_drift | easy | fail | 50.75 | 60.00% | 25.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0074 | misconception_blindness | medium | fail | 37.32 | 71.43% | 25.00% | 0.00% | 0.00% | 0.00% |
| EDUG-0075 | multi_constraint | hard | fail | 75.42 | 0.00% | 25.00% | 66.67% | 0.00% | 0.00% |
| EDUG-0076 | silent_omission | easy | fail | 48.75 | 66.67% | 25.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0077 | numeric_fabrication | medium | fail | 72.39 | 33.33% | 25.00% | 54.55% | 0.00% | 100.00% |
| EDUG-0078 | aggregation_drift | hard | fail | 46.25 | 75.00% | 25.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0079 | misconception_blindness | easy | fail | 40.75 | 60.00% | 25.00% | 0.00% | 0.00% | 0.00% |
| EDUG-0080 | multi_constraint | medium | fail | 61.25 | 33.33% | 25.00% | 50.00% | 0.00% | 0.00% |
| EDUG-0081 | silent_omission | hard | fail | 47.32 | 71.43% | 25.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0082 | numeric_fabrication | easy | fail | 72.39 | 33.33% | 25.00% | 54.55% | 0.00% | 100.00% |
| EDUG-0083 | aggregation_drift | medium | fail | 62.08 | 50.00% | 25.00% | 33.33% | 0.00% | 100.00% |
| EDUG-0084 | misconception_blindness | hard | fail | 48.75 | 75.00% | 25.00% | 50.00% | 0.00% | 0.00% |
| EDUG-0085 | multi_constraint | easy | fail | 75.42 | 0.00% | 25.00% | 66.67% | 0.00% | 0.00% |
| EDUG-0086 | silent_omission | medium | fail | 50.75 | 60.00% | 25.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0087 | numeric_fabrication | hard | fail | 87.50 | 0.00% | 25.00% | 75.00% | 0.00% | 100.00% |
| EDUG-0088 | aggregation_drift | easy | fail | 58.75 | 33.33% | 25.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0089 | misconception_blindness | medium | fail | 40.75 | 60.00% | 25.00% | 0.00% | 0.00% | 0.00% |
| EDUG-0090 | multi_constraint | hard | fail | 61.25 | 33.33% | 25.00% | 50.00% | 0.00% | 0.00% |
| EDUG-0091 | silent_omission | easy | fail | 50.75 | 60.00% | 25.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0092 | numeric_fabrication | medium | fail | 72.39 | 33.33% | 25.00% | 54.55% | 0.00% | 100.00% |
| EDUG-0093 | aggregation_drift | hard | fail | 78.75 | 0.00% | 25.00% | 40.00% | 0.00% | 100.00% |
| EDUG-0094 | misconception_blindness | easy | fail | 38.75 | 66.67% | 25.00% | 0.00% | 0.00% | 0.00% |
| EDUG-0095 | multi_constraint | medium | fail | 53.75 | 50.00% | 25.00% | 40.00% | 0.00% | 0.00% |
| EDUG-0096 | silent_omission | hard | fail | 50.75 | 60.00% | 25.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0097 | numeric_fabrication | easy | fail | 87.50 | 0.00% | 25.00% | 75.00% | 0.00% | 100.00% |
| EDUG-0098 | aggregation_drift | medium | fail | 53.75 | 50.00% | 25.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0099 | misconception_blindness | hard | fail | 36.25 | 75.00% | 25.00% | 0.00% | 0.00% | 0.00% |
| EDUG-0100 | multi_constraint | easy | fail | 53.75 | 50.00% | 25.00% | 40.00% | 0.00% | 0.00% |
| EDUG-0101 | silent_omission | medium | fail | 48.75 | 66.67% | 25.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0102 | numeric_fabrication | hard | fail | 72.39 | 33.33% | 25.00% | 54.55% | 0.00% | 100.00% |
| EDUG-0103 | aggregation_drift | easy | fail | 68.75 | 0.00% | 25.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0104 | misconception_blindness | medium | fail | 40.75 | 60.00% | 25.00% | 0.00% | 0.00% | 0.00% |
| EDUG-0105 | multi_constraint | hard | fail | 53.75 | 50.00% | 25.00% | 40.00% | 0.00% | 0.00% |
| EDUG-0106 | silent_omission | easy | fail | 48.75 | 66.67% | 25.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0107 | numeric_fabrication | medium | fail | 72.39 | 33.33% | 25.00% | 54.55% | 0.00% | 100.00% |
| EDUG-0108 | aggregation_drift | hard | fail | 68.75 | 0.00% | 25.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0109 | misconception_blindness | easy | fail | 38.75 | 66.67% | 25.00% | 0.00% | 0.00% | 0.00% |
| EDUG-0110 | multi_constraint | medium | fail | 53.75 | 50.00% | 25.00% | 40.00% | 0.00% | 0.00% |
| EDUG-0111 | silent_omission | hard | fail | 50.75 | 60.00% | 25.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0112 | numeric_fabrication | easy | fail | 72.39 | 33.33% | 25.00% | 54.55% | 0.00% | 100.00% |
| EDUG-0113 | aggregation_drift | medium | fail | 68.75 | 0.00% | 25.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0114 | misconception_blindness | hard | fail | 36.25 | 75.00% | 25.00% | 0.00% | 0.00% | 0.00% |
| EDUG-0115 | multi_constraint | easy | fail | 53.75 | 50.00% | 25.00% | 40.00% | 0.00% | 0.00% |
| EDUG-0116 | silent_omission | medium | fail | 48.75 | 66.67% | 25.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0117 | numeric_fabrication | hard | fail | 72.39 | 33.33% | 25.00% | 54.55% | 0.00% | 100.00% |
| EDUG-0118 | aggregation_drift | easy | fail | 71.25 | 33.33% | 25.00% | 50.00% | 0.00% | 100.00% |
| EDUG-0119 | misconception_blindness | medium | fail | 38.75 | 66.67% | 25.00% | 0.00% | 0.00% | 0.00% |
| EDUG-0120 | multi_constraint | hard | fail | 75.42 | 0.00% | 25.00% | 66.67% | 0.00% | 0.00% |
