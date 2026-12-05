# ML training feature availability

Features recorded after prediction time leak future information.

Synthetic teaching benchmark, not industry validation. Region: EU; population: Synthetic customer support prediction features. The agent example checks document metadata, not retrieval accuracy or agent safety. The ML example checks explicit dates, not hidden leakage.

All seven dimensions are configured: full-file scope, per-field missingness, domain/date coverage, reuse evidence, lineage assertions, schema/key/reference joins, and declared/row-level units.

Baseline must pass; challenge must be `excluded` on `fit.leakage`; unverified must require review. See expected.json. Dates are frozen at 2026-12-05: newest baseline event is 2026-12-01 (four days old); endpoint coverage does not prove continuity.

Run from the repository root:

```sh
python -m atlas evaluate --requirements scenarios/06-ml-leakage/requirements.json --catalog scenarios/06-ml-leakage/catalog.json --output output/06-ml-leakage
```
