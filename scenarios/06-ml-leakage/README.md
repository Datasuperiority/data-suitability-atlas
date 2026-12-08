# ML training feature availability

Features recorded after prediction time leak future information.

Synthetic teaching benchmark, not industry validation. Region: EU; population: Synthetic customer support prediction features. The agent example checks document metadata, not retrieval accuracy or agent safety. The ML example checks explicit dates, not hidden leakage.

All seven dimensions are configured: full-file scope, per-field missingness, domain/date coverage, reuse evidence, lineage assertions, schema/key/reference joins, and declared/row-level units.

Baseline must pass; challenge must be `excluded` on `fit.leakage`; unverified must require review. See expected.json. Dates are frozen at 2026-12-05: newest baseline event is 2026-12-01 (four days old); endpoint coverage does not prove continuity.

Run from the repository root:

```sh
python -m atlas evaluate --requirements scenarios/06-ml-leakage/requirements.json --catalog scenarios/06-ml-leakage/catalog.json --output output/06-ml-leakage
```

## Calendar-date controls

- Before prediction: baseline records 1 and 2 have earlier availability dates.
- Same-day control: baseline record 3 has `available_date = prediction_date = 2026-12-02`. It passes the calendar-date comparison.
- After prediction: challenge record 1 is available on `2026-12-03`, after prediction on `2026-12-02`, and fails `fit.leakage`. The challenge retains the same-day control in record 3.

**Calendar dates only.** A passing result does not establish whether the feature was available before prediction within the same day. For example, availability at 15:00 is too late for a 09:00 prediction on that date, but these date-only inputs cannot distinguish that ordering. A separate timestamp-aware check is needed.

The same-day control is part of the existing baseline, so the suite still contains seven workflows and 21 candidate evaluations. The HTML report displays the date-resolution limitation beside each result that includes `fit.leakage`, and the JSON check message carries the same notice.
