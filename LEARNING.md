# Learn dataset selection by investigation

## 1. Start with the decision

Write a business question before searching. In this example: which dataset could support an inventory forecasting pilot for Dutch B2B wholesalers? Specify the population, time range, necessary fields and use restrictions. A dataset can be clean but answer a different question.

Exercise: change geography to DE. Expected: the Dutch fixtures fail geographical fit. This is a task mismatch, not proof the datasets are intrinsically bad.

## 2. Discover candidates

Run the search command in README. It searches both local catalogues and reports matched words. Searching is not qualification; matching metadata can still describe stale, restricted or incomplete data.

Exercise: search for `inventory forecasting`, then use a different industry filter. Explain why the candidate set changed. These local fixtures do not measure real-world search recall.

## 3. Trace the source

Inspect publisher, source, collection method and transformations. Candidate D lacks a collection method. Expected: review_required unless a separate hard failure exists. Filling a text field does not prove its contents; verification is a distinct investigation.

## 4. Separate access from permission

Candidate C can be read locally, but its fictional licence is outside the configured allowlist. It must be excluded. Licence evidence and restrictions must be investigated in the actual context of use. This example does not give a legal opinion.

## 5. Inspect defects

Candidate B has one empty quantity, a negative quantity and a repeated key. Read the quality findings and connect each to a requirement. Never silently fix defects and then treat the repaired values as original observations.

## 6. Check time and coverage

Candidate B is stale, lacks the retail group, and contains values becoming available after prediction time. Its dates show a leakage risk under the specified interpretation. The three-row Candidate A does not establish statistical sufficiency, representativeness or continuous coverage, even though its declared checks pass.

## 7. Make a repeatable decision

Read the status before the score. Compare the JSON report with the HTML report. Keep inputs alongside the result. Change `max_age_days` and rerun: the report fingerprint changes. The fingerprint lets you detect different content, but cannot prove who produced it.

## Suggested investigation worksheet

For each candidate record: intended use; search query and catalogue; publisher; primary source; collection process; transformations; licence evidence; restrictions; sampled versus complete data; detected defects; temporal coverage; missing groups; unresolved questions; selection rationale; reviewer; review date.

## 8. Investigate units and relationships

The example now includes `quantity_unit` and a reference table of valid segments. Candidate B declares one unit in its catalogue but contains a different row-level unit: the tool flags the mismatch rather than guessing a conversion. Change one segment to an unknown value to see a foreign-key violation. Undo the change before comparing baseline results.

## 9. Review without erasing uncertainty

Run the review example from README. It adds one collection-method statement and retains the prior value. Candidate D remains sample-only and still lacks other evidence. Resolving one question does not justify silently approving the dataset.

## 10. Explore a real catalogue

Run `discover --query transport`. Inspect the captured publisher metadata and resource links. Select a candidate only after examining the publisher's licence and collection information. The tool does not automatically download it or fill in missing evidence. Use the same seven-step process on authorised local data.

## 11. Perform sensitivity analysis

Copy the requirements file and alter one threshold at a time: freshness, date gap, group count or missingness. Run both versions and compare the affected checks. Changing a threshold is a decision about tolerable limitations, not an improvement to the underlying data. Document the reason; never loosen a requirement solely to make a preferred candidate pass.
