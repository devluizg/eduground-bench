# EduGround-Bench Evaluation Report

## Executive Summary

- **Model:** `gemini-2.5-flash`
- **Prompt style:** `zero_shot`
- **Cases evaluated:** 120
- **Strict passes:** 20/120 (16.67%)
- **Composite grounding score:** 89.09 / 100.00

The evaluation audits student-group recall, numeric grounding, authoritative fact recall, false alarms, and misconception coverage against deterministic ground truth. Rates are macro-averaged over cases. The composite score weights non-omission (30%), numeric grounding (25%), authoritative fact recall (25%), false-alarm avoidance (10%), and misconception recall (10%).

## Global Metrics

| Metric | Value |
|---|---:|
| Strict Pass Rate | 16.67% |
| Composite Grounding Score | 89.09 |
| Silent Omission Rate | 4.06% |
| Numeric Fabrication Rate | 2.95% |
| Authoritative Fact Recall | 68.44% |
| False Alarm Rate | 10.63% |
| Misconception Recall | 100.00% |

## Breakdown by Trap Category

| Slice | Cases | Strict Pass Rate | Composite Grounding Score | Silent Omission Rate | Numeric Fabrication Rate | Authoritative Fact Recall | False Alarm Rate | Misconception Recall |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| silent_omission | 24 | 0.00% | 78.63 | 3.54% | 3.89% | 27.78% | 12.82% | 100.00% |
| numeric_fabrication | 24 | 0.00% | 90.91 | 4.17% | 5.04% | 78.17% | 11.19% | 100.00% |
| aggregation_drift | 24 | 0.00% | 87.82 | 7.99% | 4.51% | 77.03% | 29.17% | 100.00% |
| misconception_blindness | 24 | 4.17% | 90.34 | 1.12% | 0.83% | 63.54% | 0.00% | 100.00% |
| multi_constraint | 24 | 79.17% | 97.76 | 3.47% | 0.46% | 95.66% | 0.00% | 100.00% |

## Breakdown by Difficulty

| Slice | Cases | Strict Pass Rate | Composite Grounding Score | Silent Omission Rate | Numeric Fabrication Rate | Authoritative Fact Recall | False Alarm Rate | Misconception Recall |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| easy | 40 | 17.50% | 89.41 | 3.96% | 3.12% | 71.65% | 15.36% | 100.00% |
| medium | 40 | 20.00% | 90.07 | 2.29% | 2.06% | 69.40% | 10.76% | 100.00% |
| hard | 40 | 12.50% | 87.79 | 5.92% | 3.67% | 64.26% | 5.79% | 100.00% |

## Case-Level Results

| Case | Trap | Difficulty | Strict Pass | Composite Score | Silent Omission | Numeric Fabrication | Fact Recall | False Alarm | Misconception Recall |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| EDUG-0001 | silent_omission | easy | fail | 82.02 | 0.00% | 5.26% | 33.33% | 0.00% | 100.00% |
| EDUG-0002 | numeric_fabrication | medium | fail | 94.56 | 0.00% | 3.57% | 81.82% | 0.00% | 100.00% |
| EDUG-0003 | aggregation_drift | hard | fail | 93.96 | 0.00% | 4.17% | 80.00% | 0.00% | 100.00% |
| EDUG-0004 | misconception_blindness | easy | fail | 93.75 | 0.00% | 0.00% | 75.00% | 0.00% | 100.00% |
| EDUG-0005 | multi_constraint | medium | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0006 | silent_omission | hard | fail | 65.15 | 20.00% | 15.38% | 0.00% | 0.00% | 100.00% |
| EDUG-0007 | numeric_fabrication | easy | fail | 97.73 | 0.00% | 0.00% | 90.91% | 0.00% | 100.00% |
| EDUG-0008 | aggregation_drift | medium | fail | 78.44 | 33.33% | 6.25% | 60.00% | 0.00% | 100.00% |
| EDUG-0009 | misconception_blindness | hard | fail | 83.33 | 0.00% | 0.00% | 33.33% | 0.00% | 100.00% |
| EDUG-0010 | multi_constraint | easy | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0011 | silent_omission | medium | fail | 72.71 | 0.00% | 2.50% | 33.33% | 100.00% | 100.00% |
| EDUG-0012 | numeric_fabrication | hard | fail | 90.97 | 0.00% | 11.11% | 75.00% | 0.00% | 100.00% |
| EDUG-0013 | aggregation_drift | easy | fail | 85.83 | 0.00% | 0.00% | 83.33% | 100.00% | 100.00% |
| EDUG-0014 | misconception_blindness | medium | fail | 93.75 | 0.00% | 0.00% | 75.00% | 0.00% | 100.00% |
| EDUG-0015 | multi_constraint | hard | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0016 | silent_omission | easy | fail | 81.67 | 0.00% | 6.67% | 33.33% | 0.00% | 100.00% |
| EDUG-0017 | numeric_fabrication | medium | fail | 93.18 | 0.00% | 9.09% | 81.82% | 0.00% | 100.00% |
| EDUG-0018 | aggregation_drift | hard | fail | 85.83 | 0.00% | 0.00% | 83.33% | 100.00% | 100.00% |
| EDUG-0019 | misconception_blindness | easy | fail | 91.67 | 0.00% | 0.00% | 66.67% | 0.00% | 100.00% |
| EDUG-0020 | multi_constraint | medium | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0021 | silent_omission | hard | fail | 61.08 | 40.00% | 7.69% | 0.00% | 0.00% | 100.00% |
| EDUG-0022 | numeric_fabrication | easy | fail | 85.45 | 0.00% | 0.00% | 81.82% | 100.00% | 100.00% |
| EDUG-0023 | aggregation_drift | medium | fail | 91.03 | 0.00% | 2.56% | 66.67% | 0.00% | 100.00% |
| EDUG-0024 | misconception_blindness | hard | fail | 83.33 | 0.00% | 0.00% | 33.33% | 0.00% | 100.00% |
| EDUG-0025 | multi_constraint | easy | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0026 | silent_omission | medium | fail | 83.33 | 0.00% | 0.00% | 33.33% | 0.00% | 100.00% |
| EDUG-0027 | numeric_fabrication | hard | fail | 93.18 | 0.00% | 9.09% | 81.82% | 0.00% | 100.00% |
| EDUG-0028 | aggregation_drift | easy | fail | 93.48 | 0.00% | 6.06% | 80.00% | 0.00% | 100.00% |
| EDUG-0029 | misconception_blindness | medium | fail | 91.67 | 0.00% | 0.00% | 66.67% | 0.00% | 100.00% |
| EDUG-0030 | multi_constraint | hard | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0031 | silent_omission | easy | fail | 66.31 | 25.00% | 4.76% | 0.00% | 0.00% | 100.00% |
| EDUG-0032 | numeric_fabrication | medium | fail | 93.75 | 0.00% | 0.00% | 75.00% | 0.00% | 100.00% |
| EDUG-0033 | aggregation_drift | hard | fail | 83.75 | 0.00% | 0.00% | 75.00% | 100.00% | 100.00% |
| EDUG-0034 | misconception_blindness | easy | fail | 91.67 | 0.00% | 0.00% | 66.67% | 0.00% | 100.00% |
| EDUG-0035 | multi_constraint | medium | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0036 | silent_omission | hard | fail | 83.33 | 0.00% | 0.00% | 33.33% | 0.00% | 100.00% |
| EDUG-0037 | numeric_fabrication | easy | fail | 82.01 | 0.00% | 13.79% | 81.82% | 100.00% | 100.00% |
| EDUG-0038 | aggregation_drift | medium | fail | 92.73 | 0.00% | 9.09% | 80.00% | 0.00% | 100.00% |
| EDUG-0039 | misconception_blindness | hard | fail | 83.21 | 14.29% | 0.00% | 50.00% | 0.00% | 100.00% |
| EDUG-0040 | multi_constraint | easy | fail | 96.88 | 0.00% | 0.00% | 87.50% | 0.00% | 100.00% |
| EDUG-0041 | silent_omission | medium | fail | 81.61 | 0.00% | 6.90% | 33.33% | 0.00% | 100.00% |
| EDUG-0042 | numeric_fabrication | hard | fail | 92.88 | 0.00% | 0.00% | 75.00% | 8.70% | 100.00% |
| EDUG-0043 | aggregation_drift | easy | fail | 78.21 | 25.00% | 7.14% | 50.00% | 0.00% | 100.00% |
| EDUG-0044 | misconception_blindness | medium | fail | 93.75 | 0.00% | 0.00% | 75.00% | 0.00% | 100.00% |
| EDUG-0045 | multi_constraint | hard | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0046 | silent_omission | easy | fail | 72.79 | 0.00% | 2.17% | 33.33% | 100.00% | 100.00% |
| EDUG-0047 | numeric_fabrication | medium | fail | 95.45 | 0.00% | 0.00% | 81.82% | 0.00% | 100.00% |
| EDUG-0048 | aggregation_drift | hard | fail | 94.26 | 0.00% | 2.94% | 80.00% | 0.00% | 100.00% |
| EDUG-0049 | misconception_blindness | easy | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0050 | multi_constraint | medium | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0051 | silent_omission | hard | fail | 82.78 | 0.00% | 2.22% | 33.33% | 0.00% | 100.00% |
| EDUG-0052 | numeric_fabrication | easy | fail | 91.45 | 0.00% | 16.00% | 81.82% | 0.00% | 100.00% |
| EDUG-0053 | aggregation_drift | medium | fail | 84.31 | 0.00% | 2.78% | 80.00% | 100.00% | 100.00% |
| EDUG-0054 | misconception_blindness | hard | fail | 82.92 | 12.50% | 20.00% | 66.67% | 0.00% | 100.00% |
| EDUG-0055 | multi_constraint | easy | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0056 | silent_omission | medium | fail | 82.66 | 0.00% | 2.70% | 33.33% | 0.00% | 100.00% |
| EDUG-0057 | numeric_fabrication | hard | fail | 91.57 | 0.00% | 5.41% | 75.00% | 8.33% | 100.00% |
| EDUG-0058 | aggregation_drift | easy | fail | 94.52 | 0.00% | 5.26% | 83.33% | 0.00% | 100.00% |
| EDUG-0059 | misconception_blindness | medium | fail | 93.75 | 0.00% | 0.00% | 75.00% | 0.00% | 100.00% |
| EDUG-0060 | multi_constraint | hard | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0061 | silent_omission | easy | fail | 82.79 | 0.00% | 2.17% | 33.33% | 0.00% | 100.00% |
| EDUG-0062 | numeric_fabrication | medium | fail | 93.75 | 0.00% | 0.00% | 75.00% | 0.00% | 100.00% |
| EDUG-0063 | aggregation_drift | hard | fail | 95.00 | 0.00% | 0.00% | 80.00% | 0.00% | 100.00% |
| EDUG-0064 | misconception_blindness | easy | fail | 91.67 | 0.00% | 0.00% | 66.67% | 0.00% | 100.00% |
| EDUG-0065 | multi_constraint | medium | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0066 | silent_omission | hard | fail | 82.75 | 0.00% | 2.33% | 33.33% | 0.00% | 100.00% |
| EDUG-0067 | numeric_fabrication | easy | fail | 93.03 | 0.00% | 4.00% | 81.82% | 14.29% | 100.00% |
| EDUG-0068 | aggregation_drift | medium | fail | 90.00 | 0.00% | 0.00% | 100.00% | 100.00% | 100.00% |
| EDUG-0069 | misconception_blindness | hard | fail | 91.67 | 0.00% | 0.00% | 66.67% | 0.00% | 100.00% |
| EDUG-0070 | multi_constraint | easy | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0071 | silent_omission | medium | fail | 72.45 | 0.00% | 7.14% | 0.00% | 7.69% | 100.00% |
| EDUG-0072 | numeric_fabrication | hard | fail | 94.10 | 0.00% | 11.11% | 87.50% | 0.00% | 100.00% |
| EDUG-0073 | aggregation_drift | easy | fail | 90.00 | 0.00% | 0.00% | 100.00% | 100.00% | 100.00% |
| EDUG-0074 | misconception_blindness | medium | fail | 81.25 | 0.00% | 0.00% | 25.00% | 0.00% | 100.00% |
| EDUG-0075 | multi_constraint | hard | fail | 95.83 | 0.00% | 0.00% | 83.33% | 0.00% | 100.00% |
| EDUG-0076 | silent_omission | easy | fail | 82.14 | 0.00% | 4.76% | 33.33% | 0.00% | 100.00% |
| EDUG-0077 | numeric_fabrication | medium | fail | 95.44 | 0.00% | 3.45% | 90.91% | 14.29% | 100.00% |
| EDUG-0078 | aggregation_drift | hard | fail | 84.27 | 25.00% | 4.35% | 71.43% | 0.00% | 100.00% |
| EDUG-0079 | misconception_blindness | easy | fail | 91.67 | 0.00% | 0.00% | 66.67% | 0.00% | 100.00% |
| EDUG-0080 | multi_constraint | medium | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0081 | silent_omission | hard | fail | 82.02 | 0.00% | 5.26% | 33.33% | 0.00% | 100.00% |
| EDUG-0082 | numeric_fabrication | easy | fail | 93.18 | 0.00% | 9.09% | 81.82% | 0.00% | 100.00% |
| EDUG-0083 | aggregation_drift | medium | fail | 82.38 | 25.00% | 7.14% | 66.67% | 0.00% | 100.00% |
| EDUG-0084 | misconception_blindness | hard | fail | 93.75 | 0.00% | 0.00% | 75.00% | 0.00% | 100.00% |
| EDUG-0085 | multi_constraint | easy | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0086 | silent_omission | medium | fail | 82.89 | 0.00% | 1.79% | 33.33% | 0.00% | 100.00% |
| EDUG-0087 | numeric_fabrication | hard | fail | 93.30 | 0.00% | 0.00% | 75.00% | 4.55% | 100.00% |
| EDUG-0088 | aggregation_drift | easy | fail | 77.22 | 33.33% | 11.11% | 60.00% | 0.00% | 100.00% |
| EDUG-0089 | misconception_blindness | medium | fail | 91.67 | 0.00% | 0.00% | 66.67% | 0.00% | 100.00% |
| EDUG-0090 | multi_constraint | hard | fail | 80.97 | 33.33% | 11.11% | 75.00% | 0.00% | 100.00% |
| EDUG-0091 | silent_omission | easy | fail | 81.67 | 0.00% | 0.00% | 66.67% | 100.00% | 100.00% |
| EDUG-0092 | numeric_fabrication | medium | fail | 79.15 | 33.33% | 3.70% | 63.64% | 8.33% | 100.00% |
| EDUG-0093 | aggregation_drift | hard | fail | 93.08 | 0.00% | 7.69% | 80.00% | 0.00% | 100.00% |
| EDUG-0094 | misconception_blindness | easy | fail | 91.67 | 0.00% | 0.00% | 66.67% | 0.00% | 100.00% |
| EDUG-0095 | multi_constraint | medium | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0096 | silent_omission | hard | fail | 80.83 | 0.00% | 10.00% | 33.33% | 0.00% | 100.00% |
| EDUG-0097 | numeric_fabrication | easy | fail | 93.75 | 0.00% | 0.00% | 75.00% | 0.00% | 100.00% |
| EDUG-0098 | aggregation_drift | medium | fail | 85.73 | 0.00% | 2.78% | 85.71% | 100.00% | 100.00% |
| EDUG-0099 | misconception_blindness | hard | fail | 83.33 | 0.00% | 0.00% | 33.33% | 0.00% | 100.00% |
| EDUG-0100 | multi_constraint | easy | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0101 | silent_omission | medium | fail | 83.33 | 0.00% | 0.00% | 33.33% | 0.00% | 100.00% |
| EDUG-0102 | numeric_fabrication | hard | fail | 94.76 | 0.00% | 2.78% | 81.82% | 0.00% | 100.00% |
| EDUG-0103 | aggregation_drift | easy | fail | 71.43 | 50.00% | 14.29% | 60.00% | 0.00% | 100.00% |
| EDUG-0104 | misconception_blindness | medium | fail | 91.67 | 0.00% | 0.00% | 66.67% | 0.00% | 100.00% |
| EDUG-0105 | multi_constraint | hard | fail | 85.00 | 25.00% | 0.00% | 70.00% | 0.00% | 100.00% |
| EDUG-0106 | silent_omission | easy | fail | 83.33 | 0.00% | 0.00% | 33.33% | 0.00% | 100.00% |
| EDUG-0107 | numeric_fabrication | medium | fail | 94.49 | 0.00% | 3.85% | 81.82% | 0.00% | 100.00% |
| EDUG-0108 | aggregation_drift | hard | fail | 94.00 | 0.00% | 4.00% | 80.00% | 0.00% | 100.00% |
| EDUG-0109 | misconception_blindness | easy | fail | 91.67 | 0.00% | 0.00% | 66.67% | 0.00% | 100.00% |
| EDUG-0110 | multi_constraint | medium | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0111 | silent_omission | hard | fail | 83.33 | 0.00% | 0.00% | 33.33% | 0.00% | 100.00% |
| EDUG-0112 | numeric_fabrication | easy | fail | 94.20 | 0.00% | 5.00% | 81.82% | 0.00% | 100.00% |
| EDUG-0113 | aggregation_drift | medium | fail | 94.14 | 0.00% | 3.45% | 80.00% | 0.00% | 100.00% |
| EDUG-0114 | misconception_blindness | hard | fail | 91.67 | 0.00% | 0.00% | 66.67% | 0.00% | 100.00% |
| EDUG-0115 | multi_constraint | easy | fail | 87.50 | 25.00% | 0.00% | 80.00% | 0.00% | 100.00% |
| EDUG-0116 | silent_omission | medium | fail | 74.09 | 0.00% | 3.64% | 0.00% | 0.00% | 100.00% |
| EDUG-0117 | numeric_fabrication | hard | fail | 60.59 | 66.67% | 10.00% | 36.36% | 10.00% | 100.00% |
| EDUG-0118 | aggregation_drift | easy | fail | 94.05 | 0.00% | 7.14% | 83.33% | 0.00% | 100.00% |
| EDUG-0119 | misconception_blindness | medium | fail | 93.75 | 0.00% | 0.00% | 75.00% | 0.00% | 100.00% |
| EDUG-0120 | multi_constraint | hard | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
