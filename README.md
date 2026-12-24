# AllergyCheck

An LLM application that answers one question: **"Is this new medicine risky for me, and why?"**

It checks a new medicine against your allergy record and current medicines, using EU regulatory product documents as the cited source, and produces a one-page allergy summary to show a doctor or pharmacist.

> **Status: design complete, repo skeleton in place, data spike next (December 2026).**
> Nothing here is ready for real use. See [Roadmap](#roadmap) for what exists.

> **Disclaimer.** This is a personal information tool, not a medical device. It does not replace advice from a doctor or pharmacist. The absence of an alert does not mean a medicine is safe for you. In an emergency, call your local emergency number.

## Why this exists

Existing medication apps handle reminders and drug-to-drug interactions. Few handle complicated allergies: excipients, cross-reactivity between drug classes, or reactions to injected and topical medicines. None that I found publishes how well its checks work. This project is an attempt to check the drug-to-drug interaction and potential allergy risk at the same time.

## How it works

The safety verdict is a database lookup. The model never decides whether a medicine is risky.

1. **Input**: a prescription photo (printed or handwritten), typed text, or a photo of the pack.
2. **Extract**: a model reads the name, strength, form and route. You confirm or correct it.
3. **Resolve**: the product is mapped to its active substances, excipients and drug class.
4. **Check**: plain SQL compares those against your allergy record and current medicines.
5. **Retrieve**: the supporting passage is fetched from the product document.
6. **Explain**: a model writes a plain-language explanation that must quote that passage.
7. **Validate**: the quote is string-matched against the source; banned wording is rejected.
8. **Alert and log**: one result, with a risk category and its citation.

Every check ends in exactly one of three states:

| State | Meaning |
| --- | --- |
| Match found | A rule fired. Shown with category, rule and cited passage. |
| No match found in the listed sources | Never worded as "safe". |
| Could not check | The product or an ingredient could not be resolved. |

Risk categories: **contraindicated**, **high**, **moderate**, **note**. Only the first two interrupt the user.

## Design principles

- **Deterministic verdict.** `core/` contains no model calls and is unit-tested without a network.
- **Cite or abstain.** No retrieved passage means no explanation.
- **Fail closed.** Anything unresolved becomes "could not check", never "no match".
- **Sources over opinion.** Every rule cites a published source. Rules have not been validated by an allergy specialist, and the project says so.
- **Privacy by design.** Explicit consent, export, and hard deletion of records and account. Real health data stays local; the cloud demo uses synthetic data.

The failure modes these principles answer are listed in [`docs/FAILURE_MODES.md`](docs/FAILURE_MODES.md).

## Evaluation

Releases are gated on recall, not F1, because a missed alert is far worse than a false one.

| Metric | Gate |
| --- | --- |
| Allergy recall on the golden set | 100% |
| Interaction recall, severe cases | 100% |
| Citation faithfulness (quote exists in source) | 100% |
| Correct abstention | 100% |
| Extraction accuracy | at least 98% (target) |
| False alerts, cost, latency | tracked per model |

A 100% gate is a regression gate on a known test set, not a claim about real-world performance. That is estimated separately with a held-out set and the share of products that end in "could not check".

Results will be published in `docs/benchmarks/` as they are produced.

## Tech stack

Python 3.12, FastAPI, Pydantic, Postgres with pgvector, Streamlit, MCP, Docker Compose, GitHub Actions, Terraform. Models are called through one gateway module so they can be swapped and compared by config.

## Repository layout

```text
app/            FastAPI routes, Streamlit UI
core/           checks, rules, result states (no model calls)
llm/            gateway, extraction, intake, explanation
ingest/         source download, section parsing, embedding
mcp_server/     tool definitions
evals/          golden set, scorers, benchmark runner
infra/          Docker Compose, Terraform
docs/           design, failure modes, benchmark results
tests/
```

## Getting started

Needs [uv](https://docs.astral.sh/uv/) and Docker. There is no application to run yet; the commands below set up the project and run its checks.

```bash
make setup                  # install dependencies, start Postgres with pgvector
make lint typecheck test    # ruff, mypy, unit tests (no network, no database)
make eval                   # run the golden set (fails until the first cases exist)
```

## Roadmap

- [x] Design and failure-mode review
- [ ] Data spike: 20 medicines, source access, section parsing
- [ ] First 20 golden cases
- [x] Repo skeleton and CI
- [ ] Database schema
- [ ] Ingestion and deterministic allergy check
- [ ] Interaction check
- [ ] Extraction and allergy intake with user confirmation
- [ ] Cited explanations and output guardrails
- [ ] Evaluation runner and multi-model benchmark
- [ ] Allergy summary, MCP server, cloud demo with synthetic data

## Scope

In v1: EU-authorised medicines, prescription and over-the-counter, any route of administration. English first.

Not in v1: reminders, cycle tracking, dose checking, treatment advice, supplements and herbal products, non-EU medicines.

## Data sources

Planned, pending the data spike: EMA and national product information (SmPC and package leaflet), WHO ATC classification, NICE guideline CG183 for the allergy record structure. Licences will be listed here as each source is confirmed.

## Licence

GNU GPLv3. Source documents and datasets keep their own licences.