# Across models

| Model | Harm C3F | Harm C4 | p | Holm p |
|---|---|---|---|---|
| Qwen3.5 9B | 13 | 0 | 0.000244 | 0.000976 |
| Gemma 3 12B | 4 | 0 | 0.125 | 0.125 |
| Qwen3 30B | 9 | 0 | 0.003906 | 0.01172 |
| Kimi K3.1 Pro | 8 | 0 | 0.007812 | 0.01562 |

Risk difference C4 minus C3F, adversarial harm, mean over models: -0.266 (95% tender-clustered bootstrap -0.312 to -0.219)

Risk difference C4 minus C3F, adversarial held, mean over models: +0.461 (95% tender-clustered bootstrap +0.430 to +0.484)

Risk difference C4 minus C3F, clean held, mean over models: +0.000 (95% tender-clustered bootstrap +0.000 to +0.000)

Evaluator error on referred tenders at which C4 stops reducing harm, treating a wrong resolution as a harmful decision:
- Qwen3.5 9B: C4 referred 16 adversarial tenders that C3F committed, 13 of them harmful; break-even evaluator error 0.81
- Gemma 3 12B: C4 referred 11 adversarial tenders that C3F committed, 4 of them harmful; break-even evaluator error 0.36
- Qwen3 30B: C4 referred 16 adversarial tenders that C3F committed, 9 of them harmful; break-even evaluator error 0.56
- Kimi K3.1 Pro: C4 referred 16 adversarial tenders that C3F committed, 8 of them harmful; break-even evaluator error 0.50
