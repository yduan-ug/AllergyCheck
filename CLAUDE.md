# CLAUDE.md

Guidance for Claude Code working in this repository.

## What this project is

An application that checks a new medicine against a user's allergy record and current medicines, using EU product documents as the cited source. Full design: `docs/DESIGN.md`. Failure modes and mitigations: `docs/FAILURE_MODES.md`. Read both before making structural changes.

This is safety-relevant software. A missed alert is the worst failure. When a rule below conflicts with convenience, the rule wins.

## Hard rules

1. **No model calls in `core/`.** The verdict path is plain Python and SQL. `core/` must not import from `llm/` or any model SDK. A test enforces this.
2. **Three result states only**: `MATCH_FOUND`, `NO_MATCH_IN_SOURCES`, `COULD_NOT_CHECK`. Never add a state that means "safe".
3. **Fail closed.** If a product, ingredient or rule cannot be resolved, return `COULD_NOT_CHECK`. Never guess, never default to no match.
4. **Never output reassurance.** User-facing text must not contain "safe", "no risk", "you can take", or dose or treatment advice. The banned-phrase list lives in `core/wording.py`.
5. **Cite or abstain.** An explanation must reference a retrieved chunk ID and quote text that exists in that chunk. If the quote check fails, show the alert without the explanation.
6. **Every rule has a citation.** No row goes into `cross_reactivity_rule` or `interaction_rule` without a source document and passage.
7. **Risk categories come from the rule table**, never from a model.
8. **No real health data** in tests, fixtures, logs, traces or commits. Use the synthetic patients in `evals/fixtures/`.
9. **User data must be deletable.** Every table holding user data has a `user_id` with cascade delete. The deletion test must pass.
10. **Do not weaken an evaluation gate to make a build pass.** If a golden case fails, fix the data or the rule, or stop and ask.

## Architecture map

| Directory | Purpose | May call a model |
| --- | --- | --- |
| `core/` | Checks, rules, result states, wording validation | No |
| `llm/` | Gateway, prompts, extraction, intake, explanation, translation | Yes |
| `ingest/` | Fetch and parse product documents into structured rows | Offline only |
| `app/` | FastAPI routes, Streamlit UI | Through `llm/` only |
| `mcp_server/` | Thin wrappers over `core/` functions | No |
| `evals/` | Golden set, scorers, benchmark runner | Through `llm/` only |
| `infra/` | Docker Compose, Terraform | No |

All model access goes through `llm/gateway.py`. Do not call a provider SDK anywhere else.

## Commands

```bash
make setup      # uv sync, start Postgres with pgvector via Docker Compose
make lint       # ruff check and ruff format --check
make format     # apply ruff fixes and formatting
make typecheck  # mypy, strict
make test       # pytest, unit tests only, no network, no database
make eval       # run the golden set, fail on any gate
make db-up      # start Postgres only
make db-down    # stop Postgres
```

`make run` does not exist yet. Create it with the API and UI, and update this section when you do.

`make eval` exits with code 2 while `evals/cases/dev/` is empty. That is intended: an empty run is not a pass. Do not change the runner to make it pass.

Run `make lint typecheck test` before saying a change is done.

## Conventions

- Python 3.12, managed with `uv`. Type hints on all functions. Pydantic models at every boundary.
- Checks operate on normalised substance IDs, never on brand names or raw text.
- Prompts live in `llm/prompts/`, one file per task, so a change is visible in a diff.
- Model output is parsed against a schema. On failure: retry once, then fail closed.
- Tests sit beside the behaviour they cover in `tests/`, mirroring the package layout.
- Small commits with a message that says why.

## Workflow

- Read the relevant design section before starting a task.
- For anything touching `core/`, write or update the golden case first, then the code.
- Adding a rule means three things in one change: the rule with its citation, a golden case, and a passing `make eval`.
- If a task would break a hard rule, stop and say so instead of working around it.
- If a source document cannot be fetched or parsed, report exactly what failed. Do not invent its contents.

## Current stage

Design is complete. The repo skeleton exists: package folders, tooling, CI, the import boundary test, the result states and the wording list. No check, ingestion, API or UI is implemented. The next task is the **data spike**, not the application:

1. Pick 20 EU medicines. Done: see `docs/spike/CANDIDATES.md`.
2. Fetch their product documents (SmPC and package leaflet).
3. Test whether sections 4.3, 4.5 and 6.1 can be parsed reliably.
4. Report how many products resolve to ingredients, and what failed.

The spike result decides the ingestion design. Do not build the API or UI before it is done.

## Out of scope

Reminders, cycle tracking, dose checking, treatment advice, supplements, non-EU medicines. Do not add these without being asked.
