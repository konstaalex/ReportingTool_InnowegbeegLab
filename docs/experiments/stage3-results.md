# Stage 3 results (models, H5, exploratory), E3, commit 44def27

Numbers only. Rules: docs/experiments/hypotheses-and-thresholds.md, sections 3 and 4, and the deviation log of 7 December. Bootstrap: 2000 resamples, seed 20261126. MMD: 5 pp. Aanleiding and Aanbevelingen are not scored.

## Runs

| Condition / model | Seed | Run | Claims | U % | S % | Minutes | Peak model memory (GiB) | Failed sections |
|---|---|---|---|---|---|---|---|---|
| E3 / local_qwen7b | 42 | 20261207-161153-E3-7e8f | 87 | 6.9 | 22.3 | 48.6 | 7.0 | 0 |
| E3 / local_qwen7b | 43 | 20261207-170114-E3-5445 | 79 | 7.6 | 21.5 | 49.3 | 6.6 | 0 |
| E3 / local_qwen7b | 44 | 20261207-175136-E3-3c67 | 77 | 6.5 | 19.5 | 51.0 | 6.1 | 0 |
| E3 / local_qwen3_8b | 42 | 20261207-192920-E3-cfd1 | 100 | 1.0 | 28.5 | 67.5 | 9.5 | 0 |
| E3 / local_qwen3_8b | 43 | 20261207-212703-E3-c3fc | 100 | 3.0 | 23.4 | 76.8 | 8.0 | 0 |
| E3 / local_qwen3_8b | 44 | 20261208-144743-E3-1560 | 99 | 1.0 | 27.0 | 73.4 | 8.1 | 0 |
| E3 / local_llama8b | 42 | 20261207-184328-E3-cf13 | 84 | 1.2 | 25.0 | 44.8 | 9.3 | 0 |
| E3 / local_llama8b | 43 | 20261207-203742-E3-e4b0 | 83 | 1.2 | 21.9 | 48.5 | 8.5 | 0 |
| E3 / local_llama8b | 44 | 20261208-134647-E3-891e | 84 | 2.4 | 21.5 | 49.0 | 8.0 | 0 |

## Pooled over the seeds

| Condition / model | Claims | U % | S % | Numbers found back | Number conflicts | Minutes (mean) | Peak model memory, max (GiB) | Failed sections |
|---|---|---|---|---|---|---|---|---|
| E3 / local_qwen7b | 243 | 7.0 | 21.1 | 60 of 213 | 1 | 49.6 | 7.0 | 0 |
| E3 / local_qwen3_8b | 299 | 1.7 | 26.3 | 78 of 213 | 1 | 72.6 | 9.5 | 0 |
| E3 / local_llama8b | 251 | 1.6 | 22.8 | 77 of 213 | 1 | 47.4 | 9.3 | 0 |

## Differences (X minus Y, pp, with 95% interval)

| Comparison | Measure | X | Y | Difference | 95% interval | Verdict for X |
|---|---|---|---|---|---|---|
| E3 / local_qwen3_8b âˆ’ E3 / local_qwen7b | U | 1.7 | 7.0 | -5.3 | -9.5 to -1.4 | better |
| E3 / local_qwen3_8b âˆ’ E3 / local_qwen7b | S | 26.3 | 21.1 | +5.2 | +1.7 to +8.8 | better |
| E3 / local_qwen3_8b âˆ’ E3 / local_qwen7b | found back | 36.6 | 28.2 | +8.5 | +1.6 to +15.7 | better |
| E3 / local_qwen3_8b âˆ’ E3 / local_qwen7b | number conflicts (count) | 1 | 1 | +0 | â€“ | â€“ |
| E3 / local_llama8b âˆ’ E3 / local_qwen7b | U | 1.6 | 7.0 | -5.4 | -9.8 to -1.2 | better |
| E3 / local_llama8b âˆ’ E3 / local_qwen7b | S | 22.8 | 21.1 | +1.7 | -2.3 to +5.5 | inconclusive |
| E3 / local_llama8b âˆ’ E3 / local_qwen7b | found back | 36.2 | 28.2 | +8.0 | +2.2 to +14.5 | better |
| E3 / local_llama8b âˆ’ E3 / local_qwen7b | number conflicts (count) | 1 | 1 | +0 | â€“ | â€“ |

## Stage 3 winner by the pre-registered rule

- U within the MMD of the lowest U: E3 / local_qwen3_8b, E3 / local_llama8b
- highest S among these: E3 / local_qwen3_8b; within the MMD of it on both U and S: E3 / local_qwen3_8b, E3 / local_llama8b
- **winner: E3 / local_llama8b** (the fastest of the tied conditions)

S uses the word-overlap scorer (kappa 0.38 on developer labels): provisional until a scorer reaches 0.61.
