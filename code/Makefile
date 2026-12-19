SHELL := /bin/bash
.SHELLFLAGS := -e -o pipefail -c
PYTHON ?= python
export OPENBLAS_NUM_THREADS := 1
export MKL_NUM_THREADS := 1
export OMP_NUM_THREADS := 1
export PYTHONUNBUFFERED := 1
export PYTHONHASHSEED := 0
export JOBS ?= 4
.PHONY: all run test results fresh verify
all: fresh
	$(MAKE) run
fresh:
	mkdir -p ../logs ../tables ../figures ../data/processed/actions .work
	rm -f .work/*.joblib .work/*.npz ../data/processed/actions/{*.npz,SHA256SUMS}
run:
	$(PYTHON) ingest.py | tee ../logs/ingest.txt
	$(PYTHON) forecast.py | tee ../logs/forecast.txt
	$(MAKE) test
	$(PYTHON) tuning.py | tee ../logs/validation.txt
	$(PYTHON) scenarios.py | tee ../logs/masks.txt
	$(PYTHON) refit.py | tee ../logs/refit.txt
	$(PYTHON) decisions.py | tee ../logs/decisions.txt
	$(PYTHON) evaluate.py | tee ../logs/evaluation.txt
	$(MAKE) results
test:
	$(PYTHON) -m unittest discover -v tests 2>&1 | tee ../logs/unit.txt
results:
	$(PYTHON) inference.py | tee ../logs/metrics.txt
	$(PYTHON) verify.py | tee ../logs/checks.txt
	$(PYTHON) check_inference.py | tee ../logs/interval_check.txt
	$(PYTHON) review.py | tee ../logs/snapshot.txt
	$(MAKE) publication
verify:
	cd .. && sha256sum -c RESULTS.sha256
	$(PYTHON) verify.py
	$(PYTHON) check_inference.py
	cd .. && sha256sum -c audit/locked.sha256
.PHONY: publication
publication:
	$(PYTHON) publication/tables.py
	$(PYTHON) publication/figures.py
	$(PYTHON) publication/graphical.py
