# Vision on a laptop without GPU (descriptive, SQ4)

Measured 2 December 2026 on Alex's laptop (Intel i7-1165G7, 4 cores, 16 GB RAM, Windows, CPU only),
Ollama 0.40.19, model `qwen2.5vl:7b` (`vision_qwen25vl`, context 8,192 tokens). Not a counted run and
not part of F5: F5 and all stage-1 runs use the deterministic map measurements only (13 images,
54 measurements, no model readings). See the deviation log of 28 November in
`hypotheses-and-thresholds.md`.

Test: one Oss infographic (demografie_1, 3508 x 2480 px), one sample, one tile, time limit 15 minutes.
Memory logged every 10 s. The Claude app was open (about 8 GB free at the start).

| Image sent to the model | Result | Time | Values read | Flagged by the checks | Peak memory, model process | Lowest free memory |
|---|---|---|---|---|---|---|
| 1792 x 1267 px (the default of `src/imaging`) | **No answer**: the call timed out | > 600 s | – | – | 6.7 GiB | 0.6 GB |
| 896 x 633 px | **Read** | 392 s (6.5 min) | 24 | 10 | 6.9 GiB | 1.3 GB |

- "Flagged by the checks" = `imaging.vision.sanity_checks`, mostly parts of a chart that do not add up
  to about 100%. Accuracy against the gold file was not measured (the gold file is still a draft).
- While the model loaded, Windows moved memory to disk (about 140,000 to 165,000 pages per second for
  10-15 s). At 1792 px the processor then sat at 55-67% for 10 minutes without an answer.
- The model runs in a separate process, `llama-server`; memory must be measured there, not only in the
  `ollama` processes (fixed in `scripts/run_images.ps1` the same day).
- An earlier run with 3 samples at 1792 px (1 December) measured the maps and then wrote nothing for
  5 hours: consistent with these results.

Consequences:

- The app reads images at 896 px with 1 sample by default (`src/app/services.py`, `VISION_MAX_SIDE`,
  `VISION_SAMPLES`); `src/imaging` itself is unchanged.
- Vision is not in the offline package of 2 December and is not run live during the visit of
  3 December. It is shown on Alex's laptop on one infographic read in advance.
- SQ4 finding: on a 16 GB office laptop without GPU, a 7B vision model reads one infographic in about
  6.5 minutes only when the image is reduced to 896 px; at the default size it does not finish.
  Whether the smaller image costs accuracy is open (gold file, later).
