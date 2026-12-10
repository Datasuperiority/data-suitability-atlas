# Data Suitability Atlas

**Dataset suitability evaluation for data engineering and machine learning.**

### Make the reasons behind your data choices visible.

**Datasuperiority · Free community evaluation · v0.3.1**

[Project presentation](PRESENTATION.md) · [Run the examples](#start-here) · [Seven workflows](#seven-standalone-problem-workflows) · [Licence](LICENSE) · [Legal contact](LEGAL-NOTICE.md) · [Give feedback](FEEDBACK.md)

Data Suitability Atlas is a Python command-line tool for dataset selection and data quality evaluation, built by DataSuperiority for data engineers, ML engineers and researchers. It evaluates candidate CSV datasets against a declared business or research question, with visible evidence, explicit decision rules and reproducible HTML/JSON reports.

**A high percentage cannot override a mandatory failure. Unresolved evidence remains visible.**

Across seven evaluation dimensions, the project connects the intended use to checks for data scope, missingness, domain and temporal fit, licensing evidence, provenance, structural and relational quality, and unit consistency. Seven synthetic workflows make the behaviour executable and inspectable.

For **data engineers**, this means exposing missing fields, broken joins and inconsistent units before data enters a workflow. For **ML engineers**, it means checking declared feature availability and task fit before training. For **researchers**, it means inspecting assumptions, evidence and decision rules that another reviewer can reproduce and challenge.

The contribution is the connection: **a stated purpose → supplied evidence → inspectable checks → an explained decision**. The project makes that chain visible in source code and generated HTML/JSON reports. It does not claim that individual data-quality checks are new or exclusive to Datasuperiority.

| Decision | Meaning |
|---|---|
| Meets declared checks | All configured checks pass for the supplied evidence |
| Review required | No mandatory failure, but evidence remains unresolved |
| Excluded | At least one mandatory check fails, regardless of pass percentage |

This is a free community evaluation release for learning, testing and optional feedback. It is not a production certification or an open-source licence grant. Datasuperiority is continuing to improve this project and develop further work for DATA and AI. Read [DISCLAIMER.md](DISCLAIMER.md), [EVALUATION-LICENSE.md](EVALUATION-LICENSE.md) and [VALIDATION.md](VALIDATION.md).

## Evaluation terms and operator

Datasuperiority is a brand of **NOHADRA Holding BV**, KVK **86505246**. Company details and legal/privacy contact: [LEGAL-NOTICE.md](LEGAL-NOTICE.md).

Read [LICENSE](LICENSE) and [DISCLAIMER.md](DISCLAIMER.md) before exercising the evaluation permissions. This release is free for internal evaluation, testing and education. Production deployment, customer-facing hosting, resale and other uses outside the grant require a separate legal basis or written permission. GitHub platform rights and mandatory legal rights remain intact. These terms do not certify legal compliance or exclude liability that cannot lawfully be excluded.

Terms revision **2026-12-06.1** applies prospectively to copies distributed with it; valid earlier grants remain unaffected. For confidential concerns use **legal@datasuperiority.com** and [SECURITY.md](SECURITY.md). Review [CONTRIBUTING.md](CONTRIBUTING.md) before contributing and [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md) for external material.

## Start here

Python 3.10+; zero runtime dependencies. The included examples run offline and require no paid AI API, account or subscription.

```sh
git clone https://github.com/Datasuperiority/data-suitability-atlas.git
cd data-suitability-atlas
python -m atlas benchmarks
```

Open `output/benchmarks/index.html` in your browser. The overview links seven standalone synthetic workflows and 21 candidate evaluations, with HTML and JSON reports. On systems where Python is named `python3`, use that command instead of `python`.

You can also use GitHub's **Code → Download ZIP**, extract the folder and run the same benchmark command inside it. On Windows with Python installed, **run-demo.bat** runs the original inventory pilot. `python -m atlas demo` runs that pilot and creates a replay ZIP on any supported platform. All teaching data is deliberately tiny; it does not validate real-world model performance.

To review the project, inspect a challenge report alongside its baseline, change a requirement in a copied scenario, and rerun the evaluation. Share a reproducible finding through [GitHub Issues](https://github.com/Datasuperiority/data-suitability-atlas/issues), following the [feedback guide](FEEDBACK.md).

For the source audit and one-command release workflow, read [AUDIT.md](AUDIT.md) and [RELEASE.md](RELEASE.md). The release builder creates a complete ZIP with a plain-text `AUDIT-SOURCE.txt` for tools that cannot inspect archive members; GitHub's source ZIP contains the source tree only.

## The seven connected capabilities

| Problem | Implemented capability | Boundary |
|---|---|---|
| Unclear requirements | Guided terminal brief; typed fields, population, dates, geography, thresholds and explicit licence allowlist | The user must formulate a meaningful task and review requirements |
| Finding candidates | Search multiple local catalogues, or query Ireland's live public catalogue with pagination and retrieval snapshots | One supported remote provider; discovery retrieves metadata, not data files |
| Uncertain provenance | Required provenance fields, evidence-file hashes, source/retrieval records and reviewer change history | Publisher assertions and reviewer statements are not independently authenticated |
| Unclear use permissions | Licence allowlist, required evidence, restriction flags and conflicting licence-identifier detection | No legal advice, automatic interpretation of licence text, or permission to ignore restrictions |
| Technical defects | Column/type checks, missingness, duplicate keys, numeric validity, declared and row-level units, foreign-key checks | Bounded local CSVs; no inferred units, corrections, or automatic conversions |
| Task mismatch | Population/geography/industry checks, freshness, endpoints, date gaps, group counts and explicit temporal-leakage checks | Coverage indicators do not prove representativeness or statistical sufficiency |
| Unrepeatable selection | Mandatory gates, transparent scores, HTML/JSON evidence reports, preserved review history and replay bundles | Passing checks is limited to configured conditions; hashes prove content identity, not authorship |

## Create a requirements brief

```sh
python -m atlas init --output my-requirements.json
```

The wizard asks for the business question, population, industry, geography, dates, fields, primary key and licence allowlist. Optional advanced rules are illustrated in `examples/requirements.json`: per-field missingness, units, temporal availability, minimum group counts, date gaps and reference tables. Review the generated brief before running it.

## Discover data

Local search:

```sh
python -m atlas search --catalog examples/catalog-primary.json examples/catalog-secondary.json --query "inventory forecasting" --industry wholesale --geography NL
```

Live discovery (requires internet access; sends your search terms to data.gov.ie):

```sh
python -m atlas discover --query transport --limit 20 --output discovered
```

This writes `catalog.json` and `retrieval.json`. The latter preserves query URLs, timestamps and the returned evidence. It does not silently assume geography, population, collection method, use restrictions or dataset completeness. Review the metadata, obtain permitted data from the original publisher, put the CSV beneath the catalogue directory, and add its `csv` relative path. Do not equate catalogue freshness with underlying data freshness.

The adapter uses the official read-only CKAN `package_search` interface, with bounded response sizes and page counts. HTTP redirects are refused. Network errors stop the command with an error; they are not reported as zero results. Provider behaviour and access terms can change.

## Evaluate

```sh
python -m atlas evaluate --requirements examples/requirements.json --catalog examples/catalog-primary.json examples/catalog-secondary.json --output output --bundle
```

`--bundle` intentionally copies complete referenced inputs into a ZIP. Inspect its contents before sharing. Omit the option if a copy is not wanted. Files must be inside the catalogue directory tree. Limits: 25 MB per CSV, 100,000 rows, 2 million cells, and 5 MB per JSON input. Use small evaluation datasets; this is not a distributed processing engine.

### Read results correctly

- **excluded**: at least one mandatory check failed.
- **review_required**: no mandatory failure was found, but evidence is missing or sample-only.
- **meets_declared_checks**: implemented checks pass for the supplied requirements and evidence only.

The score is `100 × passing checks / total checks`. All checks have equal weight; unknowns earn zero. Hard exclusions override scores. This is not a probability, compliance rating or validated quality index. Adding configured checks changes the denominator. A candidate lacking inspectable data can have fewer checks, which is why the status and evidence must be read before the number. Compare using the same brief. Alter thresholds deliberately and rerun to inspect sensitivity; retain both reports rather than selecting whichever score looks best.

## Review evidence without hiding the history

```sh
python -m atlas review --catalog examples/catalog-secondary.json --review examples/review-example.json --output examples/catalog-reviewed.json
```

Review files require dataset ID, reviewer, date, reason, evidence reference and proposed metadata changes. The output must be a new, nonexistent file in the same directory; an existing review target is never overwritten. Previous values and review history are retained. The next evaluation recomputes all checks: no reviewer can directly replace a failing verdict with a passing status. Do not evaluate both original and reviewed catalogues together because dataset IDs would duplicate.

For stored evidence, add `evidence_files: [{"path": "evidence/source.txt", "sha256": "..."}]`. Licence observations use `license_observations: [{"identifier": "CC-BY-4.0", "source": "..."}]`. Conflicting identifiers require review.

## Reproduce a decision

```sh
python -m atlas verify-bundle output/replay-bundle.zip
```

Verify before extraction. Replay creation refuses missing, changed or uninspected required files, and copies the assessed inputs only after verifying their hashes. Extract into a fresh directory, then run `evaluate` using its `requirements.json` and `catalog.json` with the same engine version. Compare check codes/statuses and input hashes to `original-report.json`; file paths and path-sensitive error messages may differ after relocation. Bundle paths are relocated, so the top-level report hash can change. SHA-256 integrity does not authenticate the publisher. Keep original input files and report if exact path-sensitive reproduction is required.

## Limitations that matter

Dates are ISO calendar dates with day-level resolution. An empty cell counts as missing; literal `NA` does not automatically count as missing. One primary-key field is supported; precompute a composite key if needed. Numeric checks use finite floating-point values, not accounting arithmetic. Group presence/counts do not establish representativeness. Endpoints and gap thresholds do not establish causal validity or appropriate forecasting frequency. Leakage checking only compares explicitly supplied availability and prediction dates. It cannot discover hidden future-derived features.

The interface is a terminal workflow plus a browser-readable report. It is not a hosted service, web-upload interface or AI chatbot. There is no automatic data cleaning, no telemetry and no automatic feedback submission. Reports include supplied metadata; replay bundles include source data. Keep sensitive data private.

## Quality, feedback and publication

Run `python -m unittest discover -s tests -v`. Read `VALIDATION.md`, `ACCEPTANCE.md`, `LEARNING.md` and `FEEDBACK.md`. Bugs may remain despite passing tests. The project is supplied under the limited free evaluation permission in `EVALUATION-LICENSE.md`, not an open-source licence. This repository is shared publicly for community evaluation under the included terms. Public availability is not legal clearance or production certification.

## Technical references

- CKAN API: https://docs.ckan.org/en/2.10/api/
- Ireland catalogue developer resources: https://data.gov.ie/en_GB/how-to-guides/developer-resources

These are interoperability references, not endorsements or evidence of partnership.

## Seven standalone problem workflows

| Workflow | Main challenge | Expected challenge gate |
|---|---|---|
| Inventory forecasting | Missing quantities | Excluded |
| Building energy comparison | kWh/MWh inconsistency | Excluded |
| Machine maintenance | Unmatched asset join | Excluded |
| Freight transit benchmarking | Stale event window | Excluded |
| Agent retrieval corpus selection | Missing transformation lineage | Review required |
| ML feature selection | Availability after prediction date | Excluded |
| Water monitoring research | Disallowed reuse identifier | Excluded |

Every scenario also has a complete baseline and a sample with unresolved reuse. Each config exercises all seven dimensions. Geography describes the fictional target population, not a claim about real regional data. Ireland discovery is a separate optional integration smoke test, not the source of these fixtures. Agent corpus checks concern metadata suitability; no agent, retrieval algorithm or quantum model is implemented.

## Inspect and reproduce the source

- `atlas/core.py`: profiling, seven-dimension mapping, counts and gates.
- `atlas/extended.py`: relationships, units, gaps, evidence and replay.
- `atlas/__main__.py`: CLI and HTML renderer.
- `atlas/benchmarks.py`: scenario runner and overview renderer.
- `scenarios/*/`: independent briefs, CSVs, reference tables, catalogue evidence, expected outcomes and domain notes.
- `scripts/build_fixtures.py`: deterministic synthetic fixture construction.
- `tests/`: scoring, gates, date boundaries, workflow outcomes and reproducibility regressions.

```sh
python scripts/build_fixtures.py
python -m atlas benchmarks
python -m atlas demo
python -m unittest discover -s tests -v
python -m atlas verify-bundle output/replay-bundle.zip
python scripts/export_preview.py output/preview.html
```

All benchmark commands run offline. Dates are frozen at 2026-12-05 for reproducibility, not set to the current wall clock. Freshness uses the newest valid event; allowed age is inclusive from zero to max_age_days. Future newest events fail. Missing valid dates require review. Period coverage checks endpoints independently; gaps are measured separately. See SCORING.md for exact arithmetic and interpretation.

## Source audit corrections in 0.3.1

Configuration types and calendar dates are validated before evaluation. Licence allowlists must be lists, not strings. Nonfinite numeric inputs and malformed CSV quotes are rejected. Primary keys cannot be blank even if missingness tolerance is relaxed. Foreign-key reference columns must be unique and nonblank to avoid ambiguous joins. Group labels are trimmed consistently. CSV profiling and extended checks use the same byte snapshot; the recorded digest identifies those exact bytes.

The seven scenarios and pilot keep their original check counts and expected gates. `scripts/check_outputs.py` verifies generated report counts, gates, hashes, HTML labels and links against SCORING.md. Generated report files, reviewed outputs and ZIPs are ignored in source control; `scripts/build_release.py` recreates them in a clean staging directory for distribution.
