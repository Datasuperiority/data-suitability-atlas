# Source audit — v0.3.1

Audit date: 5 December 2026. This review inspected the Python source, JSON/CSV inputs, generated reports and documentation. It was performed during development by the same AI assistant that implemented the fixes. It is not an independent security audit or an assurance of zero defects.

## Confirmed defects and corrections

| Finding in v0.3.0 | Impact | Correction and regression evidence |
|---|---|---|
| Licence allowlist accepted a string | Python substring membership could mistakenly accept an identifier | `validation.validate_requirements` requires a nonempty string list; `test_allowlist_is_list_not_substring` |
| Weak configuration and catalogue shape validation | Boolean thresholds, untyped date references and malformed objects could pass or raise incidental exceptions | Explicit finite numeric, canonical date, reference and collection validation; malformed-input tests in `test_audit.py` |
| JSON exponent overflow | `1e999` became infinity despite the nonfinite-input claim | Finite float parser; `test_overflow_json_rejected` |
| Unterminated CSV quoting accepted | Truncated input could be interpreted as valid data | Strict CSV parser; `test_unclosed_csv_quotes_rejected` |
| Blank primary keys passed with relaxed missingness | Unusable record identifiers could receive an all-pass verdict | Blank primary keys fail the existing duplicate/key check independently of missing-rate tolerance |
| Duplicate reference keys not checked | A reference join could multiply rows despite a passed relationship check | Reference key must be nonblank and unique; `test_ambiguous_reference_keys_fail` |
| Inconsistent whitespace handling in group counts | Group presence and group minimum checks could disagree | Normalize surrounding whitespace consistently |
| Repeated input reads | Parsed data, hashes and extended checks could describe different file states | One bounded CSV snapshot feeds checks and its hash; reference snapshots are cached per candidate |
| Replay silently skipped missing inputs or copied changed inputs | Bundled data could disagree with the original decision | Input digests include assessed reference/evidence files; bundle creation refuses missing, changed or previously uninspected required files |
| Replay ZIP path checks depended on host OS | Windows drive paths could pass a Linux verification | Portable relative-path validation, symlink rejection and readable invalid-ZIP errors |
| Incomplete expected-candidate coverage | Removing a benchmark candidate could still yield a misleading success message | Exact candidate-set and required-file validation before writing reports; dynamic counts and dates |
| Review target could overwrite an existing file | Prior review output could be lost | Exclusive output creation; existing target preserved |
| Old replay ZIP could survive a no-bundle evaluation | New reports could sit beside an unrelated old bundle | Remove obsolete bundle after successful no-bundle evaluation; stage files before replacement |
| Release assembled from a working directory | Old generated reports could enter the ZIP | Explicit source allowlist, clean staging, regeneration, arithmetic/link checks and a release manifest |

## Results that were already correct

The original Candidate D had **24 passes, zero failures and three unknowns: 24/27 = 88.89%**. The report did not contain 23 passing checks. A separate regression verifies that 23/27 displays 85.19%. No percentage was changed merely to fit an incorrect count.

All seven original scenario directories had the requested files and matching reports. Tests now enforce those relationships. Mandatory failures still take precedence over percentages; missing evidence still requires review when there is no hard failure.

`output/` was already in `.gitignore`. Inclusion in a release ZIP does not establish that a file is tracked in Git. Ignore patterns now also cover reviewed outputs, generated reviewed catalogues, replay/release ZIPs and the audit-text export. An existing repository may still need to untrack previously committed generated files; adding an ignore rule alone does not remove tracked history.

## Validation and limits

74 unittest tests passed on Python 3.12.16 / Linux. `scripts/check_outputs.py` checks raw fractions, summaries, dimension totals, gate precedence, hashes, assessment dates, HTML values, seven overview links and SCORING.md. `scripts/build_release.py` runs those checks from a fresh source copy and verifies the final ZIP member hashes.

The seven workflows remain small synthetic examples, not external industry benchmarks. Browser visual testing, Windows execution, independent security assessment, real-world performance validation and legal clearance remain unestablished. The earlier Ireland catalogue smoke test is retained as historical evidence, not rerun or presented as a fresh result.
