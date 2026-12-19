# Pipeline Documentation

This directory contains the ingestion, modeling, replay evaluation, statistical inference, and verification code for the PM2.5 sensor-recovery study.

## Setup and Commands

```bash
python -m venv .venv
source .venv/bin/activate   # On Windows: .venv\Scripts\activate
pip install -r code/requirements.txt
```

### Verification and Unit Tests

Check tracked file integrity from the repository root:

```bash
sha256sum -c checksums.sha256
```

After running the pipeline (which creates `code/.work/data.npz`, `tables/`, and `logs/` locally — all gitignored), run the unit tests and verification scripts:

```bash
sha256sum -c RESULTS.sha256          # from repository root
python -m unittest discover -v tests # from code/
python verify.py                     # from code/
python check_inference.py            # from code/
```

### Full Pipeline Execution

From `code/` (or via `make -C code <target>` from the root):

- `make run JOBS=4` — Runs `ingest.py`, `forecast.py`, unit tests, `tuning.py`, `scenarios.py`, `refit.py`, `decisions.py`, `evaluate.py`, and `results`.
- `make all JOBS=4` — Clears `code/.work/` and `data/processed/actions/` (`fresh`), then runs `make run`.
- `make test` — Runs unit tests in `code/tests/`.

Set `JOBS=1` to run sequentially on smaller machines. Exact floating-point outputs can vary slightly across BLAS/NumPy versions.

> **Note:** `code/Makefile` still lists `audit/locked.sha256` inside `verify`, `review.py` inside `results`, and `publication/tables.py` inside `publication`. Those targets expect removed manuscript/audit files; run `verify.py`, `check_inference.py`, and `publication/figures.py` / `publication/graphical.py` directly instead.

## Module Overview

| File | Role |
|---|---|
| `config.yaml`, `seeds.py`, `common.py` | Period cutoffs, hyperparameters, RNG seeds, paths, and array helpers |
| `ingest.py` | Downloads (if needed) and verifies the UCI zip hashes, builds the hourly PM2.5 panel, and computes eligibility counts |
| `features.py` | Block masking, single-reading reveals, local predictor features, and training-split correlations |
| `forecast.py` | Chronological histogram-tree forecasters, quantile uncertainty bounds (`0.1`, `0.9`), and query outcomes |
| `models.py` | Dense and graph neural architectures, exact finite-difference checks, Adam optimization, and seed ensembling |
| `tuning.py` | Hyperparameter search across 4 model families (12 configurations each) over 2 forward validation periods and 3 model seeds |
| `scenarios.py` | Generates blind `primary`, `partial`, `transfer`, and 16 stress-grid (`sizes × hours`) mask scenarios |
| `refit.py` | Final model fits, matched control (station loss disabled), component ablations, and fixed historical rankings |
| `decisions.py` | Deterministic policy action selection and pre-evaluation hashing (`data/processed/actions/SHA256SUMS`) |
| `evaluate.py` | Frozen-action replay across `primary`, `transfer`, and `partial`, saving `data/processed/replay_*.npz` |
| `inference.py` | Seasonal block bootstrap, pointwise and Bonferroni simultaneous intervals, p-values, and CSV output to `tables/` |
| `verify.py`, `check_inference.py` | Independent verification of action hashes, sweep selection, replay MAE/RMSE, and bootstrap inference |
| `tests/test_design.py`, `tests/test_stats.py` | Unit tests for mask invariants, eligibility boundaries, finite differences, and bootstrap mechanics |
| `publication/figures.py`, `publication/graphical.py` | Regenerates Figures 1–6 and the graphical abstract from `tables/` |

*Legacy manuscript/audit helpers:* `review.py` and the remaining scripts under `code/publication/` (`audit_pdf.py`, `check.py`, `counts.py`, `recheck.py`, `references.py`, `render.py`, `tables.py`, `trace.py`) were retained unmodified from the manuscript build and expect `manuscript/` or `audit/` files that are not part of this repository.

## Configuration and Design Summary

- **Data splits (`config.yaml`):** Cut dates `2013-03-01`, `2014-03-01`, `2014-09-01`, `2015-03-01`, `2015-09-01`, `2016-03-01`, `2017-03-01` (corresponding eligible origin counts: `7220`, `3281`, `3053`, `3460`, `3422`, `6704`).
- **Seeds (`seeds.py`):**
  - Training mask stream: `151` (plus derived stream for forecaster training)
  - Validation mask stream: `211`
  - Test mask streams: `(307, 311, 313, 317, 331)` (5 paired masks per origin)
  - Model initialization seeds: `(17, 43, 101)` (3-seed score ensemble)
  - Bootstrap seed: `991`
- **Forecasters (`config.yaml`):** Pooled absolute-loss histogram gradient-boosted trees (`max_iter=160`, `max_leaf_nodes=31`, `learning_rate=0.06`, `min_samples_leaf=60`, `l2_regularization=1.0`, `early_stopping=false`), plus `0.1`/`0.9` quantile models for uncertainty width.
- **Neural selectors (`config.yaml`):** `30` epochs, batch size `128`, widths `[32, 64]`, learning rates `[0.0005, 0.001]`, station-loss weights `[0.1, 1.0, 10.0]`, L2 penalties `[0.0, 0.0001, 0.001]`.
- **Stress grid (`config.yaml`):** Candidate set sizes `[2, 3, 4, 6]` × outage durations `[1, 6, 12, 24]` hours.
- **Inference (`config.yaml` & `check_inference.py`):** `20,000` seasonal calendar block-bootstrap draws (`QS-MAR` seasons), primary `7`-day blocks with `3`-day and `14`-day block-length sensitivity checks, and 9-comparison Bonferroni adjustment for familywise 95% intervals (`0.025 / 9`) and adjusted p-values.
