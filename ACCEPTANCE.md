# Completion scope — free evaluation version 0.3.1

The seven-capability implementation is integrated for bounded local CSV assessment and one supported live metadata catalogue. Each capability has executable checks. Completion of this engineering scope does not mean production certification, absence of bugs, or suitability for every industry.

| Capability | Acceptance evidence |
|---|---|
| Requirements | Guided brief writes validated configuration; tests reject missing question, invalid periods and thresholds |
| Discovery | Two-catalogue local discovery; live Ireland request; pagination, provider failures and repeated-page tests |
| Provenance | Missing evidence leads to review; stored evidence digest tampering fails; review history preserves previous values |
| Usage rights | Out-of-allowlist identifier excludes; absent evidence and restrictions prompt review; contradictory identifiers prompt review |
| Technical quality | Missing values, duplicate keys, invalid/nonfinite values, malformed CSV, unit mismatches and foreign-key failures tested |
| Task suitability | Staleness, period boundaries, date gaps, group minimums and explicit temporal leakage tested |
| Selection evidence | Hard gates precede scores; deterministic check ordering; original/replayed verdicts and file digests match; HTML escapes metadata |

The initial replay test exposed unstable check ordering after canonical JSON serialization. This was corrected by sorting checks by their stable code before report generation; the replay regression test now covers the issue.

## Boundaries deliberately retained

No claim of automated legal clearance, source authenticity, statistical representativeness or general leakage detection. Human reviewers must supply substantiated evidence where automated checks cannot answer. No continuous production service, cloud storage or long-term support commitment.

## Public release scope

The repository is shared publicly under its free community evaluation terms. Source visibility does not grant unrestricted production or commercial reuse. Name screening, independent security/legal assessment and external-user validation have not been completed and are not represented as passed.
