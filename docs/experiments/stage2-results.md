# Stage 2 results (evidence selection, H4), commit 44def27

Numbers only. Rules: docs/experiments/hypotheses-and-thresholds.md, sections 3 and 4, and the deviation log of 7 December. Bootstrap: 2000 resamples, seed 20261126. MMD: 5 pp. Aanleiding and Aanbevelingen are not scored.

## Runs

| Condition / model | Seed | Run | Claims | U % | S % | Minutes | Peak model memory (GiB) | Failed sections |
|---|---|---|---|---|---|---|---|---|
| E2 / local_qwen7b | 42 | 20261126-001530-E2-3eb4 | 84 | 10.7 | 24.2 | 92.4 | 7.4 | 0 |
| E2 / local_qwen7b | 43 | 20261126-073724-E2-d3b3 | 87 | 4.6 | 24.6 | 80.5 | 9.5 | 0 |
| E2 / local_qwen7b | 44 | 20261126-135347-E2-8596 | 85 | 15.3 | 24.2 | 90.7 | 7.6 | 0 |
| E3 / local_qwen7b | 42 | 20261207-161153-E3-7e8f | 87 | 6.9 | 22.3 | 48.6 | 7.0 | 0 |
| E3 / local_qwen7b | 43 | 20261207-170114-E3-5445 | 79 | 7.6 | 21.5 | 49.3 | 6.6 | 0 |
| E3 / local_qwen7b | 44 | 20261207-175136-E3-3c67 | 77 | 6.5 | 19.5 | 51.0 | 6.1 | 0 |

## Pooled over the seeds

| Condition / model | Claims | U % | S % | Numbers found back | Number conflicts | Minutes (mean) | Peak model memory, max (GiB) | Failed sections |
|---|---|---|---|---|---|---|---|---|
| E2 / local_qwen7b | 256 | 10.2 | 24.3 | 69 of 213 | 0 | 87.9 | 9.5 | 0 |
| E3 / local_qwen7b | 243 | 7.0 | 21.1 | 60 of 213 | 1 | 49.6 | 7.0 | 0 |

## Differences (X minus Y, pp, with 95% interval)

| Comparison | Measure | X | Y | Difference | 95% interval | Verdict for X |
|---|---|---|---|---|---|---|
| E3 / local_qwen7b âˆ’ E2 / local_qwen7b | U | 7.0 | 10.2 | -3.2 | -9.6 to +3.2 | inconclusive |
| E3 / local_qwen7b âˆ’ E2 / local_qwen7b | S | 21.1 | 24.3 | -3.3 | -6.5 to -0.1 | inconclusive |
| E3 / local_qwen7b âˆ’ E2 / local_qwen7b | found back | 28.2 | 32.4 | -4.2 | -8.3 to -0.5 | inconclusive |
| E3 / local_qwen7b âˆ’ E2 / local_qwen7b | number conflicts (count) | 1 | 0 | +1 | â€“ | â€“ |

## Stage 2 winner by the pre-registered rule

- U within the MMD of the lowest U: E2 / local_qwen7b, E3 / local_qwen7b
- highest S among these: E2 / local_qwen7b; within the MMD of it on both U and S: E2 / local_qwen7b, E3 / local_qwen7b
- **winner: E3 / local_qwen7b** (the fastest of the tied conditions)

S uses the word-overlap scorer (kappa 0.38 on developer labels): provisional until a scorer reaches 0.61.
