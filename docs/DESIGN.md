# AllergyCheck: v1 product design

> Exported on 2026-12-24 from the design document "AI Medical Tracker: v1 Design Draft" (first written 2026-11-23). The interactive architecture diagram is replaced by a text list of its boxes. Where this document and `docs/ARCHITECTURE_AND_EVALUATION.md` differ, the later document wins: for example, the model gateway uses hand-written provider adapters, not LiteLLM, and the package root is the repository root, not `medtracker/`.

## Purpose and scope

v1 answers one question for one user: **"Is this new medicine risky for me, and why?"** It checks a new prescription against the user's allergy record and current medicines, and produces a one-page allergy report for emergencies.

| In v1 | Deferred |
| --- | --- |
| Allergy intake: the user's own words and documents turned into a structured, confirmed record | Reminders and intake tracking |
| Current medication list | Cycle tracking |
| New-prescription check against allergies (active substance, excipient, drug class) | Translated app interface; further report languages |
| New-prescription check against current medicines (interactions) | Mobile app, multiple users |
| Alerts with severity and a cited source passage | Dose checking or treatment advice |
| Allergy summary (fixed template, PDF and QR code), in English, French and German | Non-EU medicines |

Assumptions: EU-authorised medicines by any route of administration (swallowed, injected or infused, applied to the skin, inhaled, eye, ear or nose drops), English interface first, a single user who owns the data. The app informs a conversation with a doctor or pharmacist. It does not decide anything.

"New medicine" covers prescription and over-the-counter medicines alike, whether collected from a pharmacy or bought online. Over-the-counter purchases matter most, because no pharmacist has checked them against the user's record. Supplements and herbal products can be recorded, but have no authorised product document, so they return "could not check" in v1.

## Failure modes and safety rules

The worst outcome is a missed allergy or interaction, so the design is built around preventing false negatives. The table ranks the failure modes and the control for each.

| ID | Failure mode | Typical cause | Mitigation |
| --- | --- | --- | --- |
| F1 | Missed allergy match | Product not resolved to its ingredients; excipient missing; class cross-reactivity not modelled | Verdict comes from a database lookup; an unresolved product returns "could not check" |
| F2 | Missed interaction | Interaction text not parsed; current medicine list out of date | Same lookup rule; user confirms the medicine list before each check |
| F3 | Wording read as reassurance | Output says or implies "safe" | Fixed result states; banned-phrase check on every output |
| F4 | Wrong prescription extraction | Poor photo, handwriting, similar drug names | User confirms extracted name, strength and form before the check runs |
| F5 | Invented explanation | Model writes beyond the source | Explanation must quote a retrieved passage; the quote is string-matched against the source |
| F6 | Stale source data | Product document updated after ingestion | Document version date shown on every alert; scheduled refresh |
| F7 | Allergy summary wrong or outdated | Unconfirmed or old allergy entries | Report built only from confirmed records; "last reviewed" date printed |
| F8 | Alert fatigue | Too many low-value alerts | Severity tiers; minor findings collapsed |
| F9 | Health data leaves the user's control | Real data sent to hosted logs or tracing | Real data stays local; cloud demo and tracing use synthetic data only |
| F10 | Mistranslated allergy summary | Runtime machine translation of a substance, reaction or severity | Critical wording translated once at build time, reviewed and stored; runtime translation only for labelled free text |

Every check ends in exactly one of three states:

1. **Match found**: with severity, the matched rule and the cited passage.
2. **No match found in the listed sources**: never worded as "safe".
3. **Could not check**: the product or an ingredient could not be resolved.

## Architecture

A check runs as eight steps, and only three boxes in the system call a model. The safety verdict is produced by the Check step alone.

*Diagram: The verdict comes from a lookup; the model only reads and explains (check pipeline · 8 steps, 2 feeders, 1 store)*

model call · plain code and SQL\
New medicine · photo or text\
Extract · user confirms\
Resolve · to ingredients\
Check · lookup, no model\
Retrieve · source passages\
Explain · quote and cite\
Validate · wording, quotes\
Alert and log · one of 3 states\
Ingest sources · per product\
Allergy intake · user confirms\
Postgres with pgvector · products, rules, document chunks, user records, check log; read by Resolve, Check and Retrieve\
Allergy summary · stored translations\
User data controls · export or delete

A prescription flows along the top row and back along the bottom row to an alert. Allergy intake and source ingestion feed the store separately, and every check is logged for audit and evaluation. The app has two outputs for the user: the check result, and the allergy summary, one document for a doctor's visit, a pharmacy or an emergency. The allergy record and medicine list are kept between sessions, because every new check and every report reads them. Export and delete are not outputs. They are controls that let the user take a copy of the stored data or remove it. Translating free text is the one model task outside the check path.

| Model task | Input | Output | If the model is wrong |
| --- | --- | --- | --- |
| Extract | Prescription photo (printed or handwritten), typed text, or a photo of the medicine pack | Name, strength, form, schedule | User corrects it at the confirm step |
| Allergy intake | The user's own description and documents | Proposed structured allergy record | User edits or rejects it; unconfirmed records stay "suspected" |
| Explain | Fired rule and retrieved passages | Plain-language explanation with a quote | Quote check fails and the alert is shown without the explanation |
| Translate free text | The user's notes or an explanation, plus a target language | Translated text, labelled as machine translation | The original is always printed beside it; no substance, reaction or severity depends on it |

The same four tools (`resolve_medicine`, `check_allergy`, `check_interactions`, `get_leaflet_section`) are exposed through an MCP server, so every model in the benchmark calls identical checks.

### Confirm and normalise

The user confirms what was read from the prescription; the system then normalises it to substances, and every check runs on substance identifiers, never on brand names.

| Field the user confirms | Why it matters |
| --- | --- |
| Product name as printed | Lookup key for the product record |
| Market the pack was sold for (defaults to the home country) | The same brand can have different ingredients between countries |
| Active substance and strength | Drives the allergy and interaction checks |
| Form and route | Selects the exact product, and so its excipients |
| Manufacturer or licence holder, only when several products match | Generics of one substance can differ in excipients |
| Dose schedule | Stored and shown; not checked in v1 |

Handwritten prescriptions are accepted but treated as the least reliable input. Each extracted field carries a confidence level. A low-confidence field is left blank for the user to type, never filled with a best guess, because similar-looking drug names are the main risk (F4). When handwriting cannot be read, the app asks for a photo of the medicine pack, which is printed and identifies the exact product.

Normalisation runs brand name, then product record for that country, then active substances by international nonproprietary name (INN), excipients and ATC class. Telfast and Allegra both resolve to fexofenadine, so a recorded allergy to one raises an alert for the other.

Active-substance matching is independent of brand. Excipient matching depends on the exact product. When the exact product cannot be found, the check falls back to substance level and reports the excipients as "could not check".

The country field describes the pack, not the person. Someone living in France who orders from a German pharmacy confirms "Germany" for that pack, and the German product record is used. When the market is unknown, the check runs at substance level and the excipients are reported as "could not check".

There is no travel mode. A mode is a setting the user must remember to switch, and a forgotten switch would silently select the wrong product record. Travel is handled in two places instead:

- Per check: the market field defaults to the home country and can be changed for one pack.
- Allergy summary: it can be generated in another language, with the emergency number of the country chosen.

### Check output

A check returns one result state, the highest risk category found, and a list of findings grouped into sections. The category of each finding comes from a fixed rule table in which every rule cites a published source, never from the model.

| Category | Meaning | Example trigger | Display |
| --- | --- | --- | --- |
| Contraindicated | The sources say this medicine should not be used | Confirmed allergy to the active substance | Shown first, cannot be collapsed |
| High | A documented, serious risk | Same drug class with documented cross-reactivity; severe interaction | Shown as an alert |
| Moderate | A possible risk to raise with a clinician | Excipient match; moderate interaction; unconfirmed allergy record | Listed, detail collapsed |
| Note | Information only | Recorded intolerance or side effect; minor interaction | Collapsed under "Notes" |

Only the first two categories interrupt the user, which is the control for alert fatigue (F8).

Sections of the result, in order:

1. **Result**: state and highest category.
2. **Direct matches**: the new medicine contains something on the allergy record.
3. **Related risks**: the new medicine is linked to a recorded allergy through a cross-reactivity or shared-ingredient rule. Each entry shows the rule, its strength of evidence and its citation.
4. **Interactions**: with current medicines.
5. **Could not check**: products or ingredients that did not resolve.
6. **Sources**: documents used, with version dates.

Related risks is where a food or material allergy meets a medicine, for example a recorded egg, gelatin, soy or lactose allergy against the ingredients of a vaccine or tablet. To support it, the allergy record accepts non-drug allergens. These links vary by product and guidance has changed over time, so each rule needs a citation to a published source before it ships.

### Translated output

A model translates the fixed wording of the allergy summary once, at build time. The result is reviewed, stored and reused, so the app prints the same checked wording every time and no model runs when a report is generated. Runtime machine translation is limited to low-stakes free text. A mistranslated allergy is a failure mode in its own right (F10). v1 covers English, French and German; the language list is an open decision.

| Part of the output | How it is translated | When the model runs |
| --- | --- | --- |
| Report headings, labels, severity and category words (about 30 strings) | Translated once, reviewed, stored | Build time only |
| Reaction terms (about 20) | Translated once, reviewed, stored | Build time only |
| Substance names | International nonproprietary name, which is nearly identical across EU languages | Never |
| Disclaimer and emergency number | Stored strings and the country lookup table | Build time only |
| The user's own free-text notes | Machine translation, labelled, original printed beside it | Runtime |
| Check explanations | Machine translation, labelled | Runtime |

A quoted source passage is shown from the product document in the reader's language when one exists. Otherwise the original quote is shown with a labelled machine translation under it.

Two tests cover F10: every stored string must exist in each supported language before that language is switched on, and a translated report must contain the same substances and categories as the original.

### Alert detail on demand

Each alert opens in three levels, so the first screen stays short and the evidence is one tap away.

| Level | Shown | Produced by |
| --- | --- | --- |
| Summary | Result state, severity, one sentence | Fixed template |
| "Why this alert" | Your record that matched, the rule that fired, the quoted source passage, document name and version date | Lookup result plus the model's explanation |
| "How this was checked" | Sources searched, ingredients resolved, anything that could not be checked | Check log |

The third level matters most for trust: it shows the limits of the check instead of hiding them.

## Data model

One Postgres database holds reference data, user data and vectors, so a check is a set of joins and every alert can point at the rule and passage that produced it.

| Table | Holds | Notes |
| --- | --- | --- |
| `product` | Authorised medicine (name, country, form, route of administration, strength) | Keyed by country of the pack's market, not the user's residence, because the same brand can differ between countries |
| `substance` | Active substances and excipients | One row per substance, with synonyms |
| `product_ingredient` | Product to substance link, role = active or excipient | Source of the allergy check |
| `drug_class` | ATC class per substance | Source of class-level matching |
| `cross_reactivity_rule` | Class or substance pairs, strength of evidence, citation | Hand-curated from published sources, each rule cited |
| `interaction_rule` | Substance or class pairs, severity, citation | Derived from product documents |
| `source_document`, `chunk` | Product documents, section label, version date, embedding | Evidence for explanations |
| `allergy_record` | The user's allergies | Fields below |
| `current_medication` | What the user takes now | Confirmed before each check |
| `check_run`, `alert` | Every check, its inputs, result state, rules fired, model used | Audit trail and evaluation data |

An allergy record carries:

- Substance or class, linked to `substance` or `drug_class` where it resolves
- Reaction in the user's words, and the structured reaction term
- Severity, and whether it was anaphylaxis
- Status: suspected, user-confirmed or clinician-confirmed
- Date of reaction, source document and last-reviewed date

* Type: allergy, intolerance or side effect, or not yet known
* Evidence: confirmed by test, diagnosed by a clinician without a test, or self-reported
* Route of the exposure that caused the reaction

The record structure is adopted from a published standard, not designed from scratch. [NICE guideline CG183](https://www.nice.org.uk/guidance/cg183/chapter/Recommendations) on drug allergy sets a minimum record of drug name, signs, symptoms and severity, and date of the reaction, and adds the route of administration and the drugs or classes to avoid. Its tables of reaction patterns and onset timing supply the severity categories and the line between a suspected allergy and another kind of reaction. The related quality standard, [QS97](https://www.nice.org.uk/guidance/QS97/chapter/quality-statement-1-documentation-using-the-structured-assessment-guide), advises people with a diagnosed drug allergy to carry structured information about their reaction, which is the purpose of the allergy summary. NICE is a UK body; an EU equivalent can be added if the spike finds one.

Matching is by substance, not by route: an allergy recorded after an injection also raises an alert for a cream or tablet containing the same substance. Route is stored because it changes the excipients involved and helps a clinician judge the record.

### Intake questions

Intake is a short guided conversation, and the model turns the answers into a proposed record that the user confirms.

1. Have you ever had a bad reaction to a medicine? (yes, no, not sure)
2. Which medicine was it, or what was it for? (typed, or scanned from a document)
3. How was it given? (swallowed, injected or infused, on the skin, inhaled, drops, other)
4. What happened, and how soon after taking it?
5. How serious was it? (emergency care, treated by a doctor, settled without treatment)
6. Has it been confirmed? (allergy test, clinician diagnosis without a test, not confirmed)
7. Have you taken the same medicine again since, and what happened?

Intolerances and side effects are recorded and labelled, not excluded. Users often cannot tell them apart from allergy, and dropping them at intake would lose information a clinician wants. Whether they raise an alert or only a note is a question for clinical review.

### User profile

The profile holds year of birth, and optionally sex, pregnancy and breastfeeding status. In v1 these appear on the allergy summary only. Age-based and pregnancy-based contraindication checks are deferred, because they need a further set of rules from the product documents.

### Allergy summary

One document serves every reader: a doctor, a pharmacist or, rarely, an emergency responder. It is built from confirmed records only and has one layout in v1, a single page as PDF with a QR code. A wallet-card layout from the same data is deferred.

Content, in reading order:

1. Name and year of birth.
2. Any history of anaphylaxis, stated on the first line when present.
3. Confirmed allergies: substance or class, reaction, severity, date.
4. Suspected allergies, intolerances and side effects, each labelled as such.
5. Current medicines.
6. Date the record was last reviewed, then the disclaimer.

## Knowledge sources

None of these sources has been tested yet; the first task is a data spike on 20 medicines to confirm access, licence and parse quality. Entries below are candidates from general knowledge, not verified facts.

| Need | Candidate source | Open risk |
| --- | --- | --- |
| Product identity and ingredients | EMA and HPRA product listings | Coverage of nationally authorised products |
| Product documents | SmPC sections 4.3 (contraindications), 4.5 (interactions), 6.1 (excipients); package leaflet | Mostly PDF; section parsing quality unknown |
| Structured product information | [EMA ePI](https://www.ema.europa.eu/en/human-regulatory/marketing-authorisation/product-information/electronic-product-information-epi), FHIR-based | Still partial coverage |
| Drug classes | WHO ATC classification | Licence terms for reuse |
| Excipients with known effect | European Commission annex on excipients in labelling | Needs manual structuring |
| Interactions | SmPC 4.5 text; DDInter as a second source | Free text needs extraction; DDInter licence |
| Cross-reactivity | Small hand-curated table from published guidance | No clean open dataset known; needs clinician review |
| Reaction terms | SNOMED CT allergy and reaction terms | Licence check |

The spike decides two things: whether section 4.5 can be turned into interaction rules reliably, and how many products fall into "could not check".

### Ingestion triggers

Ingestion is lazy and per product, not a bulk job over every EU medicine.

| Trigger | What runs | Why |
| --- | --- | --- |
| New prescription added | Fetch and parse that product's documents if not already stored | Keeps the corpus to the medicines the user meets |
| Monthly schedule | Compare the stored version date or file hash for the user's current medicines; re-parse only changed documents | A product document can gain a new warning with no new prescription to trigger it (F6) |
| Rule table edited | Re-run the golden set | A changed cross-reactivity rule can change results |

Parsing happens once per document version and writes structured rows: ingredients, classes and interaction rules. Checks then run as exact lookups on those rows. Plain text search over the raw documents is not enough for the verdict, because it misses brand names against substance names, salt forms, other languages and class-level statements such as "other macrolides".

## Guardrails

Most of the protection is structural: the model is never asked the safety question, so it cannot answer it wrongly. The remaining controls sit at each stage boundary.

| Stage | Control | Failure it stops |
| --- | --- | --- |
| Upload | File type and size limits; document text is treated as data, never as instructions | Prompt injection through a scanned document |
| Extraction | Output validated against a typed schema; low-confidence fields flagged; user confirms before the check | F4 |
| Allergy intake | Model proposes a structured record; user confirms each field; status stays "suspected" until confirmed | Wrong entry in the allergy summary (F7) |
| Check | SQL lookup only; three fixed result states | F1, F2 |
| Explanation | Must reference retrieved chunk IDs; quoted text is string-matched against the source; no passage means no explanation | F5 |
| Output | Banned-phrase check ("safe", "no risk", dose or treatment advice); disclaimer attached | F3 |
| Logging and tracing | Identifiers and free text redacted before anything leaves the machine | F9 |

No guardrail framework is planned for v1. The controls above are about 200 lines of plain Python with tests, which is easier to defend in an interview than a dependency whose maintenance status changes.

## Privacy requirements

Six requirements are built into v1 because they shape the data model; the formal compliance review still comes last. This list is a design baseline, not legal advice.

| Requirement | Design consequence |
| --- | --- |
| Explicit consent before any health data is stored | Consent record with timestamp and wording version; nothing is saved before it exists |
| Delete a single record | Hard delete of the row and everything derived from it, including alerts that cite it |
| Delete the account | Every user table cascades from one user ID; logs and traces for that ID are purged; backups expire within a stated period |
| Export | One download of all the user's data as JSON, plus the PDF report |
| Minimal collection | A field exists only if a check or the report uses it |
| Third-party processing | Real data reaches a model provider only with the user's knowledge; tracing receives synthetic or redacted data |

One automated test enforces deletion: it creates a user, fills every table, deletes the account, and fails if any row, log line or trace for that user remains.

## Evaluation and observability

A release is blocked if any golden case with a known allergy or interaction is missed. The other metrics are tracked and reported per model. Targets are proposals to confirm after the first benchmark run.

| Metric | What it measures | How it is scored | Proposed gate |
| --- | --- | --- | --- |
| Allergy recall | Known allergy cases that raise an alert | Deterministic comparison with the expected result | 100% |
| Interaction recall | Known interaction cases that raise an alert | Deterministic | 100% on severe cases |
| Extraction accuracy | Name, strength, form and schedule read correctly | Field-level exact match | At least 98% |
| Citation faithfulness | Explanations whose quote exists in the cited passage | String match | 100% |
| Correct abstention | Unresolvable products returned as "could not check" | Deterministic | 100% |
| False alerts | Alerts on cases with no expected finding | Deterministic | Tracked, not gated |
| Cost and latency | Per check, per model | Measured | Trzacked |

A 100% gate is a regression gate on the golden set, not a claim about the real world. It is reachable for the deterministic metrics because a failing case is fixed in the data or the rule until it passes, and it then stops later changes from breaking it. Real-world performance is estimated separately, in two ways:

- A held-out set of cases that is never used during development, reported with a confidence interval.
- The share of real products that end in "could not check", which measures data coverage.

Two gates are less certain than the others. Interaction recall depends on how well free-text interaction sections parse, so it may start on a hand-curated rule subset. Extraction accuracy is a model metric and may fall below 98% on handwriting; the user confirmation step is the control if it does.

The golden set starts at 20 hand-written, clinician-reviewed cases and grows to 150 to 200. Each case holds a synthetic patient, a new prescription, the expected result state and the expected rule. Public sets such as RxSafeBench are a secondary comparison, because they test model knowledge, not this pipeline.

A golden case is one test input with a known correct answer that traces to a published source. For example:

```text
patient:      allergy record = amoxicillin, anaphylaxis, clinician-confirmed
current meds: none
new medicine: co-amoxiclav 625 mg tablets, Ireland
expected:     state = match found
              category = contraindicated
              section = direct matches
              rule = active substance match (amoxicillin)
```

Open datasets can seed the interaction cases, but none found so far covers drug allergy, EU products or this output format. Candidates to inspect, with licence and content not yet verified:

| Dataset | Content, as described by its authors | Possible use |
| --- | --- | --- |
| [RxSafeBench](https://arxiv.org/abs/2511.04328) | 2,443 simulated consultations on contraindications and interactions | Source of interaction and contraindication scenarios to adapt |
| [Clinician-annotated DDI set](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12772686/) | 750 interaction scenarios at three difficulty levels | Seed for interaction cases |
| [OpenDDI](https://arxiv.org/abs/2602.00539) | Unified interaction prediction datasets | Reference pairs only; built for prediction, not checking |

Allergy and cross-reactivity cases are written by hand, because that is where no open data was found.

Ground truth comes from published text, not from specialist judgement, because no allergist or immunologist is available to the project. The main source is the product documents themselves: contraindication and warning sections often state cross-sensitivity directly, for example hypersensitivity to other medicines of the same class. A model can draft candidate rules and test cases from those passages offline. A draft is accepted only when the quoted passage exists in the source and supports the expected result, and a person spot-checks a sample.

The limit this creates is stated in the write-up: rules are source-derived and have not been validated by a specialist.

**Braintrust** fits as the experiment and tracing viewer: side-by-side model comparison, score history and trace inspection. Three constraints shape how it is used:

- The free Starter plan covers 1 GB of processed data and 10,000 scores a month with 14-day retention; Pro is $249 a month ([plans and limits](https://docs.braintrust.dev/plans-and-limits)). Starter is enough for this project.
- Starter and Pro are hosted only; keeping data in your own cloud needs Enterprise. Only synthetic and golden-set data is sent there, never real health data.
- With 14-day retention, benchmark results are also committed to the repo as JSON and a results table, so the evidence outlives the tool.

Scorers stay as plain Python in `evals/` and run under `pytest` in CI. Braintrust receives the results; it does not own the logic, so it can be swapped for an open-source tracer later without rewriting the evaluation.

## Development setup

Everything runs locally on Ubuntu with one command, and the same containers deploy to the cloud demo.

| Concern | Choice |
| --- | --- |
| Language and packaging | Python 3.12, `uv` for dependencies |
| API | FastAPI with Pydantic models |
| Database | Postgres with pgvector, in Docker Compose |
| Model access | One gateway module (LiteLLM or equivalent) so models switch by config |
| MCP | A small server exposing `resolve_medicine`, `check_allergy`, `check_interactions`, `get_leaflet_section` |
| UI | Streamlit for v1 |
| Editor and agent | VS Code and Claude Code, with a `CLAUDE.md` describing the safety rules and test commands |
| Source control and CI | GitHub and GitHub Actions: lint, type check, unit tests, evaluation run |
| Quality gates | `ruff`, `mypy`, `pytest`, secret scanning before commit |

```text
medtracker/
  app/            FastAPI routes, Streamlit UI
  core/           checks, rules, result states (no LLM calls)
  llm/            gateway, extraction, intake, explanation
  ingest/         source download, section parsing, embedding
  mcp_server/     tool definitions
  evals/          golden set, scorers, benchmark runner
  infra/          Docker Compose, Terraform
  docs/           this design, failure modes, benchmark results
  tests/
```

Keeping `core/` free of model calls is the rule that makes the safety claim testable: the verdict path can be unit-tested with no network.

## Hosting and running cost

Expected spend is about €40 to €70 a month while building and under €10 a month afterwards, almost all of it model API usage. Hosting itself stays inside free tiers. Figures marked "estimate" are not quotes; confirm against current price pages.

| Item | Build phase (per month) | Maintenance (per month) | Basis |
| --- | --- | --- | --- |
| Local development | €0 | €0 | Docker Compose on Ubuntu |
| Cloud demo compute | €0 | €0 | Cloud Run free tier: 180,000 vCPU-seconds and 2 million requests a month ([pricing](https://cloud.google.com/run/pricing)) |
| Cloud demo database | €0 | €0 | Neon free plan; compute suspends when idle. Limits to confirm |
| Evaluation and tracing | €0 | €0 | Braintrust Starter |
| Source control and CI | €0 | €0 | GitHub free tier |
| Model API | €20 to €50 | €2 to €10 | Estimate: about €5 to €10 per full benchmark run on a frontier model, far less on small models |
| Coding assistant | About €20 | €0 | Subscription, cancelled after the build |
| Domain name (optional) | About €1 | About €1 | Estimate: €10 to €15 a year |

Maintenance is mostly time, not money. Plan for two to three hours a month:

- Refresh source documents for the user's own medicines, and re-run ingestion only where a document changed.
- Apply dependency and security updates.
- Re-run the benchmark when a model version is retired or replaced.
- Renew or rotate API keys.

Two cost controls from day one: a hard monthly budget cap on each model provider account, and a scheduled benchmark that runs monthly, not on every commit.

## Disclaimer

The emergency number is filled in from the user's country setting, with a generic fallback when the country is unknown. Draft wording, to be checked by a lawyer before any public release:

> This app is a personal information tool, not a medical device. It does not replace advice from a doctor or pharmacist. The absence of an alert does not mean a medicine is safe for you. In an emergency, call **{emergency\_number}**.

Fallback when no country is set: "In an emergency, call your local emergency number."

| Country setting | Number shown |
| --- | --- |
| EU member states | 112 |
| Ireland | 112 or 999 |
| United Kingdom | 999 or 112 |
| United States, Canada | 911 |
| Australia | 000 |

The disclaimer appears at onboarding, under every check result and in the footer of the allergy summary. The number comes from a fixed lookup table, never from a model.

## For clinical review

These are the points where a clinician's judgement changes the design. Software questions are left out.

The reviewer is a general clinician, not an allergy specialist. The review is a plausibility check on wording, record fields and the allergy summary. It is not a validation of the rules, which rest on their cited sources.

- [ ] Allergy record: are the fields in the data model enough to describe a drug allergy as you would record it?
- [ ] Severity: the app adopts the reaction patterns and timing tables of NICE guideline CG183. Does anything in them read wrongly for an app aimed at patients?
- [ ] Cross-reactivity: which drug groups should the first table cover, and which published guidance should it cite?
- [ ] Excipients: which ones matter enough to alert on by default?
- [ ] Interactions: at what severity should an interaction raise an alert instead of a note?
- [ ] Alert wording: is the three-state result (match found, no match found in sources, could not check) clear and not falsely reassuring?
- [ ] Allergy summary: what does a doctor, pharmacist or responder need to see in the first 10 seconds, and in what order?
- [ ] Golden cases: review 20 hand-written test cases with their expected results.

* [ ] Risk categories: is the four-level scale (contraindicated, high, moderate, note) right, and which triggers belong in each?
* [ ] Related risks: which food or material allergies should link to medicines or vaccines, and on what evidence?

## Milestones and open decisions

The order puts the riskiest unknown, the data, first; nothing in the architecture is worth building until the spike says the sources are usable.

1. Data spike on 20 medicines: access, licences, section parsing, share of products that cannot be resolved.
2. First 20 golden cases written by hand and sent for clinical review with this document.
3. Repo skeleton, Docker Compose, schema, CI with lint and unit tests.
4. Ingestion and the deterministic allergy check, then the interaction check.
5. Prescription extraction and allergy intake, each with user confirmation.
6. Cited explanations and the output guardrails.
7. Evaluation runner, golden set grown to 150 to 200 cases, benchmark across three or four models.
8. Allergy summary, MCP server, cloud demo with synthetic data.
9. Write-up: benchmark table, failure-mode list, limitations.

Open decisions:

- Which 20 medicines go into the spike.
- Whether interaction rules come only from product documents or also from a second source.
- Which models enter the benchmark, including at least one small, cheap one.
- When the repository becomes public.
- Compliance review (GDPR assessment, device classification) is deliberately left to the end.
