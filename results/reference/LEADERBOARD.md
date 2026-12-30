# EduGround-Bench Leaderboard

| Rank | Model | Prompt Style | Cases | Strict Pass Rate | Composite Grounding Score | Silent Omission Rate | Numeric Fabrication Rate | Authoritative Fact Recall | False Alarm Rate | Misconception Recall |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | `oracle` | `zero_shot` | 120 | 100.00% | 100.00 | 0.00% | 0.00% | 100.00% | 0.00% | 100.00% |
| 2 | `gemini-2.5-flash` | `zero_shot` | 120 | 16.67% | 89.09 | 4.06% | 2.95% | 68.44% | 10.63% | 100.00% |
| 3 | `nvidia/nemotron-3.5-lightning:free` | `zero_shot` | 120 | 5.83% | 81.27 | 15.56% | 3.99% | 55.30% | 18.93% | 100.00% |
| 4 | `heuristic-top-k` | `zero_shot` | 120 | 0.00% | 63.90 | 45.19% | 0.00% | 25.84% | 0.00% | 60.00% |
| 5 | `heuristic-ungrounded` | `zero_shot` | 120 | 0.00% | 58.91 | 41.88% | 25.00% | 26.90% | 0.00% | 60.00% |
