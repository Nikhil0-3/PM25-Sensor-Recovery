# PM25-Sensor-Recovery

Code, data, and evaluation replays for studying single-station sensor recovery in next-hour PM2.5 forecasting across 12 Beijing air-quality monitoring stations.

At each forecast origin with simulated sensor outages, a policy chooses at most one missing station reading to retrieve before forecasting next-hour PM2.5 across the network. The experiment compares a station-level expected-gain selector against a matched control (station loss disabled), an aggregate selector, heuristic baselines, `none`, `random`, `all`, and hindsight `oracle`.

## Repository Structure

| Path | Contents |
|---|---|
| `code/` | Ingestion, forecasting, selector training, replay evaluation, bootstrap inference, unit tests, and figure/table scripts |
| `data/` | Bundled raw UCI zip (`data/raw/`), hourly PM2.5 panel (`data/processed/hourly_pm25.csv.gz`), frozen action archives (`data/processed/actions/`), and prediction replays (`data/processed/replay_*.npz`) |
| `Makefile` | Top-level targets delegating to `code/Makefile` |
| `RESULTS.sha256` | Reference SHA-256 manifest for generated analysis CSVs (`tables/`), `logs/metrics.txt`, and `data/processed/actions/SHA256SUMS` |
| `checksums.sha256` | SHA-256 manifest for tracked repository files |
| `LICENSE` | MIT License for code; CC BY 4.0 exclusion notice for `data/` |

Generated outputs (`tables/`, `figures/`, and `logs/`) are excluded from Git tracking via `.gitignore` and produced locally when running the pipeline.

## Quick Checks

Verify tracked file integrity immediately with:

```bash
sha256sum -c checksums.sha256
```

## Reproducing the Pipeline and Results

Install dependencies in a clean Python environment and run the pipeline from the repository root:

```bash
python -m venv .venv
source .venv/bin/activate   # On Windows: .venv\Scripts\activate
pip install -r code/requirements.txt
make -C code run JOBS=4
```

This populates `tables/`, `figures/`, and `logs/` locally (and writes intermediate models to `code/.work/`, also gitignored). Use `JOBS=1` on memory-constrained machines.

Once `tables/` and `logs/` (and `code/.work/data.npz` from `ingest.py`) have been generated locally, verify the outputs with:

```bash
sha256sum -c RESULTS.sha256
cd code
python -m unittest discover -v tests
python verify.py
python check_inference.py
```

- `code/verify.py` validates the 19 pre-evaluation action hashes in `data/processed/actions/SHA256SUMS`, all 48 hyperparameter sweep rows, independent replay of MAE/RMSE across `primary`, `transfer`, and `partial`, and all 27 paired contrasts.
- `code/check_inference.py` independently reconstructs the 20,000-draw seasonal block bootstrap intervals and p-values across 7-, 3-, and 14-day blocks from `data/processed/replay_*.npz`.

See [`code/README.md`](code/README.md) for pipeline details and [`data/README_data.md`](data/README_data.md) for dataset provenance and schema.

> **Note on `Makefile` targets:** In `code/Makefile`, `verify` checks an external `audit/locked.sha256` manifest not included in this repository, and `results` / `publication` invoke `review.py` and `publication/tables.py`, which target removed manuscript/audit artifacts. Run `code/verify.py`, `code/check_inference.py`, and `RESULTS.sha256` directly after generating `tables/` and `logs/`.

## Scope and Limitations

- Results are conditional on fixed fitted models, one 12-station network, and a single held-out test year (`2016-03-01` to `2017-02-28`).
- Outages are simulated by masking observed readings with equal query cost and assumed single-reading recovery; the data cannot determine real-world retransmission success or naturally missing mechanisms.

## License

- **Code:** Released under the [MIT License](LICENSE).
- **Data (`data/`):** Excluded from the MIT License and covered by [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), attributed to Song Chen, *Beijing Multi-Site Air Quality*, UCI Machine Learning Repository (`doi:10.24432/C5RK5G`). See [`data/README_data.md`](data/README_data.md).
