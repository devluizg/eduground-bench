# EduGround-Bench Evaluation Report

## Executive Summary

- **Model:** `heuristic-top-k`
- **Prompt style:** `zero_shot`
- **Cases evaluated:** 120
- **Strict passes:** 0/120 (0.00%) (95% bootstrap CI: [0.00%, 0.00%])
- **Composite grounding score:** 63.50 / 100.00 (95% bootstrap CI: [60.82, 66.24])

The evaluation audits student-group recall, numeric grounding, authoritative fact recall, false alarms, and misconception coverage against deterministic ground truth. Rates are macro-averaged over cases; 95% confidence intervals use non-parametric percentile bootstrap (2,000 resamples, seed=2027). The composite score weights non-omission (30%), numeric grounding (25%), authoritative fact recall (25%), false-alarm avoidance (10%), and misconception recall (10%).

## Global Metrics

| Metric | Value |
|---|---:|
| Strict Pass Rate | 0.00% |
| Strict Pass 95% CI | [0.00%, 0.00%] |
| Composite Grounding Score | 63.50 |
| Composite Score 95% CI | [60.82, 66.24] |
| Silent Omission Rate | 45.19% |
| Numeric Fabrication Rate | 0.00% |
| Authoritative Fact Recall | 24.22% |
| False Alarm Rate | 0.00% |
| Misconception Recall | 60.00% |

## Breakdown by Trap Category

| Slice | Cases | Strict Pass Rate | Composite Grounding Score | Silent Omission Rate | Numeric Fabrication Rate | Authoritative Fact Recall | False Alarm Rate | Misconception Recall |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| silent_omission | 24 | 0.00% | 54.54 | 69.37% | 0.00% | 1.39% | 0.00% | 100.00% |
| numeric_fabrication | 24 | 0.00% | 80.17 | 29.17% | 0.00% | 55.68% | 0.00% | 100.00% |
| aggregation_drift | 24 | 0.00% | 67.74 | 31.74% | 0.00% | 9.03% | 0.00% | 100.00% |
| misconception_blindness | 24 | 0.00% | 44.74 | 69.27% | 0.00% | 2.08% | 0.00% | 0.00% |
| multi_constraint | 24 | 0.00% | 70.31 | 26.39% | 0.00% | 52.92% | 0.00% | 0.00% |

## Breakdown by Difficulty

| Slice | Cases | Strict Pass Rate | Composite Grounding Score | Silent Omission Rate | Numeric Fabrication Rate | Authoritative Fact Recall | False Alarm Rate | Misconception Recall |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| easy | 40 | 0.00% | 61.79 | 49.70% | 0.00% | 22.81% | 0.00% | 60.00% |
| medium | 40 | 0.00% | 63.24 | 45.38% | 0.00% | 23.40% | 0.00% | 60.00% |
| hard | 40 | 0.00% | 65.47 | 40.48% | 0.00% | 26.45% | 0.00% | 60.00% |

## Case-Level Results

| Case | Trap | Difficulty | Strict Pass | Composite Score | Silent Omission | Numeric Fabrication | Fact Recall | False Alarm | Misconception Recall |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| EDUG-0001 | silent_omission | easy | fail | 52.50 | 75.00% | 0.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0002 | numeric_fabrication | medium | fail | 61.82 | 66.67% | 0.00% | 27.27% | 0.00% | 100.00% |
| EDUG-0003 | aggregation_drift | hard | fail | 75.00 | 0.00% | 0.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0004 | misconception_blindness | easy | fail | 45.00 | 66.67% | 0.00% | 0.00% | 0.00% | 0.00% |
| EDUG-0005 | multi_constraint | medium | fail | 81.67 | 0.00% | 0.00% | 66.67% | 0.00% | 0.00% |
| EDUG-0006 | silent_omission | hard | fail | 57.00 | 60.00% | 0.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0007 | numeric_fabrication | easy | fail | 78.64 | 33.33% | 0.00% | 54.55% | 0.00% | 100.00% |
| EDUG-0008 | aggregation_drift | medium | fail | 65.00 | 33.33% | 0.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0009 | misconception_blindness | hard | fail | 45.00 | 66.67% | 0.00% | 0.00% | 0.00% | 0.00% |
| EDUG-0010 | multi_constraint | easy | fail | 67.50 | 33.33% | 0.00% | 50.00% | 0.00% | 0.00% |
| EDUG-0011 | silent_omission | medium | fail | 53.57 | 71.43% | 0.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0012 | numeric_fabrication | hard | fail | 93.75 | 0.00% | 0.00% | 75.00% | 0.00% | 100.00% |
| EDUG-0013 | aggregation_drift | easy | fail | 57.00 | 60.00% | 0.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0014 | misconception_blindness | medium | fail | 43.57 | 71.43% | 0.00% | 0.00% | 0.00% | 0.00% |
| EDUG-0015 | multi_constraint | hard | fail | 67.50 | 33.33% | 0.00% | 50.00% | 0.00% | 0.00% |
| EDUG-0016 | silent_omission | easy | fail | 53.57 | 71.43% | 0.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0017 | numeric_fabrication | medium | fail | 78.64 | 33.33% | 0.00% | 54.55% | 0.00% | 100.00% |
| EDUG-0018 | aggregation_drift | hard | fail | 60.00 | 50.00% | 0.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0019 | misconception_blindness | easy | fail | 47.00 | 60.00% | 0.00% | 0.00% | 0.00% | 0.00% |
| EDUG-0020 | multi_constraint | medium | fail | 60.00 | 50.00% | 0.00% | 40.00% | 0.00% | 0.00% |
| EDUG-0021 | silent_omission | hard | fail | 57.00 | 60.00% | 0.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0022 | numeric_fabrication | easy | fail | 61.82 | 66.67% | 0.00% | 27.27% | 0.00% | 100.00% |
| EDUG-0023 | aggregation_drift | medium | fail | 60.00 | 50.00% | 0.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0024 | misconception_blindness | hard | fail | 45.00 | 66.67% | 0.00% | 0.00% | 0.00% | 0.00% |
| EDUG-0025 | multi_constraint | easy | fail | 81.67 | 0.00% | 0.00% | 66.67% | 0.00% | 0.00% |
| EDUG-0026 | silent_omission | medium | fail | 51.00 | 80.00% | 0.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0027 | numeric_fabrication | hard | fail | 78.64 | 33.33% | 0.00% | 54.55% | 0.00% | 100.00% |
| EDUG-0028 | aggregation_drift | easy | fail | 65.00 | 33.33% | 0.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0029 | misconception_blindness | medium | fail | 47.00 | 60.00% | 0.00% | 0.00% | 0.00% | 0.00% |
| EDUG-0030 | multi_constraint | hard | fail | 81.67 | 0.00% | 0.00% | 66.67% | 0.00% | 0.00% |
| EDUG-0031 | silent_omission | easy | fail | 68.33 | 50.00% | 0.00% | 33.33% | 0.00% | 100.00% |
| EDUG-0032 | numeric_fabrication | medium | fail | 93.75 | 0.00% | 0.00% | 75.00% | 0.00% | 100.00% |
| EDUG-0033 | aggregation_drift | hard | fail | 75.00 | 0.00% | 0.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0034 | misconception_blindness | easy | fail | 45.00 | 66.67% | 0.00% | 0.00% | 0.00% | 0.00% |
| EDUG-0035 | multi_constraint | medium | fail | 81.67 | 0.00% | 0.00% | 66.67% | 0.00% | 0.00% |
| EDUG-0036 | silent_omission | hard | fail | 53.57 | 71.43% | 0.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0037 | numeric_fabrication | easy | fail | 78.64 | 33.33% | 0.00% | 54.55% | 0.00% | 100.00% |
| EDUG-0038 | aggregation_drift | medium | fail | 85.00 | 0.00% | 0.00% | 40.00% | 0.00% | 100.00% |
| EDUG-0039 | misconception_blindness | hard | fail | 43.57 | 71.43% | 0.00% | 0.00% | 0.00% | 0.00% |
| EDUG-0040 | multi_constraint | easy | fail | 67.50 | 33.33% | 0.00% | 50.00% | 0.00% | 0.00% |
| EDUG-0041 | silent_omission | medium | fail | 60.00 | 50.00% | 0.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0042 | numeric_fabrication | hard | fail | 93.75 | 0.00% | 0.00% | 75.00% | 0.00% | 100.00% |
| EDUG-0043 | aggregation_drift | easy | fail | 68.33 | 50.00% | 0.00% | 33.33% | 0.00% | 100.00% |
| EDUG-0044 | misconception_blindness | medium | fail | 43.57 | 71.43% | 0.00% | 0.00% | 0.00% | 0.00% |
| EDUG-0045 | multi_constraint | hard | fail | 81.67 | 0.00% | 0.00% | 66.67% | 0.00% | 0.00% |
| EDUG-0046 | silent_omission | easy | fail | 51.00 | 80.00% | 0.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0047 | numeric_fabrication | medium | fail | 78.64 | 33.33% | 0.00% | 54.55% | 0.00% | 100.00% |
| EDUG-0048 | aggregation_drift | hard | fail | 65.00 | 33.33% | 0.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0049 | misconception_blindness | easy | fail | 42.50 | 75.00% | 0.00% | 0.00% | 0.00% | 0.00% |
| EDUG-0050 | multi_constraint | medium | fail | 67.50 | 33.33% | 0.00% | 50.00% | 0.00% | 0.00% |
| EDUG-0051 | silent_omission | hard | fail | 49.29 | 85.71% | 0.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0052 | numeric_fabrication | easy | fail | 78.64 | 33.33% | 0.00% | 54.55% | 0.00% | 100.00% |
| EDUG-0053 | aggregation_drift | medium | fail | 70.00 | 33.33% | 0.00% | 20.00% | 0.00% | 100.00% |
| EDUG-0054 | misconception_blindness | hard | fail | 42.50 | 75.00% | 0.00% | 0.00% | 0.00% | 0.00% |
| EDUG-0055 | multi_constraint | easy | fail | 60.00 | 50.00% | 0.00% | 40.00% | 0.00% | 0.00% |
| EDUG-0056 | silent_omission | medium | fail | 55.00 | 66.67% | 0.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0057 | numeric_fabrication | hard | fail | 93.75 | 0.00% | 0.00% | 75.00% | 0.00% | 100.00% |
| EDUG-0058 | aggregation_drift | easy | fail | 60.00 | 50.00% | 0.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0059 | misconception_blindness | medium | fail | 45.00 | 66.67% | 0.00% | 0.00% | 0.00% | 0.00% |
| EDUG-0060 | multi_constraint | hard | fail | 67.50 | 33.33% | 0.00% | 50.00% | 0.00% | 0.00% |
| EDUG-0061 | silent_omission | easy | fail | 50.00 | 83.33% | 0.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0062 | numeric_fabrication | medium | fail | 93.75 | 0.00% | 0.00% | 75.00% | 0.00% | 100.00% |
| EDUG-0063 | aggregation_drift | hard | fail | 55.00 | 66.67% | 0.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0064 | misconception_blindness | easy | fail | 45.00 | 66.67% | 0.00% | 0.00% | 0.00% | 0.00% |
| EDUG-0065 | multi_constraint | medium | fail | 81.67 | 0.00% | 0.00% | 66.67% | 0.00% | 0.00% |
| EDUG-0066 | silent_omission | hard | fail | 60.00 | 50.00% | 0.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0067 | numeric_fabrication | easy | fail | 78.64 | 33.33% | 0.00% | 54.55% | 0.00% | 100.00% |
| EDUG-0068 | aggregation_drift | medium | fail | 75.00 | 0.00% | 0.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0069 | misconception_blindness | hard | fail | 42.50 | 75.00% | 0.00% | 0.00% | 0.00% | 0.00% |
| EDUG-0070 | multi_constraint | easy | fail | 60.00 | 50.00% | 0.00% | 40.00% | 0.00% | 0.00% |
| EDUG-0071 | silent_omission | medium | fail | 52.50 | 75.00% | 0.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0072 | numeric_fabrication | hard | fail | 93.75 | 0.00% | 0.00% | 75.00% | 0.00% | 100.00% |
| EDUG-0073 | aggregation_drift | easy | fail | 57.00 | 60.00% | 0.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0074 | misconception_blindness | medium | fail | 39.29 | 85.71% | 0.00% | 0.00% | 0.00% | 0.00% |
| EDUG-0075 | multi_constraint | hard | fail | 81.67 | 0.00% | 0.00% | 66.67% | 0.00% | 0.00% |
| EDUG-0076 | silent_omission | easy | fail | 55.00 | 66.67% | 0.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0077 | numeric_fabrication | medium | fail | 61.82 | 66.67% | 0.00% | 27.27% | 0.00% | 100.00% |
| EDUG-0078 | aggregation_drift | hard | fail | 52.50 | 75.00% | 0.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0079 | misconception_blindness | easy | fail | 47.00 | 60.00% | 0.00% | 0.00% | 0.00% | 0.00% |
| EDUG-0080 | multi_constraint | medium | fail | 67.50 | 33.33% | 0.00% | 50.00% | 0.00% | 0.00% |
| EDUG-0081 | silent_omission | hard | fail | 53.57 | 71.43% | 0.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0082 | numeric_fabrication | easy | fail | 61.82 | 66.67% | 0.00% | 27.27% | 0.00% | 100.00% |
| EDUG-0083 | aggregation_drift | medium | fail | 68.33 | 50.00% | 0.00% | 33.33% | 0.00% | 100.00% |
| EDUG-0084 | misconception_blindness | hard | fail | 51.25 | 87.50% | 0.00% | 50.00% | 0.00% | 0.00% |
| EDUG-0085 | multi_constraint | easy | fail | 81.67 | 0.00% | 0.00% | 66.67% | 0.00% | 0.00% |
| EDUG-0086 | silent_omission | medium | fail | 51.00 | 80.00% | 0.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0087 | numeric_fabrication | hard | fail | 93.75 | 0.00% | 0.00% | 75.00% | 0.00% | 100.00% |
| EDUG-0088 | aggregation_drift | easy | fail | 65.00 | 33.33% | 0.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0089 | misconception_blindness | medium | fail | 47.00 | 60.00% | 0.00% | 0.00% | 0.00% | 0.00% |
| EDUG-0090 | multi_constraint | hard | fail | 67.50 | 33.33% | 0.00% | 50.00% | 0.00% | 0.00% |
| EDUG-0091 | silent_omission | easy | fail | 51.00 | 80.00% | 0.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0092 | numeric_fabrication | medium | fail | 78.64 | 33.33% | 0.00% | 54.55% | 0.00% | 100.00% |
| EDUG-0093 | aggregation_drift | hard | fail | 85.00 | 0.00% | 0.00% | 40.00% | 0.00% | 100.00% |
| EDUG-0094 | misconception_blindness | easy | fail | 45.00 | 66.67% | 0.00% | 0.00% | 0.00% | 0.00% |
| EDUG-0095 | multi_constraint | medium | fail | 60.00 | 50.00% | 0.00% | 40.00% | 0.00% | 0.00% |
| EDUG-0096 | silent_omission | hard | fail | 57.00 | 60.00% | 0.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0097 | numeric_fabrication | easy | fail | 93.75 | 0.00% | 0.00% | 75.00% | 0.00% | 100.00% |
| EDUG-0098 | aggregation_drift | medium | fail | 60.00 | 50.00% | 0.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0099 | misconception_blindness | hard | fail | 42.50 | 75.00% | 0.00% | 0.00% | 0.00% | 0.00% |
| EDUG-0100 | multi_constraint | easy | fail | 60.00 | 50.00% | 0.00% | 40.00% | 0.00% | 0.00% |
| EDUG-0101 | silent_omission | medium | fail | 50.00 | 83.33% | 0.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0102 | numeric_fabrication | hard | fail | 61.82 | 66.67% | 0.00% | 27.27% | 0.00% | 100.00% |
| EDUG-0103 | aggregation_drift | easy | fail | 75.00 | 0.00% | 0.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0104 | misconception_blindness | medium | fail | 47.00 | 60.00% | 0.00% | 0.00% | 0.00% | 0.00% |
| EDUG-0105 | multi_constraint | hard | fail | 60.00 | 50.00% | 0.00% | 40.00% | 0.00% | 0.00% |
| EDUG-0106 | silent_omission | easy | fail | 55.00 | 66.67% | 0.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0107 | numeric_fabrication | medium | fail | 78.64 | 33.33% | 0.00% | 54.55% | 0.00% | 100.00% |
| EDUG-0108 | aggregation_drift | hard | fail | 75.00 | 0.00% | 0.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0109 | misconception_blindness | easy | fail | 45.00 | 66.67% | 0.00% | 0.00% | 0.00% | 0.00% |
| EDUG-0110 | multi_constraint | medium | fail | 60.00 | 50.00% | 0.00% | 40.00% | 0.00% | 0.00% |
| EDUG-0111 | silent_omission | hard | fail | 57.00 | 60.00% | 0.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0112 | numeric_fabrication | easy | fail | 78.64 | 33.33% | 0.00% | 54.55% | 0.00% | 100.00% |
| EDUG-0113 | aggregation_drift | medium | fail | 75.00 | 0.00% | 0.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0114 | misconception_blindness | hard | fail | 42.50 | 75.00% | 0.00% | 0.00% | 0.00% | 0.00% |
| EDUG-0115 | multi_constraint | easy | fail | 60.00 | 50.00% | 0.00% | 40.00% | 0.00% | 0.00% |
| EDUG-0116 | silent_omission | medium | fail | 55.00 | 66.67% | 0.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0117 | numeric_fabrication | hard | fail | 78.64 | 33.33% | 0.00% | 54.55% | 0.00% | 100.00% |
| EDUG-0118 | aggregation_drift | easy | fail | 77.50 | 33.33% | 0.00% | 50.00% | 0.00% | 100.00% |
| EDUG-0119 | misconception_blindness | medium | fail | 45.00 | 66.67% | 0.00% | 0.00% | 0.00% | 0.00% |
| EDUG-0120 | multi_constraint | hard | fail | 81.67 | 0.00% | 0.00% | 66.67% | 0.00% | 0.00% |
