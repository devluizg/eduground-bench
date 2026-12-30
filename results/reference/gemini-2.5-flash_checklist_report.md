# EduGround-Bench Evaluation Report

## Executive Summary

- **Model:** `gemini-2.5-flash`
- **Prompt style:** `grounded_checklist`
- **Cases evaluated:** 120
- **Strict passes:** 43/120 (35.83%) (95% bootstrap CI: [27.50%, 44.17%])
- **Composite grounding score:** 92.40 / 100.00 (95% bootstrap CI: [90.89, 93.77])

The evaluation audits student-group recall, numeric grounding, authoritative fact recall, false alarms, and misconception coverage against deterministic ground truth. Rates are macro-averaged over cases; 95% confidence intervals use non-parametric percentile bootstrap (2,000 resamples, seed=2027). The composite score weights non-omission (30%), numeric grounding (25%), authoritative fact recall (25%), false-alarm avoidance (10%), and misconception recall (10%).

## Global Metrics

| Metric | Value |
|---|---:|
| Strict Pass Rate | 35.83% |
| Strict Pass 95% CI | [27.50%, 44.17%] |
| Composite Grounding Score | 92.40 |
| Composite Score 95% CI | [90.89, 93.77] |
| Silent Omission Rate | 2.73% |
| Numeric Fabrication Rate | 6.00% |
| Authoritative Fact Recall | 81.22% |
| False Alarm Rate | 5.90% |
| Misconception Recall | 100.00% |

## Breakdown by Trap Category

| Slice | Cases | Strict Pass Rate | Composite Grounding Score | Silent Omission Rate | Numeric Fabrication Rate | Authoritative Fact Recall | False Alarm Rate | Misconception Recall |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| silent_omission | 24 | 4.17% | 85.18 | 2.38% | 5.69% | 50.00% | 1.88% | 100.00% |
| numeric_fabrication | 24 | 0.00% | 89.97 | 0.00% | 18.41% | 85.27% | 17.43% | 100.00% |
| aggregation_drift | 24 | 12.50% | 89.67 | 9.20% | 4.50% | 74.56% | 0.83% | 100.00% |
| misconception_blindness | 24 | 95.83% | 99.91 | 0.00% | 0.38% | 100.00% | 0.00% | 100.00% |
| multi_constraint | 24 | 66.67% | 97.25 | 2.08% | 1.04% | 96.28% | 9.38% | 100.00% |

## Breakdown by Difficulty

| Slice | Cases | Strict Pass Rate | Composite Grounding Score | Silent Omission Rate | Numeric Fabrication Rate | Authoritative Fact Recall | False Alarm Rate | Misconception Recall |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| easy | 40 | 32.50% | 93.53 | 2.08% | 5.43% | 85.06% | 7.57% | 100.00% |
| medium | 40 | 37.50% | 92.19 | 1.70% | 6.67% | 78.80% | 3.35% | 100.00% |
| hard | 40 | 37.50% | 91.47 | 4.42% | 5.91% | 79.82% | 6.78% | 100.00% |

## Case-Level Results

| Case | Trap | Difficulty | Strict Pass | Composite Score | Silent Omission | Numeric Fabrication | Fact Recall | False Alarm | Misconception Recall |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| EDUG-0001 | silent_omission | easy | fail | 80.83 | 0.00% | 0.00% | 33.33% | 25.00% | 100.00% |
| EDUG-0002 | numeric_fabrication | medium | fail | 92.73 | 0.00% | 20.00% | 90.91% | 0.00% | 100.00% |
| EDUG-0003 | aggregation_drift | hard | fail | 93.44 | 0.00% | 6.25% | 80.00% | 0.00% | 100.00% |
| EDUG-0004 | misconception_blindness | easy | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0005 | multi_constraint | medium | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0006 | silent_omission | hard | fail | 90.53 | 0.00% | 4.55% | 66.67% | 0.00% | 100.00% |
| EDUG-0007 | numeric_fabrication | easy | fail | 94.03 | 0.00% | 9.09% | 90.91% | 14.29% | 100.00% |
| EDUG-0008 | aggregation_drift | medium | fail | 88.08 | 0.00% | 7.69% | 60.00% | 0.00% | 100.00% |
| EDUG-0009 | misconception_blindness | hard | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0010 | multi_constraint | easy | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0011 | silent_omission | medium | fail | 56.57 | 42.86% | 14.29% | 0.00% | 20.00% | 100.00% |
| EDUG-0012 | numeric_fabrication | hard | fail | 83.75 | 0.00% | 36.36% | 75.00% | 9.09% | 100.00% |
| EDUG-0013 | aggregation_drift | easy | fail | 94.81 | 0.00% | 4.08% | 83.33% | 0.00% | 100.00% |
| EDUG-0014 | misconception_blindness | medium | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0015 | multi_constraint | hard | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0016 | silent_omission | easy | fail | 90.48 | 0.00% | 4.76% | 66.67% | 0.00% | 100.00% |
| EDUG-0017 | numeric_fabrication | medium | fail | 89.03 | 0.00% | 19.05% | 81.82% | 16.67% | 100.00% |
| EDUG-0018 | aggregation_drift | hard | fail | 82.38 | 25.00% | 7.14% | 66.67% | 0.00% | 100.00% |
| EDUG-0019 | misconception_blindness | easy | fail | 97.73 | 0.00% | 9.09% | 100.00% | 0.00% | 100.00% |
| EDUG-0020 | multi_constraint | medium | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0021 | silent_omission | hard | fail | 82.20 | 0.00% | 4.55% | 33.33% | 0.00% | 100.00% |
| EDUG-0022 | numeric_fabrication | easy | fail | 92.76 | 0.00% | 15.62% | 100.00% | 33.33% | 100.00% |
| EDUG-0023 | aggregation_drift | medium | fail | 95.83 | 0.00% | 0.00% | 83.33% | 0.00% | 100.00% |
| EDUG-0024 | misconception_blindness | hard | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0025 | multi_constraint | easy | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0026 | silent_omission | medium | fail | 81.86 | 0.00% | 5.88% | 33.33% | 0.00% | 100.00% |
| EDUG-0027 | numeric_fabrication | hard | fail | 88.79 | 0.00% | 26.67% | 81.82% | 0.00% | 100.00% |
| EDUG-0028 | aggregation_drift | easy | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0029 | misconception_blindness | medium | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0030 | multi_constraint | hard | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0031 | silent_omission | easy | fail | 87.50 | 0.00% | 16.67% | 66.67% | 0.00% | 100.00% |
| EDUG-0032 | numeric_fabrication | medium | fail | 88.63 | 0.00% | 12.50% | 75.00% | 20.00% | 100.00% |
| EDUG-0033 | aggregation_drift | hard | fail | 72.50 | 50.00% | 0.00% | 50.00% | 0.00% | 100.00% |
| EDUG-0034 | misconception_blindness | easy | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0035 | multi_constraint | medium | fail | 98.61 | 0.00% | 5.56% | 100.00% | 0.00% | 100.00% |
| EDUG-0036 | silent_omission | hard | fail | 90.58 | 0.00% | 4.35% | 66.67% | 0.00% | 100.00% |
| EDUG-0037 | numeric_fabrication | easy | fail | 89.61 | 0.00% | 15.38% | 81.82% | 20.00% | 100.00% |
| EDUG-0038 | aggregation_drift | medium | fail | 91.88 | 0.00% | 12.50% | 80.00% | 0.00% | 100.00% |
| EDUG-0039 | misconception_blindness | hard | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0040 | multi_constraint | easy | fail | 96.88 | 0.00% | 0.00% | 87.50% | 0.00% | 100.00% |
| EDUG-0041 | silent_omission | medium | fail | 81.86 | 0.00% | 5.88% | 33.33% | 0.00% | 100.00% |
| EDUG-0042 | numeric_fabrication | hard | fail | 95.01 | 0.00% | 4.00% | 87.50% | 8.70% | 100.00% |
| EDUG-0043 | aggregation_drift | easy | fail | 78.08 | 25.00% | 7.69% | 50.00% | 0.00% | 100.00% |
| EDUG-0044 | misconception_blindness | medium | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0045 | multi_constraint | hard | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0046 | silent_omission | easy | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0047 | numeric_fabrication | medium | fail | 92.49 | 0.00% | 20.93% | 90.91% | 0.00% | 100.00% |
| EDUG-0048 | aggregation_drift | hard | fail | 78.61 | 33.33% | 5.56% | 60.00% | 0.00% | 100.00% |
| EDUG-0049 | misconception_blindness | easy | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0050 | multi_constraint | medium | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0051 | silent_omission | hard | fail | 76.67 | 14.29% | 9.52% | 33.33% | 0.00% | 100.00% |
| EDUG-0052 | numeric_fabrication | easy | fail | 87.12 | 0.00% | 26.67% | 81.82% | 16.67% | 100.00% |
| EDUG-0053 | aggregation_drift | medium | fail | 93.86 | 0.00% | 4.55% | 80.00% | 0.00% | 100.00% |
| EDUG-0054 | misconception_blindness | hard | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0055 | multi_constraint | easy | fail | 90.00 | 0.00% | 0.00% | 100.00% | 100.00% | 100.00% |
| EDUG-0056 | silent_omission | medium | fail | 82.25 | 0.00% | 4.35% | 33.33% | 0.00% | 100.00% |
| EDUG-0057 | numeric_fabrication | hard | fail | 85.42 | 0.00% | 25.00% | 75.00% | 20.83% | 100.00% |
| EDUG-0058 | aggregation_drift | easy | fail | 93.05 | 0.00% | 3.12% | 83.33% | 20.00% | 100.00% |
| EDUG-0059 | misconception_blindness | medium | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0060 | multi_constraint | hard | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0061 | silent_omission | easy | fail | 90.48 | 0.00% | 4.76% | 66.67% | 0.00% | 100.00% |
| EDUG-0062 | numeric_fabrication | medium | fail | 83.71 | 0.00% | 32.14% | 75.00% | 20.00% | 100.00% |
| EDUG-0063 | aggregation_drift | hard | fail | 82.50 | 16.67% | 10.00% | 60.00% | 0.00% | 100.00% |
| EDUG-0064 | misconception_blindness | easy | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0065 | multi_constraint | medium | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0066 | silent_omission | hard | fail | 91.67 | 0.00% | 0.00% | 66.67% | 0.00% | 100.00% |
| EDUG-0067 | numeric_fabrication | easy | fail | 91.54 | 0.00% | 13.33% | 90.91% | 28.57% | 100.00% |
| EDUG-0068 | aggregation_drift | medium | fail | 94.17 | 0.00% | 3.33% | 80.00% | 0.00% | 100.00% |
| EDUG-0069 | misconception_blindness | hard | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0070 | multi_constraint | easy | fail | 97.50 | 0.00% | 0.00% | 100.00% | 25.00% | 100.00% |
| EDUG-0071 | silent_omission | medium | fail | 89.58 | 0.00% | 8.33% | 66.67% | 0.00% | 100.00% |
| EDUG-0072 | numeric_fabrication | hard | fail | 91.11 | 0.00% | 23.08% | 87.50% | 0.00% | 100.00% |
| EDUG-0073 | aggregation_drift | easy | fail | 95.57 | 0.00% | 3.45% | 85.71% | 0.00% | 100.00% |
| EDUG-0074 | misconception_blindness | medium | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0075 | multi_constraint | hard | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0076 | silent_omission | easy | fail | 90.48 | 0.00% | 4.76% | 66.67% | 0.00% | 100.00% |
| EDUG-0077 | numeric_fabrication | medium | fail | 90.94 | 0.00% | 21.43% | 90.91% | 14.29% | 100.00% |
| EDUG-0078 | aggregation_drift | hard | fail | 87.59 | 12.50% | 6.06% | 71.43% | 0.00% | 100.00% |
| EDUG-0079 | misconception_blindness | easy | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0080 | multi_constraint | medium | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0081 | silent_omission | hard | fail | 82.37 | 0.00% | 3.85% | 33.33% | 0.00% | 100.00% |
| EDUG-0082 | numeric_fabrication | easy | fail | 92.37 | 0.00% | 21.43% | 90.91% | 0.00% | 100.00% |
| EDUG-0083 | aggregation_drift | medium | fail | 78.33 | 25.00% | 6.67% | 50.00% | 0.00% | 100.00% |
| EDUG-0084 | misconception_blindness | hard | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0085 | multi_constraint | easy | fail | 95.83 | 0.00% | 0.00% | 83.33% | 0.00% | 100.00% |
| EDUG-0086 | silent_omission | medium | fail | 79.76 | 0.00% | 14.29% | 33.33% | 0.00% | 100.00% |
| EDUG-0087 | numeric_fabrication | hard | fail | 90.21 | 0.00% | 8.70% | 75.00% | 13.64% | 100.00% |
| EDUG-0088 | aggregation_drift | easy | fail | 73.08 | 33.33% | 7.69% | 40.00% | 0.00% | 100.00% |
| EDUG-0089 | misconception_blindness | medium | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0090 | multi_constraint | hard | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0091 | silent_omission | easy | fail | 91.04 | 0.00% | 2.50% | 66.67% | 0.00% | 100.00% |
| EDUG-0092 | numeric_fabrication | medium | fail | 89.79 | 0.00% | 21.74% | 90.91% | 25.00% | 100.00% |
| EDUG-0093 | aggregation_drift | hard | fail | 95.00 | 0.00% | 0.00% | 80.00% | 0.00% | 100.00% |
| EDUG-0094 | misconception_blindness | easy | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0095 | multi_constraint | medium | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0096 | silent_omission | hard | fail | 90.48 | 0.00% | 4.76% | 66.67% | 0.00% | 100.00% |
| EDUG-0097 | numeric_fabrication | easy | fail | 93.75 | 0.00% | 12.50% | 87.50% | 0.00% | 100.00% |
| EDUG-0098 | aggregation_drift | medium | fail | 95.43 | 0.00% | 4.00% | 85.71% | 0.00% | 100.00% |
| EDUG-0099 | misconception_blindness | hard | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0100 | multi_constraint | easy | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0101 | silent_omission | medium | fail | 82.44 | 0.00% | 3.57% | 33.33% | 0.00% | 100.00% |
| EDUG-0102 | numeric_fabrication | hard | fail | 87.99 | 0.00% | 22.22% | 81.82% | 19.05% | 100.00% |
| EDUG-0103 | aggregation_drift | easy | fail | 93.81 | 0.00% | 4.76% | 80.00% | 0.00% | 100.00% |
| EDUG-0104 | misconception_blindness | medium | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0105 | multi_constraint | hard | fail | 82.22 | 25.00% | 11.11% | 70.00% | 0.00% | 100.00% |
| EDUG-0106 | silent_omission | easy | fail | 90.86 | 0.00% | 3.23% | 66.67% | 0.00% | 100.00% |
| EDUG-0107 | numeric_fabrication | medium | fail | 93.64 | 0.00% | 9.09% | 90.91% | 18.18% | 100.00% |
| EDUG-0108 | aggregation_drift | hard | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0109 | misconception_blindness | easy | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0110 | multi_constraint | medium | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0111 | silent_omission | hard | fail | 81.86 | 0.00% | 5.88% | 33.33% | 0.00% | 100.00% |
| EDUG-0112 | numeric_fabrication | easy | fail | 88.91 | 0.00% | 18.18% | 81.82% | 20.00% | 100.00% |
| EDUG-0113 | aggregation_drift | medium | fail | 94.17 | 0.00% | 3.33% | 80.00% | 0.00% | 100.00% |
| EDUG-0114 | misconception_blindness | hard | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0115 | multi_constraint | easy | fail | 82.92 | 25.00% | 8.33% | 70.00% | 0.00% | 100.00% |
| EDUG-0116 | silent_omission | medium | fail | 81.86 | 0.00% | 5.88% | 33.33% | 0.00% | 100.00% |
| EDUG-0117 | numeric_fabrication | hard | fail | 86.02 | 0.00% | 6.82% | 90.91% | 100.00% | 100.00% |
| EDUG-0118 | aggregation_drift | easy | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0119 | misconception_blindness | medium | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0120 | multi_constraint | hard | fail | 90.00 | 0.00% | 0.00% | 100.00% | 100.00% | 100.00% |
