# Releasing Data Suitability Atlas

## Source checkout versus evaluation download

Keep Python source, tests, scenario fixtures, documentation, build scripts and the small historical catalogue snapshots in the source checkout. Generated reports and ZIPs belong in a release download, not recurring source commits. `.gitignore` covers them. Ignore rules do not untrack files already committed to another repository.

The complete evaluation ZIP intentionally includes regenerated HTML/JSON reports so users can inspect results without installing Python. This does not imply those reports should be tracked in Git.

## One reproducible command

From the source root, using Python 3.10+:

```sh
python scripts/build_release.py
```

This produces `dist/Data-Suitability-Atlas-v0.3.1.zip`. It copies an explicit source allowlist into a temporary directory, verifies the fixture builder reproduces the checked-in fixtures, runs the test suite, regenerates all reports and the replay bundle, validates arithmetic/links/documentation, and packages only that fresh directory. It does not publish to GitHub or make a network request. A failing step stops the build.

ZIP entries use fixed timestamps and sorted names. Identical source and runtime produce identical archive bytes. Cross-platform or cross-Python byte identity is not promised.

## Review evidence

- `AUDIT.md`: source findings, fixes and limits.
- `AUDIT-SOURCE.txt`: generated plain-text export of the exact source, fixtures and main HTML/JSON reports; useful for reviewers whose tools expose only archive filenames. It is a reading aid, not executable code. Individual files remain authoritative.
- `RELEASE-MANIFEST.json`: SHA-256 for every other release file. Detects accidental changes; it is not a signature or publisher authentication.
- `output/benchmarks/index.html`: overview linking seven complete workflow reports.
- `output/preview.html`: portable single-page presentation of the same seven workflows.

The plain-text export and manifest are generated during release and ignored by Git. They are never used as inputs to the evaluator.

## Scope

Use the extracted source directory for `demo` and `benchmarks`; these commands require the bundled examples and scenarios. An installed engine alone can evaluate user-supplied files but does not contain those source-tree fixtures. The package remains under the existing free evaluation terms. Release generation does not perform legal clearance, publish a repository or validate browser appearance.

## Terms and distribution checks

Keep LICENSE, EVALUATION-LICENSE.md, DISCLAIMER.md, LEGAL-NOTICE.md, SECURITY.md, CONTRIBUTING.md and THIRD-PARTY-NOTICES.md in the distributed source package. The release builder includes root Markdown documents. The output checker verifies the licence mirrors and embedded report notice agree with the source documents. Retain the source commit with release records: notice-only revisions can change report hashes without changing evaluator logic. A previous recipient retains rights validly granted with their earlier copy.
