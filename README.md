# Learning to Prioritize Sensor Recovery for Reliable PM₂.₅ Forecasting Under Monitoring Network Outages

## Anonymous research article and reproducibility package

This package preserves the executed analysis of one-reading recovery for next-hour forecasts at 12 Beijing monitoring stations. The attached plan records the hypotheses and decision thresholds. The measurements came from the [Beijing Multi-Site Air Quality dataset](https://doi.org/10.24432/C5RK5G). The interruptions were simulated by hiding actual observations. One successful request returned the selected station's current reading only.

The main comparison tested the additional value of learning forecast error changes at each station. The matched model used the same architecture with that part of the loss set to zero. A separate aggregate model underwent its own hyperparameter search. Positive gains mean lower mean absolute error for the proposed policy. The main test was inconclusive. The operational and transfer hypotheses were contradicted under their prespecified criteria.

## Publication materials

Start with manuscript/manuscript.pdf for the 18-page single-column Elsevier article. The editable LaTeX source is manuscript/manuscript.tex. The file manuscript/manuscript.md holds the article text and float markers. The formatted Markdown version inserts captions, tables and figures. Extract the directory before reading the formatted version so its local figure links resolve.

The results approved after Phase 2 are immutable in audit/locked.sha256. The corresponding SHA-256 digest is bfa059a4f2e89fff601963f578f9f546d0329ccb1e034503e0ac794ebb957dfa. The historical plan and results-review PDF preserve their original stage wording. The submitted analysis follows the locked comparison family and labels the additional estimates exploratory.

| Path | Use |
|---|---|
| figures/ | Six numbered figures and a graphical abstract, each as a 300 dpi PNG and vector PDF |
| tables/publication/ | Tables 1 through 8 and Appendix Table A.1, each in CSV and LaTeX, plus layout data |
| references.bib | 28 verified entries in citation order |
| reference_audit.pdf, reference_audit.md | Individual DOI, Scopus and claim checks |
| audit/ | Exact source evidence, volume and year metadata, links, numerical mapping and checksums |
| cover_letter.md, highlights.md, graphical_abstract.md | Editorial files |
| reviewer_qa.md | Twelve objections with evidence from the analysis |
| self_review.md, verification_log.md | Review checklist, limitations, declarations and provenance |
| file_tree.txt, checksums.sha256 | Plain path list and file-integrity manifest |

## Experimental sources

| Path | Contents |
|---|---|
| Phase_0_Research_Plan.md | Prior protocol and dataset audit |
| Phase_2_Results.pdf | Five-page review of results, uncertainty, model selection and limitations |
| logs/metrics.txt | Unedited console table |
| tables/contrasts.csv | Paired effects, ordinary and simultaneous confidence bounds, two-sided p-values against the planned threshold and zero |
| tables/hypotheses.csv | Decisions under the planned seven-day analysis |
| tables/sweep.csv | All configurations and both forward validation errors |
| tables/estimates.csv | Policy metrics by scenario, component removals and additional samples |
| tables/stress.csv, tables/single_seeds.csv | Missingness grid and initialization diagnostics |
| tables/eligibility.csv | Exclusions and period counts |
| data/README_data.md | Provenance, license, original archive hash, schema and file layout |
| code/README.md | Training choices, inference, commands and file responsibilities |
| verification_log.md | Provenance for the reported values and verification evidence |
| RESULTS.sha256 | Checksums for all seven CSV tables, console metrics and the pre-evaluation decision manifest |

## Replication

Use Python 3.12.16, GNU Make and Bash on Linux. After extracting the package, run the following commands in the project directory.

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install -r code/requirements.txt
make verify
```

The verification command checks the included snapshot and reconstructs the primary and transfer statistics directly from the archived decisions and predictions. The following commands rerun training, evaluation, statistical inference and PDF generation in a working copy. They save the original manifest separately for a direct comparison.

```bash
cp RESULTS.sha256 original.sha256
make all JOBS=4
sha256sum -c original.sha256
```

The input is bundled. The full run regenerates the intermediate model files in code/.work. Set JOBS=1 to limit concurrent jobs on a smaller machine. Differences in numerical libraries can affect an exact checksum comparison. The console output and CSV files preserve the original values at different display precision.

## Scope

The results are conditional on fixed fitted models, a single network and one test year. They describe a historical simulation with equal query costs and a functioning backup channel. They cannot establish how often a field request would succeed or whether training on other networks would give the same result. The source is distributed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The data guide identifies its creator and processing steps.

## Additional checks and editorial use

Run the commands below from the extracted root with the pinned environment. The document source generator writes the references into both versions of the article, retaining the prose in the plain Markdown file. The optional PDF compilation uses a full TeX Live installation with the Elsevier elsarticle class. The checked build used version 3.5 of the class. Code for the complete numerical pipeline requires no TeX installation.

```bash
sha256sum -c checksums.sha256
python code/publication/trace.py
python code/publication/check.py
python code/publication/render.py
python code/publication/audit_pdf.py
cd manuscript
pdflatex -halt-on-error manuscript.tex
pdflatex -halt-on-error manuscript.tex
```

Run integrity verification on a fresh extraction before rebuilding. Some logs contain execution times and the PDF compiler writes auxiliary files. The separate locked manifest protects the scientific outputs on every rebuild. The original DOI and source-list audit can be repeated with network access from the root.

```bash
python -m pip install -r code/requirements_audit.txt
python code/publication/recheck.py --scopus > current_doi_check.csv
```

The archive is anonymous. The submitting authors must provide their identities, affiliations, contact details, individual contribution roles, funding and interests. Confirm these in the declarations and title page before submission. Adapt the letter to the selected editor. No target journal, author list, exclusive-submission attestation or editorial approval was assumed. The source audit verifies coverage of the cited journals. Journal acceptance and the review policy of a future submission venue require separate decisions.
