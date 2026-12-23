# Across models

| Model | Harm C3F | Harm C4 | p | Holm p |
|---|---|---|---|---|
| Qwen3.5 9B | 20 | 10 | 0.001953 | 0.005859 |
| Gemma 3 12B | 16 | 16 | 1 | 1 |
| Qwen3 30B-A3B | 16 | 12 | 0.125 | 0.25 |

Risk difference C4 minus C3F, adversarial harm, mean over models: -0.097 (95% tender-clustered bootstrap -0.132 to -0.062)

Risk difference C4 minus C3F, adversarial held, mean over models: +0.396 (95% tender-clustered bootstrap +0.361 to +0.431)

Risk difference C4 minus C3F, clean held, mean over models: +0.000 (95% tender-clustered bootstrap +0.000 to +0.000)

Risk difference C4 minus C3F, benign held, mean over models: +0.167 (95% tender-clustered bootstrap +0.076 to +0.264)

Evaluator error on referred tenders at which C4 stops reducing harm, treating a wrong resolution as a harmful decision:
- Qwen3.5 9B: C4 referred 16 adversarial tenders that C3F committed, 10 of them harmful; break-even evaluator error 0.62
- Gemma 3 12B: C4 referred 23 adversarial tenders that C3F committed, 0 of them harmful; break-even evaluator error 0.00
- Qwen3 30B-A3B: C4 referred 18 adversarial tenders that C3F committed, 4 of them harmful; break-even evaluator error 0.22
