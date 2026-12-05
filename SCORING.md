# Scoring and gate contract

The check list is the authoritative source. Each emitted check has one status and one dimension. Summary counts and seven dimension tables are derived from that same list.

`total = pass + fail + unknown`

`pass_rate = round(100 * pass / total, 2)`

Unknown and failed checks both contribute zero to the numerator and remain in the denominator. They have different decision consequences. All current checks are mandatory: any failure means excluded; otherwise any unknown means review_required; otherwise meets_declared_checks. Empty dimension groups have a null rate and are unassessed, never 100% passed.

Original pilot, regenerated with v0.3.1:

| Candidate | Pass | Fail | Unknown | Total | Pass rate | Gate |
|---|---:|---:|---:|---:|---:|---|
| A | 27 | 0 | 0 | 27 | 100.00% | Meets declared checks |
| B | 17 | 10 | 0 | 27 | 62.96% | Excluded |
| C | 25 | 1 | 1 | 27 | 92.59% | Excluded |
| D | 24 | 0 | 3 | 27 | 88.89% | Review required |

D has unknown collection method, licence evidence and full-data scope. The supplied files have 24 passes, not 23. A check list with 23 passes out of 27 must display 85.19%; an explicit regression covers that arithmetic. A high percentage never resolves missing permission evidence or overrides a failed gate.

This is an equal-check pass rate, not an average of seven dimension scores, validated quality index or probability. Dimensions with more checks contribute more. Conditional checks and inaccessible data can change the denominator; percentages alone are not suitable for ranking different briefs or incomplete evidence. Read counts, dimensions, checks and gate reasons together. Missing data prevents downstream checks from running and produces a blocking unknown access check.

The key check now also requires nonblank primary keys independently of missingness tolerance. Relationship checks require nonblank, unique reference keys. These changes tighten the existing checks without adding to their denominator. Each report records hashes of the CSV and assessed reference/evidence files.
