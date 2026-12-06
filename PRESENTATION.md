# Data Suitability Atlas

### Make the reasons behind your data choices visible.

**A Datasuperiority project · Public source · Free community evaluation · v0.3.1**

An AI system, an analytical model or a business decision can only be as useful as the data selected for its purpose. A dataset may look complete and still describe the wrong population, contain incompatible units, include information unavailable at prediction time, or lack the evidence needed to assess permitted reuse.

**Data Suitability Atlas helps engineers and researchers turn dataset selection into an explicit, inspectable decision.**

The workflow begins with a declared question and requirements. It evaluates supplied data and metadata, records the checks behind each result, and produces readable HTML and machine-readable JSON reports. Reviewers can see what passed, what failed and what remains unknown.

## Seven questions before a dataset is selected

| Evaluation area | Problem addressed | What the project checks |
|---|---|---|
| Data scope and existence | A catalogue description is mistaken for inspectable, complete data. | Whether the local candidate can be inspected and whether its declared scope is full data or a sample. |
| Field missingness | Essential inputs are absent or too incomplete for the intended task. | Required fields and configured missing-value thresholds. |
| Domain and temporal fit | The dataset describes the wrong context or time period. | Declared population, industry and geography, event dates, freshness, coverage and configured availability rules. |
| Licensing and reuse evidence | Unresolved permissions are overlooked during selection. | Declared licence identifiers, allowlists, evidence requirements, restriction flags and conflicting identifiers. |
| Provenance and lineage | Reviewers cannot trace the supplied account of where data came from. | Required provenance metadata, declared transformations, evidence references, file hashes and review history. |
| Structural and relational quality | Invalid values, duplicate keys or broken joins undermine a workflow. | Declared types, numeric validity, key integrity and configured reference relationships. |
| Unit consistency | Values with different units are treated as comparable. | Declared units and configured row-level unit values, without silently converting them. |

These are seven evaluation dimensions within one connected workflow. Their checks operate on supplied evidence; they do not independently authenticate a publisher or interpret legal permissions.

## What makes the approach useful

**The intended use comes first.** A requirements brief states what the candidate needs to support. Reviewers can inspect and change those requirements rather than accepting an unexplained universal quality score.

**Decisions remain separate from percentages.** A mandatory failure excludes a candidate even when most checks pass. An unresolved check requires review when no failure is present. Every score exposes its underlying pass, fail and unknown counts.

**Evidence stays attached to the result.** Reports expose individual checks and input hashes. Review updates preserve earlier metadata and reasons for changes. A new evaluation recomputes the verdict after a review.

**Results can be challenged and reproduced.** The source, synthetic fixtures, expected outcomes and tests are available for inspection. Replay bundles preserve assessed inputs and verify their hashes, supporting reruns with the same engine version.

The contribution is this connection between purpose, evidence and decision. The project does not claim exclusive ownership of data-quality methods or superiority over every existing tool.

## A high score can still mean “excluded”

In the included inventory pilot, Candidate C passes **25 of 27 checks: 92.59%**. It also has **one failure and one unknown**, so it is excluded. Candidate D passes **24 of 27 checks: 88.89%**, with **three unknowns and no failures**, so it requires review.

The percentages describe check outcomes. They do not cancel a failed requirement, resolve missing evidence or estimate a dataset's probability of success. See the [scoring contract](SCORING.md) for the exact rules.

## Seven executable teaching workflows

| Workflow | Main challenge demonstrated |
|---|---|
| [Inventory forecasting](scenarios/01-inventory/README.md) | Missing quantities |
| [Building energy comparison](scenarios/02-energy/README.md) | Mixed kWh and MWh units |
| [Machine maintenance](scenarios/03-maintenance/README.md) | Unmatched asset references |
| [Freight transit benchmarking](scenarios/04-freight/README.md) | Stale event dates |
| [Agent retrieval corpus selection](scenarios/05-agent-retrieval/README.md) | Missing transformation lineage |
| [ML feature selection](scenarios/06-ml-leakage/README.md) | Feature availability after prediction time |
| [Water monitoring research](scenarios/07-water/README.md) | A disallowed reuse identifier |

Each workflow exercises all seven evaluation dimensions and includes three candidates: a baseline, a targeted challenge and a sample with unresolved reuse evidence. Together, they provide **21 inspectable candidate evaluations**. These are small, synthetic teaching examples, not evidence of deployment across seven industries. The agent-related workflow evaluates corpus metadata; it does not implement or benchmark an AI agent.

## Try it, inspect it, improve it

Run the examples locally with **Python 3.10 or later**. No runtime dependencies or paid AI API are required:

```sh
git clone https://github.com/Datasuperiority/data-suitability-atlas.git
cd data-suitability-atlas
python -m atlas benchmarks
```

Open `output/benchmarks/index.html` in your browser. Compare a challenge with its baseline, inspect the checks, and consult the [README](README.md) to evaluate your own permitted local CSV inputs. The interface is a command-line workflow with browser-readable reports, not a hosted upload service.

Datasuperiority provides this version **free for internal evaluation, testing and education under the included terms**. Feedback is optional. We are continuing to improve this project and develop further work for the DATA and AI fields; community findings help identify useful improvements.

For non-sensitive bugs, questions and suggestions, use [GitHub Issues](https://github.com/Datasuperiority/data-suitability-atlas/issues) and the [feedback guide](FEEDBACK.md). A small synthetic example makes a finding easier to reproduce. Never post confidential datasets, credentials or personal data.

The project is source-available under its [evaluation licence](LICENSE), not an open-source licence grant. Results support review of declared requirements; they are not legal clearance, production certification or a guarantee of data suitability. Read the [disclaimer](DISCLAIMER.md) and [validation record](VALIDATION.md) before relying on an evaluation.

Datasuperiority is a brand of **NOHADRA Holding BV**. Read the [legal notice](LEGAL-NOTICE.md) for company details and confidential contact, and the [licence](LICENSE) for the applicable evaluation-use boundaries.
