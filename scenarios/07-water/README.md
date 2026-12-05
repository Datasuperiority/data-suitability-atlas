# Water sensor comparison for research

A disallowed reuse identifier blocks the proposed research workflow.

Synthetic teaching benchmark, not industry validation. Region: ES; population: Spanish synthetic water monitoring readings. The agent example checks document metadata, not retrieval accuracy or agent safety. The ML example checks explicit dates, not hidden leakage.

All seven dimensions are configured: full-file scope, per-field missingness, domain/date coverage, reuse evidence, lineage assertions, schema/key/reference joins, and declared/row-level units.

Baseline must pass; challenge must be `excluded` on `license.identifier`; unverified must require review. See expected.json. Dates are frozen at 2026-12-05: newest baseline event is 2026-12-01 (four days old); endpoint coverage does not prove continuity.

Run from the repository root:

```sh
python -m atlas evaluate --requirements scenarios/07-water/requirements.json --catalog scenarios/07-water/catalog.json --output output/07-water
```
