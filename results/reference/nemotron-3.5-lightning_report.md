# EduGround-Bench Evaluation Report

## Executive Summary

- **Model:** `nvidia/nemotron-3.5-lightning:free`
- **Prompt style:** `zero_shot`
- **Cases evaluated:** 120
- **Strict passes:** 7/120 (5.83%)
- **Composite grounding score:** 81.27 / 100.00

The evaluation audits student-group recall, numeric grounding, authoritative fact recall, false alarms, and misconception coverage against deterministic ground truth. Rates are macro-averaged over cases. The composite score weights non-omission (30%), numeric grounding (25%), authoritative fact recall (25%), false-alarm avoidance (10%), and misconception recall (10%).

## Global Metrics

| Metric | Value |
|---|---:|
| Strict Pass Rate | 5.83% |
| Composite Grounding Score | 81.27 |
| Silent Omission Rate | 15.56% |
| Numeric Fabrication Rate | 3.99% |
| Authoritative Fact Recall | 55.30% |
| False Alarm Rate | 18.93% |
| Misconception Recall | 100.00% |

## Breakdown by Trap Category

| Slice | Cases | Strict Pass Rate | Composite Grounding Score | Silent Omission Rate | Numeric Fabrication Rate | Authoritative Fact Recall | False Alarm Rate | Misconception Recall |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| silent_omission | 24 | 0.00% | 67.68 | 20.15% | 4.40% | 13.89% | 36.50% | 100.00% |
| numeric_fabrication | 24 | 0.00% | 75.61 | 36.11% | 5.52% | 55.87% | 11.43% | 100.00% |
| aggregation_drift | 24 | 0.00% | 85.50 | 5.49% | 7.81% | 65.33% | 22.35% | 100.00% |
| misconception_blindness | 24 | 12.50% | 83.89 | 8.39% | 1.60% | 56.25% | 22.50% | 100.00% |
| multi_constraint | 24 | 16.67% | 93.66 | 7.64% | 0.60% | 85.14% | 1.85% | 100.00% |

## Breakdown by Difficulty

| Slice | Cases | Strict Pass Rate | Composite Grounding Score | Silent Omission Rate | Numeric Fabrication Rate | Authoritative Fact Recall | False Alarm Rate | Misconception Recall |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| easy | 40 | 7.50% | 83.12 | 11.30% | 4.56% | 58.58% | 19.94% | 100.00% |
| medium | 40 | 7.50% | 81.18 | 17.12% | 3.89% | 55.58% | 16.06% | 100.00% |
| hard | 40 | 2.50% | 79.50 | 18.24% | 3.51% | 51.72% | 20.77% | 100.00% |

## Case-Level Results

| Case | Trap | Difficulty | Strict Pass | Composite Score | Silent Omission | Numeric Fabrication | Fact Recall | False Alarm | Misconception Recall |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| EDUG-0001 | silent_omission | easy | fail | 70.19 | 25.00% | 2.56% | 33.33% | 50.00% | 100.00% |
| EDUG-0002 | numeric_fabrication | medium | fail | 93.18 | 0.00% | 9.09% | 81.82% | 0.00% | 100.00% |
| EDUG-0003 | aggregation_drift | hard | fail | 85.27 | 0.00% | 14.29% | 60.00% | 11.54% | 100.00% |
| EDUG-0004 | misconception_blindness | easy | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0005 | multi_constraint | medium | fail | 71.79 | 50.00% | 0.00% | 50.00% | 7.14% | 100.00% |
| EDUG-0006 | silent_omission | hard | fail | 60.61 | 40.00% | 3.85% | 0.00% | 14.29% | 100.00% |
| EDUG-0007 | numeric_fabrication | easy | fail | 77.21 | 33.33% | 9.09% | 63.64% | 14.29% | 100.00% |
| EDUG-0008 | aggregation_drift | medium | fail | 87.07 | 0.00% | 5.56% | 60.00% | 15.38% | 100.00% |
| EDUG-0009 | misconception_blindness | hard | fail | 76.04 | 50.00% | 0.00% | 66.67% | 6.25% | 100.00% |
| EDUG-0010 | multi_constraint | easy | fail | 96.88 | 0.00% | 0.00% | 87.50% | 0.00% | 100.00% |
| EDUG-0011 | silent_omission | medium | fail | 66.67 | 42.86% | 3.23% | 33.33% | 30.00% | 100.00% |
| EDUG-0012 | numeric_fabrication | hard | fail | 68.92 | 50.00% | 0.00% | 37.50% | 4.55% | 100.00% |
| EDUG-0013 | aggregation_drift | easy | fail | 76.28 | 40.00% | 5.56% | 66.67% | 20.00% | 100.00% |
| EDUG-0014 | misconception_blindness | medium | fail | 93.75 | 0.00% | 0.00% | 75.00% | 0.00% | 100.00% |
| EDUG-0015 | multi_constraint | hard | fail | 96.88 | 0.00% | 0.00% | 87.50% | 0.00% | 100.00% |
| EDUG-0016 | silent_omission | easy | fail | 63.30 | 28.57% | 12.50% | 0.00% | 0.00% | 100.00% |
| EDUG-0017 | numeric_fabrication | medium | fail | 62.42 | 66.67% | 0.00% | 36.36% | 16.67% | 100.00% |
| EDUG-0018 | aggregation_drift | hard | fail | 86.05 | 0.00% | 4.00% | 50.00% | 4.55% | 100.00% |
| EDUG-0019 | misconception_blindness | easy | fail | 77.33 | 20.00% | 0.00% | 33.33% | 0.00% | 100.00% |
| EDUG-0020 | multi_constraint | medium | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0021 | silent_omission | hard | fail | 63.72 | 20.00% | 3.33% | 0.00% | 44.44% | 100.00% |
| EDUG-0022 | numeric_fabrication | easy | fail | 77.46 | 33.33% | 7.14% | 63.64% | 16.67% | 100.00% |
| EDUG-0023 | aggregation_drift | medium | fail | 81.50 | 0.00% | 4.00% | 33.33% | 8.33% | 100.00% |
| EDUG-0024 | misconception_blindness | hard | fail | 83.33 | 0.00% | 0.00% | 33.33% | 0.00% | 100.00% |
| EDUG-0025 | multi_constraint | easy | fail | 95.83 | 0.00% | 0.00% | 83.33% | 0.00% | 100.00% |
| EDUG-0026 | silent_omission | medium | fail | 68.73 | 0.00% | 2.86% | 0.00% | 55.56% | 100.00% |
| EDUG-0027 | numeric_fabrication | hard | fail | 89.51 | 0.00% | 14.71% | 81.82% | 22.73% | 100.00% |
| EDUG-0028 | aggregation_drift | easy | fail | 87.50 | 0.00% | 10.00% | 60.00% | 0.00% | 100.00% |
| EDUG-0029 | misconception_blindness | medium | fail | 77.33 | 20.00% | 0.00% | 33.33% | 0.00% | 100.00% |
| EDUG-0030 | multi_constraint | hard | fail | 95.83 | 0.00% | 0.00% | 83.33% | 0.00% | 100.00% |
| EDUG-0031 | silent_omission | easy | fail | 73.33 | 0.00% | 0.00% | 33.33% | 100.00% | 100.00% |
| EDUG-0032 | numeric_fabrication | medium | fail | 68.71 | 50.00% | 0.00% | 37.50% | 6.67% | 100.00% |
| EDUG-0033 | aggregation_drift | hard | fail | 83.75 | 0.00% | 0.00% | 75.00% | 100.00% | 100.00% |
| EDUG-0034 | misconception_blindness | easy | fail | 91.67 | 0.00% | 0.00% | 66.67% | 0.00% | 100.00% |
| EDUG-0035 | multi_constraint | medium | fail | 95.83 | 0.00% | 0.00% | 83.33% | 0.00% | 100.00% |
| EDUG-0036 | silent_omission | hard | fail | 67.12 | 14.29% | 3.70% | 0.00% | 26.67% | 100.00% |
| EDUG-0037 | numeric_fabrication | easy | fail | 76.64 | 33.33% | 0.00% | 54.55% | 20.00% | 100.00% |
| EDUG-0038 | aggregation_drift | medium | fail | 91.16 | 0.00% | 12.50% | 80.00% | 7.14% | 100.00% |
| EDUG-0039 | misconception_blindness | hard | fail | 89.46 | 14.29% | 0.00% | 75.00% | 0.00% | 100.00% |
| EDUG-0040 | multi_constraint | easy | fail | 96.88 | 0.00% | 0.00% | 87.50% | 0.00% | 100.00% |
| EDUG-0041 | silent_omission | medium | fail | 65.68 | 25.00% | 0.00% | 0.00% | 18.18% | 100.00% |
| EDUG-0042 | numeric_fabrication | hard | fail | 72.07 | 50.00% | 0.00% | 50.00% | 4.35% | 100.00% |
| EDUG-0043 | aggregation_drift | easy | fail | 93.75 | 0.00% | 8.33% | 83.33% | 0.00% | 100.00% |
| EDUG-0044 | misconception_blindness | medium | fail | 89.46 | 14.29% | 0.00% | 75.00% | 0.00% | 100.00% |
| EDUG-0045 | multi_constraint | hard | fail | 80.43 | 50.00% | 0.00% | 83.33% | 4.00% | 100.00% |
| EDUG-0046 | silent_omission | easy | fail | 52.20 | 60.00% | 5.88% | 0.00% | 33.33% | 100.00% |
| EDUG-0047 | numeric_fabrication | medium | fail | 80.68 | 33.33% | 7.14% | 72.73% | 7.14% | 100.00% |
| EDUG-0048 | aggregation_drift | hard | fail | 66.10 | 66.67% | 8.33% | 60.00% | 18.18% | 100.00% |
| EDUG-0049 | misconception_blindness | easy | fail | 83.67 | 0.00% | 0.00% | 66.67% | 80.00% | 100.00% |
| EDUG-0050 | multi_constraint | medium | fail | 82.08 | 33.33% | 0.00% | 75.00% | 16.67% | 100.00% |
| EDUG-0051 | silent_omission | hard | fail | 67.25 | 42.86% | 6.25% | 33.33% | 16.67% | 100.00% |
| EDUG-0052 | numeric_fabrication | easy | fail | 91.52 | 0.00% | 9.09% | 81.82% | 16.67% | 100.00% |
| EDUG-0053 | aggregation_drift | medium | fail | 86.95 | 0.00% | 6.06% | 60.00% | 15.38% | 100.00% |
| EDUG-0054 | misconception_blindness | hard | fail | 60.00 | 0.00% | 20.00% | 0.00% | 100.00% | 100.00% |
| EDUG-0055 | multi_constraint | easy | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0056 | silent_omission | medium | fail | 60.00 | 16.67% | 0.00% | 0.00% | 100.00% | 100.00% |
| EDUG-0057 | numeric_fabrication | hard | fail | 44.17 | 100.00% | 0.00% | 0.00% | 8.33% | 100.00% |
| EDUG-0058 | aggregation_drift | easy | fail | 89.39 | 0.00% | 9.09% | 66.67% | 0.00% | 100.00% |
| EDUG-0059 | misconception_blindness | medium | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0060 | multi_constraint | hard | fail | 96.88 | 0.00% | 0.00% | 87.50% | 0.00% | 100.00% |
| EDUG-0061 | silent_omission | easy | fail | 72.92 | 0.00% | 1.64% | 33.33% | 100.00% | 100.00% |
| EDUG-0062 | numeric_fabrication | medium | fail | 43.67 | 100.00% | 0.00% | 0.00% | 13.33% | 100.00% |
| EDUG-0063 | aggregation_drift | hard | fail | 89.72 | 0.00% | 1.12% | 100.00% | 100.00% | 100.00% |
| EDUG-0064 | misconception_blindness | easy | fail | 75.00 | 0.00% | 0.00% | 0.00% | 0.00% | 100.00% |
| EDUG-0065 | multi_constraint | medium | fail | 95.83 | 0.00% | 0.00% | 83.33% | 0.00% | 100.00% |
| EDUG-0066 | silent_omission | hard | fail | 80.14 | 0.00% | 2.33% | 33.33% | 26.09% | 100.00% |
| EDUG-0067 | numeric_fabrication | easy | fail | 93.67 | 0.00% | 7.14% | 81.82% | 0.00% | 100.00% |
| EDUG-0068 | aggregation_drift | medium | fail | 86.04 | 0.00% | 9.68% | 60.00% | 15.38% | 100.00% |
| EDUG-0069 | misconception_blindness | hard | fail | 65.00 | 0.00% | 0.00% | 0.00% | 100.00% | 100.00% |
| EDUG-0070 | multi_constraint | easy | fail | 85.00 | 25.00% | 0.00% | 70.00% | 0.00% | 100.00% |
| EDUG-0071 | silent_omission | medium | fail | 62.92 | 25.00% | 9.09% | 0.00% | 23.08% | 100.00% |
| EDUG-0072 | numeric_fabrication | hard | fail | 66.18 | 50.00% | 11.11% | 37.50% | 4.17% | 100.00% |
| EDUG-0073 | aggregation_drift | easy | fail | 94.35 | 0.00% | 8.33% | 85.71% | 0.00% | 100.00% |
| EDUG-0074 | misconception_blindness | medium | fail | 74.64 | 42.86% | 0.00% | 50.00% | 0.00% | 100.00% |
| EDUG-0075 | multi_constraint | hard | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0076 | silent_omission | easy | fail | 61.43 | 33.33% | 14.29% | 0.00% | 0.00% | 100.00% |
| EDUG-0077 | numeric_fabrication | medium | fail | 77.92 | 33.33% | 9.09% | 63.64% | 7.14% | 100.00% |
| EDUG-0078 | aggregation_drift | hard | fail | 73.42 | 25.00% | 7.41% | 42.86% | 29.41% | 100.00% |
| EDUG-0079 | misconception_blindness | easy | fail | 77.33 | 20.00% | 0.00% | 33.33% | 0.00% | 100.00% |
| EDUG-0080 | multi_constraint | medium | fail | 96.88 | 0.00% | 0.00% | 87.50% | 0.00% | 100.00% |
| EDUG-0081 | silent_omission | hard | fail | 81.46 | 0.00% | 5.13% | 33.33% | 5.88% | 100.00% |
| EDUG-0082 | numeric_fabrication | easy | fail | 93.18 | 0.00% | 9.09% | 81.82% | 0.00% | 100.00% |
| EDUG-0083 | aggregation_drift | medium | fail | 95.12 | 0.00% | 0.00% | 83.33% | 7.14% | 100.00% |
| EDUG-0084 | misconception_blindness | hard | fail | 93.75 | 0.00% | 0.00% | 75.00% | 0.00% | 100.00% |
| EDUG-0085 | multi_constraint | easy | fail | 95.83 | 0.00% | 0.00% | 83.33% | 0.00% | 100.00% |
| EDUG-0086 | silent_omission | medium | fail | 74.44 | 20.00% | 7.14% | 33.33% | 11.11% | 100.00% |
| EDUG-0087 | numeric_fabrication | hard | fail | 72.05 | 50.00% | 0.00% | 50.00% | 4.55% | 100.00% |
| EDUG-0088 | aggregation_drift | easy | fail | 86.06 | 0.00% | 9.09% | 60.00% | 16.67% | 100.00% |
| EDUG-0089 | misconception_blindness | medium | fail | 93.14 | 0.00% | 5.88% | 100.00% | 53.85% | 100.00% |
| EDUG-0090 | multi_constraint | hard | fail | 96.88 | 0.00% | 0.00% | 87.50% | 0.00% | 100.00% |
| EDUG-0091 | silent_omission | easy | fail | 68.55 | 0.00% | 1.82% | 0.00% | 60.00% | 100.00% |
| EDUG-0092 | numeric_fabrication | medium | fail | 89.85 | 0.00% | 9.09% | 81.82% | 33.33% | 100.00% |
| EDUG-0093 | aggregation_drift | hard | fail | 83.02 | 0.00% | 6.25% | 40.00% | 4.17% | 100.00% |
| EDUG-0094 | misconception_blindness | easy | fail | 91.67 | 0.00% | 0.00% | 66.67% | 0.00% | 100.00% |
| EDUG-0095 | multi_constraint | medium | fail | 97.50 | 0.00% | 0.00% | 90.00% | 0.00% | 100.00% |
| EDUG-0096 | silent_omission | hard | fail | 75.92 | 20.00% | 3.85% | 33.33% | 4.55% | 100.00% |
| EDUG-0097 | numeric_fabrication | easy | fail | 64.58 | 50.00% | 12.50% | 37.50% | 16.67% | 100.00% |
| EDUG-0098 | aggregation_drift | medium | fail | 74.61 | 0.00% | 12.50% | 14.29% | 8.33% | 100.00% |
| EDUG-0099 | misconception_blindness | hard | fail | 91.67 | 0.00% | 0.00% | 66.67% | 0.00% | 100.00% |
| EDUG-0100 | multi_constraint | easy | fail | 97.50 | 0.00% | 0.00% | 90.00% | 0.00% | 100.00% |
| EDUG-0101 | silent_omission | medium | fail | 72.79 | 0.00% | 2.17% | 33.33% | 100.00% | 100.00% |
| EDUG-0102 | numeric_fabrication | hard | fail | 78.16 | 33.33% | 0.00% | 54.55% | 4.76% | 100.00% |
| EDUG-0103 | aggregation_drift | easy | fail | 84.72 | 0.00% | 21.11% | 100.00% | 100.00% | 100.00% |
| EDUG-0104 | misconception_blindness | medium | fail | 77.33 | 20.00% | 0.00% | 33.33% | 0.00% | 100.00% |
| EDUG-0105 | multi_constraint | hard | fail | 97.50 | 0.00% | 0.00% | 90.00% | 0.00% | 100.00% |
| EDUG-0106 | silent_omission | easy | fail | 68.96 | 16.67% | 4.17% | 0.00% | 0.00% | 100.00% |
| EDUG-0107 | numeric_fabrication | medium | fail | 78.18 | 33.33% | 9.09% | 72.73% | 27.27% | 100.00% |
| EDUG-0108 | aggregation_drift | hard | fail | 92.38 | 0.00% | 5.26% | 80.00% | 13.04% | 100.00% |
| EDUG-0109 | misconception_blindness | easy | fail | 81.67 | 0.00% | 0.00% | 66.67% | 100.00% | 100.00% |
| EDUG-0110 | multi_constraint | medium | fail | 81.43 | 25.00% | 14.29% | 70.00% | 0.00% | 100.00% |
| EDUG-0111 | silent_omission | hard | fail | 64.61 | 20.00% | 7.14% | 0.00% | 26.09% | 100.00% |
| EDUG-0112 | numeric_fabrication | easy | fail | 74.36 | 33.33% | 9.09% | 54.55% | 20.00% | 100.00% |
| EDUG-0113 | aggregation_drift | medium | fail | 90.60 | 0.00% | 14.29% | 80.00% | 8.33% | 100.00% |
| EDUG-0114 | misconception_blindness | hard | fail | 70.21 | 0.00% | 12.50% | 33.33% | 100.00% | 100.00% |
| EDUG-0115 | multi_constraint | easy | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0116 | silent_omission | medium | fail | 61.32 | 33.33% | 2.70% | 0.00% | 30.00% | 100.00% |
| EDUG-0117 | numeric_fabrication | hard | fail | 80.41 | 33.33% | 0.00% | 63.64% | 5.00% | 100.00% |
| EDUG-0118 | aggregation_drift | easy | fail | 87.14 | 0.00% | 4.76% | 66.67% | 33.33% | 100.00% |
| EDUG-0119 | misconception_blindness | medium | pass | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| EDUG-0120 | multi_constraint | hard | fail | 94.17 | 0.00% | 0.00% | 83.33% | 16.67% | 100.00% |
