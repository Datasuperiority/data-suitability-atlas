# AI agent retrieval corpus selection

Incomplete transformation evidence prevents tracing agent knowledge.

Synthetic teaching benchmark, not industry validation. Region: EU; population: Synthetic enterprise document snapshots. The agent example checks document metadata, not retrieval accuracy or agent safety. The ML example checks explicit dates, not hidden leakage.

All seven dimensions are configured: full-file scope, per-field missingness, domain/date coverage, reuse evidence, lineage assertions, schema/key/reference joins, and declared/row-level units.

Baseline must pass; challenge must be `review_required` on `provenance.transformations`; unverified must require review. See expected.json. Dates are frozen at 2026-12-05: newest baseline event is 2026-12-01 (four days old); endpoint coverage does not prove continuity.

Run from the repository root:

```sh
python -m atlas evaluate --requirements scenarios/05-agent-retrieval/requirements.json --catalog scenarios/05-agent-retrieval/catalog.json --output output/05-agent-retrieval
```
