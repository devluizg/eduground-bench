# EduGround-Bench Leaderboard

| Rank | Model | Prompt Style | Cases | Strict Pass Rate | Composite Grounding Score | Silent Omission Rate | Numeric Fabrication Rate | Authoritative Fact Recall | False Alarm Rate | Misconception Recall | Strict Pass 95% CI | Composite 95% CI |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | `oracle` | `zero_shot` | 120 | 100.00% | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% | [100.00%, 100.00%] | [100.00, 100.00] |
| 2 | `gemini-2.5-flash` | `grounded_checklist` | 120 | 35.83% | 92.40 | 2.73% | 6.00% | 81.22% | 5.90% | 100.00% | [27.50%, 44.17%] | [90.89, 93.77] |
| 3 | `gemini-2.5-flash` | `zero_shot` | 120 | 28.33% | 90.09 | 6.28% | 7.30% | 76.14% | 2.37% | 100.00% | [20.00%, 36.67%] | [88.04, 91.92] |
| 4 | `nvidia/nemotron-3.5-lightning` | `zero_shot` | 120 | 5.83% | 80.19 | 15.56% | 7.76% | 54.40% | 18.08% | 100.00% | [1.67%, 10.00%] | [77.76, 82.50] |
| 5 | `heuristic-top-k` | `zero_shot` | 120 | 0.00% | 63.50 | 45.19% | 0.00% | 24.22% | 0.00% | 60.00% | [0.00%, 0.00%] | [60.82, 66.24] |
| 6 | `heuristic-ungrounded` | `zero_shot` | 120 | 0.00% | 58.52 | 41.88% | 25.00% | 25.36% | 0.00% | 60.00% | [0.00%, 0.00%] | [55.85, 61.22] |
