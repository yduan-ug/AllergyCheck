# Failure modes and mitigations

The worst outcome is a missed allergy or interaction, so the design is built around preventing false negatives. Each failure mode has a mitigation and a planned test. Status is updated as mitigations are implemented.

| ID | Failure mode | Typical cause | Mitigation | Planned test | Status |
| --- | --- | --- | --- | --- | --- |
| F1 | Missed allergy match | Product not resolved to ingredients; excipient missing; class cross-reactivity not modelled | Verdict from a database lookup; unresolved product returns "could not check" | Golden set allergy recall gate at 100% | Open |
| F2 | Missed interaction | Interaction text not parsed; medicine list out of date | Same lookup rule; user confirms the medicine list before each check | Golden set interaction recall gate on severe cases | Open |
| F3 | Wording read as reassurance | Output says or implies "safe" | Three fixed result states; banned-phrase check on every output | Unit test over all templates and sampled model output | Open |
| F4 | Wrong extraction | Poor photo, handwriting, similar drug names | Per-field confidence; low-confidence fields left blank; user confirms before the check | Extraction accuracy on a labelled image set | Open |
| F5 | Invented explanation | Model writes beyond the source | Explanation must quote a retrieved passage; quote is string-matched | Citation faithfulness gate at 100% | Open |
| F6 | Stale source data | Product document updated after ingestion | Version date on every alert; monthly check of the user's medicines | Test that a changed document triggers re-parsing | Open |
| F7 | Allergy summary wrong or outdated | Unconfirmed or old entries | Built from confirmed records only; "last reviewed" date printed | Test that suspected records are labelled, not merged | Open |
| F8 | Alert fatigue | Too many low-value alerts | Four risk categories; only the top two interrupt | False-alert rate tracked per release | Open |
| F9 | Health data leaves the user's control | Real data sent to hosted logs or tracing | Real data stays local; cloud and tracing use synthetic or redacted data | Deletion test; check that fixtures are synthetic | Open |
| F10 | Mistranslated allergy summary | Runtime machine translation of a substance, reaction or severity | Critical wording translated once, reviewed and stored; runtime translation only for labelled free text | Every stored string exists per language; translated summary keeps the same substances and categories | Open |

## Result states

Every check ends in exactly one of:

1. **Match found**: with category, the matched rule and the cited passage.
2. **No match found in the listed sources**: never worded as "safe".
3. **Could not check**: the product or an ingredient could not be resolved.

## Known limitations

- Rules are derived from published sources and have not been validated by an allergy specialist.
- A 100% gate on the golden set is a regression gate, not a real-world performance claim.
- Coverage is limited to products whose documents can be fetched and parsed.

## Change history

| Date | Change |
| --- | --- |
| 2026-11-29 | Initial list, F1 to F10, from the v1 design. |
