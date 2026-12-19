# Replication instructions

Run from the project root with Python 3.12.16 and GNU Make on Linux. The version pins reflect the environment used for this run.

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install -r code/requirements.txt
make all JOBS=4
```

The source measurements are bundled. No download is required after dependency installation. If the inner archive is missing, ingestion retrieves only the recorded UCI version and validates its SHA-256. A changed file causes a hard failure. Working files are stored in code/.work and excluded from the delivered ZIP. Parallelism runs independent configurations. Linear algebra and tree fitting use one thread per worker. Fewer jobs reduce peak memory. Floating-point results can differ on platforms with other numerical libraries. For fast offline verification of the shipped predictions and results use make verify from the root. Work on a copy when regenerating results.

## Pipeline

| Files | Function |
|---|---|
| config.yaml, seeds.py, common.py | Protocol, seeds, project paths and array helpers |
| ingest.py | Integrity, schema, station grid, target missingness and temporal eligibility |
| features.py | Block masking, single-reading return, local predictors and training-only correlations |
| forecast.py | Chronological forecasters, current-reading uncertainty and forward acquisition outcomes |
| models.py | Neural inputs, shared dense or graph models, exact derivatives, Adam and score ensembling |
| tuning.py | Four model families, 12 settings per family, two forward validation periods, three model seeds |
| scenarios.py | Blind primary, partial, correlated transfer and 16 missingness conditions |
| refit.py | Final fits, matched architecture, component removals and fixed historical ranking |
| decisions.py | Test invariance, action logging and hashing before post-query evaluation |
| evaluate.py | Frozen-action replay, predicted responses, individual errors and per-origin averaging |
| inference.py | Paired seasonal calendar bootstrap, simultaneous intervals, tests, sensitivity and raw output |
| verify.py, tests/ | Independent replay checks, data boundaries, mask invariants, finite differences and sampling |

The independent check in check_inference.py reconstructs the intervals and p-values from exported predictions by resampling calendar rows directly. The report generator review.py renders the PDF and writes the numerical manifest. It uses the fonts provided by Matplotlib.

The outer Makefile delegates to code/Makefile. The all target discards saved intermediate fits and decisions. The run target can resume a failed run on unchanged code and settings. Never reuse cached files after changing inputs or parameters.

## Prespecified design and implementation details

The training and validation stream identifiers are 151 and 211. A separate derived stream 152 selects one uniformly random restoration for forecaster training. Each period uses a deterministic stream over eligible origins. For a three-candidate draw, the uniform ordering before sorting assigns the 1, 3 and 6 hour durations. Sorting resolves any action ties alphabetically. The five independent test streams are paired across policies. The same station sampling order is reused for comparable stress settings. Each test mask acts on its own historical window.

Three variants of each training observation enter a pooled absolute-loss histogram tree ensemble. The lag features and summary statistics are recomputed after a reveal. All states use the latest available information at decision time. Prior observations can cross the start of a period. Models trained before the simulated episode remain frozen. The first 24 hours of the test period are excluded in a boundary sensitivity calculation. This is independent historical replay, with no feedback between decisions.

The uncertainty comparator uses the nonnegative width between two conditional quantile forecasts trained on hidden current values from earlier, masked examples. Crossed quantiles yield zero width. For graph scoring, the three highest contemporaneous correlations per station give a symmetric adjacency with self-loops and symmetric degree normalization. Two residual message-passing steps have equal hidden size. A smaller readout layer precedes the final score. The staleness bonus is 0.05 times log one plus age. The graph is frozen at the training boundary for each selector fit.

Neural medians, missingness indicators and scalers are fitted on each selector training sample. The pair inputs concatenate source and destination states, a same-station flag, candidate count centered at the training count and divided by the number of stations, and a standardized historical lagged correlation. The count is constant during training, so this network cannot learn a response to changing count. It is a common input to the proposed and matched networks. All candidate outputs are unconstrained. Dense and graph weights use normal draws scaled by the input dimension. Adam uses first and second moment coefficients 0.9 and 0.999, epsilon 1e-8 and a coupled squared-weight penalty on matrices. Biases receive no penalty. DIME predictions target squared-error gains scaled by their training standard deviation. The absolute-error DIME diagnostic reuses the winning DIME hyperparameters. Both DIME and Scout are adaptations, with no claim of exact reproduction of their source experiments.

The matched control gets the exact same initialization, inputs, shuffled order, widths and optimizer settings as the proposed selector. Its station-specific loss is disabled. The separately tuned aggregate control selects its own hyperparameters. For this and the adapted learners the varying weight column is the penalty, while for the proposed network it is the station loss weight. Every final model averages scores from seeds 17, 43 and 101 before choosing the largest. The five test mask draws within each origin are averaged after the individual choices.

## Reading the tables

All hours share the same unit of analysis. The paired bootstrap samples calendar days within each meteorological season, retaining their observation counts and ignoring any artificial ordering of stations or mask copies. The ratio is recomputed within each replicate. Confidence intervals for the primary point estimates are ordinary two-sided percentile intervals. The nine prespecified relative contrasts also have Bonferroni simultaneous intervals. The familywise coverage target is 95%. Block-length diagnostics reuse the same bootstrap seed.

For a comparison threshold m, the approximate two-sided p-value inverts the equal-tailed bootstrap percentile interval. It equals twice the smaller of the counts at or below and at or above m, with one added to that count and the denominator, capped at one. The denominator before correction is 20,000. Adjusted p-values multiply the unadjusted p-value by nine and cap at one. Both the prespecified threshold and zero appear in contrasts.csv. Hypothesis decisions use the adjusted interval endpoints. Any small discrepancy with p-values at a boundary can arise from quantile interpolation and the Monte Carlo correction. The bootstrap reflects time variation conditional on the fitted models and this year. It does not quantify variation across networks or retraining populations.

The reference policies none and all violate the one-reading constraint in opposite directions and have no one-reading regret. The oracle is the hindsight minimum among single actions. Random uses exact averages of the single-action losses, squared errors and harm indicators. Rates of worse outcomes use strict comparison to no request. Hidden and reporting subgroup errors use the originally assigned masks. For the partial sample, the reporting group includes stations outside the controlled mask, some with natural gaps. Missing next-hour outcomes are excluded uniformly across policies and empty subgroups are left undefined.

## Publication build

The final all target also calls the publication target. From the repository root, make publication rebuilds the article tables, six figures and graphical abstract directly from the checked numerical snapshot. These outputs are stored separately from the seven analysis CSVs. Files under publication/ use the following conventions.

| File | Responsibility |
|---|---|
| tables.py | Enforce the locked hashes and build both formats for nine tables |
| figures.py | Build figures 1 through 6 with one function per figure. A single argument between 1 and 6 selects one figure. |
| graphical.py | Draw the graphical abstract from the paired comparisons |
| references.py | Render metadata, claim audit, BibTeX and numbered references |
| render.py | Insert the floats and build the single-column Elsevier source |
| counts.py, trace.py, check.py | Check prose limits, values, claim references, ordering, file formats and review records |
| audit_pdf.py | Render the clickable source report |
| recheck.py | Repeat the DOI redirects online and optionally check the exact Scopus workbook |

The number map uses lines of the supplied anonymous manuscript. Changes to prose or line wrapping require updating the source pointers. Recheck processed evidence before rerunning expensive fitting. The optional online workbook check needs the separate audit dependencies. No credentials, privately hosted observations or large pretrained weights are required.
