# Calendar-date control and report clarification — 2026-12-08

Added an explicit same-day availability control in record 3 of the ML baseline and retained it in the later-date challenge. Added regression coverage for before/same/after prediction dates and for the visible HTML scope notice. Results with `fit.leakage` now display “Calendar dates only” beside the verdict and in their JSON evidence message. The scenario notes explain why a same-day pass does not establish within-day ordering.

The seven workflows, 21 candidate evaluations, date-comparison rule, scoring formula and gates are unchanged. Engine version remains 0.3.1; fixture and report-content changes affect hashes, so retain the exact source commit when reproducing an earlier evaluation.

# Documentation and notice revision — 2026-12-06.1

Identified NOHADRA Holding BV and its legal contact. Expanded evaluation terms, warranty and liability provisions with mandatory-rights exceptions, Dutch-law wording and protection of earlier grants. Added legal, confidential reporting, contribution and third-party notices. Updated README and report notices. Engine version remains 0.3.1; check logic and gates are unchanged. Embedded notice changes affect report hashes, so retain the exact source commit for historical reproduction.

# 0.3.1 — source audit and reproducible release

Fixed malformed-input acceptance, blank primary keys, ambiguous reference joins, inconsistent group whitespace, replay snapshot integrity, portable ZIP paths, review overwrites and stale bundle retention. Enforced exact scenario layouts and candidate sets. Added typed validation, 27 audit regression tests, an independent output checker, clean release builder, audit findings, plain-text source export and release manifest. Ignored generated reviewed outputs and ZIP files in source control. The original pilot fractions and gates remain unchanged.

# 0.3.0 — seven standalone workflows

Added seven synthetic scenarios, expected outcomes and deterministic fixture builder. Unified emitted-check summaries, dimensional counts and report percentages. Added visible gate reasons, explicit head/body markup, accessible table captions, responsive overflow and standalone preview exporter. Missing valid event dates now explicitly mark freshness unknown. Added scoring/date/workflow reproducibility tests. Preserved original pilot counts: Candidate D is 24/27 (88.89%), not 23/27. All current outputs regenerated; historical live-data smoke test remains labelled separately.

# Changelog

## 0.2.0 — 2026-12-05

- Integrated guided requirements input, live Ireland catalogue discovery and retrieval evidence snapshots.
- Added provenance evidence digests, licence conflict detection and append-only metadata review history.
- Added per-field missingness, row-level units, foreign-key checks, coverage gaps and minimum group counts.
- Added replay bundles and manifest verification; fixed deterministic check ordering on replay.
- Added full free-version disclaimer, limited evaluation permissions, development statement and voluntary feedback guidance.
- Expanded automated tests from 20 to 40; exercised live catalogue and public CSV access.
- Added Windows demo launcher; Windows execution and browser visual QA remain unverified.

## 0.1.0

Initial local engineering preview.
