# Validation records

## Calendar-date control follow-up — 8 December 2026

Environment: Python 3.12.16 on Linux; engine version remains 0.3.1.

- 78 automated unittest tests passed, including four added tests covering the explicit same-day fixture, before/same/after date comparisons, the visible HTML notice and reports without an availability rule.
- The ML baseline includes a same-day control in record 3. It passes the calendar-date comparison; the existing later-date challenge remains excluded. This does not establish within-day ordering.
- All seven synthetic workflows and 21 candidate evaluations retain their expected gates. The output checker verified counts, scores, report hashes, HTML values, overview links and the original pilot against SCORING.md.
- Rebuilding the fixtures again produced identical bytes. The pilot replay bundle passed integrity verification for all 12 included files.
- Report checks confirm that the calendar-date notice appears before collapsed evidence details. This is a markup-level check, not a new visual browser QA or an independent audit.

Fixture and report text changes alter hashes. Retain the exact source commit when reproducing earlier results. The historical validation and its unverified areas remain recorded below.

## Original validation — 5 December 2026

Version: 0.3.1, free community evaluation. Environment used: Python 3.12.16 on Linux.

### Completed

- 74 automated unittest tests passed, including 27 regressions added during the source audit. See AUDIT.md for concrete defects, fixes and test references.
- Seven synthetic workflows / 21 candidates retain their expected outcomes. Every candidate exercises all seven configured dimensions. Scenario files and candidate sets are checked before reports are written.
- The original pilot has A = 27/27, B = 17/27, C = 25/27 and D = 24/27. D remains 88.89%; the separate 23/27 regression returns 85.19%.
- `scripts/check_outputs.py` independently recounts each emitted check, derives gates, reconciles dimension totals, verifies hashes and HTML values, checks all seven overview links and compares the pilot to SCORING.md.
- Freshness inclusive thresholds, stale/future/missing dates and period boundaries are tested. Scenario dates remain frozen at 2026-12-05 for reproducibility.
- Scenario runs produce identical HTML/JSON bytes on repeated runs. Replay ZIP bytes are reproducible for identical inputs. Changed or missing replay inputs are rejected.
- The release builder runs tests and regenerates demo, benchmarks, review outputs, portable preview and replay bundle in a fresh source copy, then verifies each archived file against its SHA-256 manifest. It never imports existing generated reports from the working directory.

### Historical live-data smoke test

The 0.2.0 Ireland catalogue request returned four transport metadata records. Raw responses remain in `validation/ireland/`. A referenced Galway City Council CSV had two records and failed the brief because missing values and unresolved suitability/provenance evidence remained. Its source URL and measured summary are in `validation/real-data-summary.json`; the CSV is not included in the release. This smoke test was not rerun for 0.3.1 and does not constitute industry validation.

### Not established

- Browser visual QA remains unavailable: the earlier attempt found the Chromium executable missing and its download blocked. HTML generation, escaping, links and values are checked; desktop/mobile appearance has not been visually verified.
- Windows and other Python versions were not executed here. The Windows launcher is provided but not certified.
- This was a source review by the same AI assistant implementing the changes, not an independent security audit. No external-user study, production benchmark, legal review or trademark clearance has occurred.
- Passing tests does not establish absence of bugs, source authenticity, statistical representativeness or legal permission. Read DISCLAIMER.md.

These validation results were recorded before the initial GitHub upload. The public repository retains the evaluation scope and limitations documented in README.md and LICENSE.
