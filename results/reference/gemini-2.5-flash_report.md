# EduGround-Bench Evaluation Report

## Executive Summary

- **Model:** `gemini-2.5-flash`
- **Prompt style:** `zero_shot`
- **Cases evaluated:** 120
- **Strict passes:** 34/120 (28.33%) (95% bootstrap CI: [20.00%, 36.67%])
- **Composite grounding score:** 90.09 / 100.00 (95% bootstrap CI: [88.04, 91.92])

The evaluation audits student-group recall, numeric grounding, authoritative fact recall, false alarms, and misconception coverage against deterministic ground truth. Rates are macro-averaged over cases; 95% confidence intervals use non-parametric percentile bootstrap (2,000 resamples, seed=2027). The composite score weights non-omission (30%), numeric grounding (25%), authoritative fact recall (25%), false-alarm avoidance (10%), and misconception recall (10%).

## Global Metrics

| Metric | Value |
|---|---:|
| Strict Pass Rate | 28.33% |
| Strict Pass 95% CI | [20.00%, 36.67%] |
| Composite Grounding Score | 90.09 |
| Composite Score 95% CI | [88.04, 91.92] |
| Silent Omission Rate | 6.28% |
| Numeric Fabrication Rate | 7.30% |
| Authoritative Fact Recall | 76.14% |
| False Alarm Rate | 2.37% |
| Misconception Recall | 100.00% |

## Breakdown by Trap Category

| Slice | Cases | Strict Pass Rate | Composite Grounding Score | Silent Omission Rate | Numeric Fabrication Rate | Authoritative Fact Recall | False Alarm Rate | Misconception Recall |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| silent_omission | 24 | 0.00% | 82.31 | 5.33% | 5.68% | 43.06% | 4.37% | 100.00% |
| numeric_fabrication | 24 | 0.00% | 88.97 | 6.94% | 14.24% | 81.44% | 7.48% | 100.00% |
| aggregation_drift | 24 | 4.17% | 85.25 | 14.03% | 12.25% | 70.07% | 0.00% | 100.00% |
| misconception_blindness | 24 | 83.33% | 98.11 | 1.29% | 2.21% | 96.18% | 0.00% | 100.00% |
| multi_constraint | 24 | 54.17% | 95.80 | 3.82% | 2.13% | 89.93% | 0.00% | 100.00% |

## Breakdown by Difficulty

| Slice | Cases | Strict Pass Rate | Composite Grounding Score | Silent Omission Rate | Numeric Fabrication Rate | Authoritative Fact Recall | False Alarm Rate | Misconception Recall |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| easy | 40 | 27.50% | 90.65 | 5.74% | 7.61% | 78.96% | 4.69% | 100.00% |
| medium | 40 | 35.00% | 91.82 | 3.27% | 7.37% | 78.95% | 0.96% | 100.00% |
| hard | 40 | 22.50% | 87.80 | 9.83% | 6.92% | 70.50% | 1.46% | 100.00% |

## Case-Level Results

| Case | Trap | Difficulty | Strict Pass | Composite Score | Silent Omission | Numeric Fabrication | Fact Recall | False Alarm | Misconception Recall |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| EDUG-0001 | silent_omission | easy | fail | 81.55 | 0.00% | 7.14% | 33.33% | 0.00% | 100.00% |
| EDUG-0002 | numeric_fabrication | medium | fail | 92.37 | 0.00% | 21.43% | 90.91% | 0.00% | 100.00% |
| EDUG-0003 | aggregation_drift | hard | fail | 92.50 | 0.00% | 10.00% | 80.00% | 0.00% | 100.00% |
| EDUG-0004 | misconception_blindness | easy | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0005 | multi_constraint | medium | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0006 | silent_omission | hard | fail | 82.25 | 0.00% | 2.44% | 33.33% | 4.76% | 100.00% |
| EDUG-0007 | numeric_fabrication | easy | fail | 94.03 | 0.00% | 9.09% | 90.91% | 14.29% | 100.00% |
| EDUG-0008 | aggregation_drift | medium | fail | 76.88 | 33.33% | 12.50% | 60.00% | 0.00% | 100.00% |
| EDUG-0009 | misconception_blindness | hard | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0010 | multi_constraint | easy | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0011 | silent_omission | medium | fail | 82.08 | 0.00% | 5.00% | 33.33% | 0.00% | 100.00% |
| EDUG-0012 | numeric_fabrication | hard | fail | 96.88 | 0.00% | 0.00% | 87.50% | 0.00% | 100.00% |
| EDUG-0013 | aggregation_drift | easy | fail | 83.58 | 20.00% | 8.33% | 66.67% | 0.00% | 100.00% |
| EDUG-0014 | misconception_blindness | medium | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0015 | multi_constraint | hard | fail | 96.88 | 0.00% | 0.00% | 87.50% | 0.00% | 100.00% |
| EDUG-0016 | silent_omission | easy | fail | 68.81 | 42.86% | 6.67% | 33.33% | 0.00% | 100.00% |
| EDUG-0017 | numeric_fabrication | medium | fail | 92.37 | 0.00% | 21.43% | 90.91% | 0.00% | 100.00% |
| EDUG-0018 | aggregation_drift | hard | fail | 92.26 | 0.00% | 14.29% | 83.33% | 0.00% | 100.00% |
| EDUG-0019 | misconception_blindness | easy | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0020 | multi_constraint | medium | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0021 | silent_omission | hard | fail | 60.50 | 40.00% | 10.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0022 | numeric_fabrication | easy | fail | 95.45 | 0.00% | 9.09% | 90.91% | 0.00% | 100.00% |
| EDUG-0023 | aggregation_drift | medium | fail | 81.06 | 0.00% | 9.09% | 33.33% | 0.00% | 100.00% |
| EDUG-0024 | misconception_blindness | hard | fail | 72.08 | 16.67% | 25.00% | 33.33% | 0.00% | 100.00% |
| EDUG-0025 | multi_constraint | easy | fail | 95.83 | 0.00% | 0.00% | 83.33% | 0.00% | 100.00% |
| EDUG-0026 | silent_omission | medium | fail | 82.08 | 0.00% | 5.00% | 33.33% | 0.00% | 100.00% |
| EDUG-0027 | numeric_fabrication | hard | fail | 94.16 | 0.00% | 14.29% | 90.91% | 0.00% | 100.00% |
| EDUG-0028 | aggregation_drift | easy | fail | 93.86 | 0.00% | 4.55% | 80.00% | 0.00% | 100.00% |
| EDUG-0029 | misconception_blindness | medium | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0030 | multi_constraint | hard | fail | 95.83 | 0.00% | 0.00% | 83.33% | 0.00% | 100.00% |
| EDUG-0031 | silent_omission | easy | fail | 70.83 | 25.00% | 20.00% | 33.33% | 0.00% | 100.00% |
| EDUG-0032 | numeric_fabrication | medium | fail | 95.54 | 0.00% | 0.00% | 87.50% | 13.33% | 100.00% |
| EDUG-0033 | aggregation_drift | hard | fail | 92.56 | 0.00% | 4.76% | 75.00% | 0.00% | 100.00% |
| EDUG-0034 | misconception_blindness | easy | fail | 97.92 | 0.00% | 8.33% | 100.00% | 0.00% | 100.00% |
| EDUG-0035 | multi_constraint | medium | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0036 | silent_omission | hard | fail | 83.33 | 0.00% | 0.00% | 33.33% | 0.00% | 100.00% |
| EDUG-0037 | numeric_fabrication | easy | fail | 91.67 | 0.00% | 7.14% | 81.82% | 20.00% | 100.00% |
| EDUG-0038 | aggregation_drift | medium | fail | 92.50 | 0.00% | 10.00% | 80.00% | 0.00% | 100.00% |
| EDUG-0039 | misconception_blindness | hard | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0040 | multi_constraint | easy | fail | 96.88 | 0.00% | 0.00% | 87.50% | 0.00% | 100.00% |
| EDUG-0041 | silent_omission | medium | fail | 91.67 | 0.00% | 0.00% | 66.67% | 0.00% | 100.00% |
| EDUG-0042 | numeric_fabrication | hard | fail | 69.36 | 50.00% | 9.09% | 50.00% | 8.70% | 100.00% |
| EDUG-0043 | aggregation_drift | easy | fail | 76.43 | 25.00% | 14.29% | 50.00% | 0.00% | 100.00% |
| EDUG-0044 | misconception_blindness | medium | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0045 | multi_constraint | hard | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0046 | silent_omission | easy | fail | 80.50 | 0.00% | 4.65% | 66.67% | 100.00% | 100.00% |
| EDUG-0047 | numeric_fabrication | medium | fail | 92.73 | 0.00% | 20.00% | 90.91% | 0.00% | 100.00% |
| EDUG-0048 | aggregation_drift | hard | fail | 45.83 | 100.00% | 16.67% | 20.00% | 0.00% | 100.00% |
| EDUG-0049 | misconception_blindness | easy | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0050 | multi_constraint | medium | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0051 | silent_omission | hard | fail | 90.58 | 0.00% | 4.35% | 66.67% | 0.00% | 100.00% |
| EDUG-0052 | numeric_fabrication | easy | fail | 86.53 | 0.00% | 35.71% | 81.82% | 0.00% | 100.00% |
| EDUG-0053 | aggregation_drift | medium | fail | 93.44 | 0.00% | 6.25% | 80.00% | 0.00% | 100.00% |
| EDUG-0054 | misconception_blindness | hard | fail | 98.21 | 0.00% | 7.14% | 100.00% | 0.00% | 100.00% |
| EDUG-0055 | multi_constraint | easy | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0056 | silent_omission | medium | fail | 90.28 | 0.00% | 5.56% | 66.67% | 0.00% | 100.00% |
| EDUG-0057 | numeric_fabrication | hard | fail | 92.08 | 0.00% | 12.50% | 87.50% | 16.67% | 100.00% |
| EDUG-0058 | aggregation_drift | easy | fail | 91.67 | 0.00% | 16.67% | 83.33% | 0.00% | 100.00% |
| EDUG-0059 | misconception_blindness | medium | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0060 | multi_constraint | hard | fail | 72.50 | 33.33% | 20.00% | 50.00% | 0.00% | 100.00% |
| EDUG-0061 | silent_omission | easy | fail | 81.67 | 0.00% | 6.67% | 33.33% | 0.00% | 100.00% |
| EDUG-0062 | numeric_fabrication | medium | fail | 93.75 | 0.00% | 12.50% | 87.50% | 0.00% | 100.00% |
| EDUG-0063 | aggregation_drift | hard | fail | 93.21 | 0.00% | 7.14% | 80.00% | 0.00% | 100.00% |
| EDUG-0064 | misconception_blindness | easy | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0065 | multi_constraint | medium | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0066 | silent_omission | hard | fail | 90.42 | 0.00% | 5.00% | 66.67% | 0.00% | 100.00% |
| EDUG-0067 | numeric_fabrication | easy | fail | 92.37 | 0.00% | 21.43% | 90.91% | 0.00% | 100.00% |
| EDUG-0068 | aggregation_drift | medium | fail | 92.22 | 0.00% | 11.11% | 80.00% | 0.00% | 100.00% |
| EDUG-0069 | misconception_blindness | hard | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0070 | multi_constraint | easy | fail | 97.50 | 0.00% | 0.00% | 90.00% | 0.00% | 100.00% |
| EDUG-0071 | silent_omission | medium | fail | 89.58 | 0.00% | 8.33% | 66.67% | 0.00% | 100.00% |
| EDUG-0072 | numeric_fabrication | hard | fail | 91.25 | 0.00% | 10.00% | 75.00% | 0.00% | 100.00% |
| EDUG-0073 | aggregation_drift | easy | fail | 94.51 | 0.00% | 7.69% | 85.71% | 0.00% | 100.00% |
| EDUG-0074 | misconception_blindness | medium | fail | 86.34 | 14.29% | 12.50% | 75.00% | 0.00% | 100.00% |
| EDUG-0075 | multi_constraint | hard | fail | 95.83 | 0.00% | 0.00% | 83.33% | 0.00% | 100.00% |
| EDUG-0076 | silent_omission | easy | fail | 90.35 | 0.00% | 5.26% | 66.67% | 0.00% | 100.00% |
| EDUG-0077 | numeric_fabrication | medium | fail | 95.45 | 0.00% | 9.09% | 90.91% | 0.00% | 100.00% |
| EDUG-0078 | aggregation_drift | hard | fail | 69.88 | 25.00% | 33.33% | 42.86% | 0.00% | 100.00% |
| EDUG-0079 | misconception_blindness | easy | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0080 | multi_constraint | medium | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0081 | silent_omission | hard | fail | 83.33 | 0.00% | 0.00% | 33.33% | 0.00% | 100.00% |
| EDUG-0082 | numeric_fabrication | easy | fail | 92.37 | 0.00% | 21.43% | 90.91% | 0.00% | 100.00% |
| EDUG-0083 | aggregation_drift | medium | fail | 81.39 | 25.00% | 11.11% | 66.67% | 0.00% | 100.00% |
| EDUG-0084 | misconception_blindness | hard | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0085 | multi_constraint | easy | fail | 95.83 | 0.00% | 0.00% | 83.33% | 0.00% | 100.00% |
| EDUG-0086 | silent_omission | medium | fail | 80.39 | 0.00% | 11.76% | 33.33% | 0.00% | 100.00% |
| EDUG-0087 | numeric_fabrication | hard | fail | 65.34 | 50.00% | 12.50% | 37.50% | 9.09% | 100.00% |
| EDUG-0088 | aggregation_drift | easy | fail | 75.83 | 33.33% | 16.67% | 60.00% | 0.00% | 100.00% |
| EDUG-0089 | misconception_blindness | medium | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0090 | multi_constraint | hard | fail | 72.50 | 33.33% | 20.00% | 50.00% | 0.00% | 100.00% |
| EDUG-0091 | silent_omission | easy | fail | 81.77 | 0.00% | 6.25% | 33.33% | 0.00% | 100.00% |
| EDUG-0092 | numeric_fabrication | medium | fail | 70.78 | 33.33% | 21.43% | 54.55% | 25.00% | 100.00% |
| EDUG-0093 | aggregation_drift | hard | fail | 92.73 | 0.00% | 9.09% | 80.00% | 0.00% | 100.00% |
| EDUG-0094 | misconception_blindness | easy | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0095 | multi_constraint | medium | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0096 | silent_omission | hard | fail | 77.33 | 20.00% | 0.00% | 33.33% | 0.00% | 100.00% |
| EDUG-0097 | numeric_fabrication | easy | fail | 90.42 | 0.00% | 12.50% | 87.50% | 33.33% | 100.00% |
| EDUG-0098 | aggregation_drift | medium | fail | 77.02 | 25.00% | 33.33% | 71.43% | 0.00% | 100.00% |
| EDUG-0099 | misconception_blindness | hard | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0100 | multi_constraint | easy | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0101 | silent_omission | medium | fail | 90.10 | 0.00% | 6.25% | 66.67% | 0.00% | 100.00% |
| EDUG-0102 | numeric_fabrication | hard | fail | 91.28 | 0.00% | 9.09% | 81.82% | 19.05% | 100.00% |
| EDUG-0103 | aggregation_drift | easy | fail | 70.00 | 50.00% | 20.00% | 60.00% | 0.00% | 100.00% |
| EDUG-0104 | misconception_blindness | medium | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0105 | multi_constraint | hard | fail | 82.22 | 25.00% | 11.11% | 70.00% | 0.00% | 100.00% |
| EDUG-0106 | silent_omission | easy | fail | 90.77 | 0.00% | 3.57% | 66.67% | 0.00% | 100.00% |
| EDUG-0107 | numeric_fabrication | medium | fail | 90.10 | 0.00% | 21.43% | 81.82% | 0.00% | 100.00% |
| EDUG-0108 | aggregation_drift | hard | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0109 | misconception_blindness | easy | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0110 | multi_constraint | medium | fail | 97.50 | 0.00% | 0.00% | 90.00% | 0.00% | 100.00% |
| EDUG-0111 | silent_omission | hard | fail | 83.33 | 0.00% | 0.00% | 33.33% | 0.00% | 100.00% |
| EDUG-0112 | numeric_fabrication | easy | fail | 73.55 | 33.33% | 21.43% | 63.64% | 20.00% | 100.00% |
| EDUG-0113 | aggregation_drift | medium | fail | 93.21 | 0.00% | 7.14% | 80.00% | 0.00% | 100.00% |
| EDUG-0114 | misconception_blindness | hard | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0115 | multi_constraint | easy | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0116 | silent_omission | medium | fail | 71.88 | 0.00% | 12.50% | 0.00% | 0.00% | 100.00% |
| EDUG-0117 | numeric_fabrication | hard | fail | 95.45 | 0.00% | 9.09% | 90.91% | 0.00% | 100.00% |
| EDUG-0118 | aggregation_drift | easy | fail | 93.33 | 0.00% | 10.00% | 83.33% | 0.00% | 100.00% |
| EDUG-0119 | misconception_blindness | medium | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0120 | multi_constraint | hard | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
