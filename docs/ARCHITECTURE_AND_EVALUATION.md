# Architecture and evaluation design

Status: proposed, 2026-12-08. Nothing here is implemented yet.

This document covers three things, in order: which LLM frameworks the project uses and why, how the system is put together, and how it is evaluated. The product design (scope, record structure, output wording) lives in `docs/DESIGN.md`. The failure modes this design answers are in [`FAILURE_MODES.md`](FAILURE_MODES.md) and are referred to below as F1 to F10.

Facts about third-party tools were checked against their own pages on 2026-12-08 and are linked in [Sources](#sources). Prices and limits change, so re-check before relying on them.

## 1. Decisions at a glance

| Topic | Decision | Compared with the earlier design |
| --- | --- | --- |
| Orchestration | Plain Python functions and a status column in Postgres. No LangGraph in v1. | Unchanged in substance, now explicit |
| Tracing and experiment viewer | OpenTelemetry spans emitted from one module. Braintrust Starter is the first viewer, for synthetic data only. No LangSmith. | Viewer unchanged. Emitting vendor-neutral spans is new |
| Evaluation logic | Scorers are plain Python in `evals/`, run by pytest. No Ragas or DeepEval dependency in v1. | Unchanged |
| Model gateway | Our own small interface in `llm/gateway.py`, with hand-written adapters for the first two providers. | **Changed**: the earlier design said "LiteLLM or equivalent" |
| Knowledge layer | A small typed graph in Postgres tables. KAG's ideas are adopted, its engine is not. | Unchanged, reasoning added |
| Result state precedence | `MATCH_FOUND` over `COULD_NOT_CHECK` over `NO_MATCH_IN_SOURCES` | **New**: the earlier design did not state it |
| Explanation timing | The verdict returns first. The explanation is generated afterwards and can fail without affecting the verdict. | **New** |
| Evaluation metrics | Three added: mis-resolution, wrong-and-confident extraction, unsupported claims | **New** |

## 2. Framework decision

### 2.1 What the app needs from orchestration

The useful question is not "which framework" but "is this a workflow or an agent". Anthropic's engineering guide draws the line this way: workflows are "systems where LLMs and tools are orchestrated through predefined code paths", while agents are "systems where LLMs dynamically direct their own processes and tool usage". Its advice is to find "the simplest solution possible", to "start by using LLM APIs directly", and to understand the underlying code of any framework you do adopt ([Building effective agents](https://www.anthropic.com/research/building-effective-agents)).

Every flow in AllergyCheck is a workflow by that definition.

| Flow | Steps | Who decides the next step | Waits for a person | State that must survive a restart |
| --- | --- | --- | --- | --- |
| Check a medicine | Extract, confirm, resolve, check, retrieve, explain, validate, alert | Code, always the same order | Once, at confirm | The extracted fields and the check result |
| Allergy intake | Seven fixed questions, then a proposed record | Code | At every question and at the final confirm | The answers so far |
| Ingestion | Fetch, parse sections, write rows | Code | No | The document version and parse status |
| Evaluation | Load cases, run, score, report | Code | No | Results files |

No step lets a model choose what happens next. That is deliberate: hard rule 1 in `CLAUDE.md` keeps models out of the verdict path, and a model that picks its own tools could skip the check.

### 2.2 LangGraph

**What it is.** The LangGraph docs describe it as "a low-level orchestration framework and runtime for long-running, stateful agents", focused on "durable execution, streaming, and human-in-the-loop", and say to use it "when you need explicit control over state and control flow" ([LangGraph overview](https://docs.langchain.com/oss/python/langgraph/overview)). Version 1.0 was announced on 22 October 2025 with a commitment to "no breaking changes until 2.0" ([announcement](https://www.langchain.com/blog/langchain-langgraph-1dot0), [release notes](https://docs.langchain.com/oss/python/releases/langgraph-v1)).

**What it would give this app, and what already covers it.**

| LangGraph feature | The need here | How plain code covers it |
| --- | --- | --- |
| Durable execution and checkpoints | Resume a check after the user confirms | A `check_run` row with a status column. The confirm step is an ordinary HTTP request that loads the row |
| Human-in-the-loop interrupts | The confirm step and the intake questions | Same: each user action is a request, and the state is in Postgres |
| Graph of nodes and conditional edges | Eight steps in a fixed order with one branch (resolved or not) | Eight function calls and one `if` |
| Streaming | Show the explanation as it is written | Optional. The provider SDK streams directly |
| Memory across sessions | The allergy record and medicine list | These are user data with deletion rules (hard rule 9). They belong in our schema, not in a framework's store |

**What it would cost.**

- A second place where state lives. The checkpoint store would hold copies of health data, so it would need its own cascade delete and its own entry in the deletion test.
- A layer between the reader and the control flow. The claim "the model never decides the verdict" is easiest to verify when the pipeline is eight visible function calls.
- A dependency to track. The v1 release already deprecated `create_react_agent` in favour of LangChain's `create_agent`, so tutorials older than a year need translating.

**Decision.** LangGraph is not used in v1. Nothing in v1 needs what it adds.

**When to revisit.** Adopt it if a flow appears where a model must choose among tools over several turns and the run can pause for hours. The realistic candidate is a conversational intake that asks follow-up questions based on earlier answers, instead of seven fixed questions. Even then it would live under `llm/` and never import or wrap `core/`.

### 2.3 LangSmith and the evaluation tools

These tools are often listed together but they do three different jobs.

| Job | What it means | Tools |
| --- | --- | --- |
| Scoring logic | The code that decides whether an output is correct | Our own scorers, or metric libraries such as Ragas and DeepEval |
| Evaluation runner | Loads cases, calls the system, applies scorers, writes results | pytest, or a framework such as Inspect |
| Trace and experiment viewer | A web UI for traces, side-by-side runs and score history | LangSmith, Braintrust, Langfuse |

The first two decide whether the evaluation is trustworthy. The third is a convenience. The design keeps the first two in the repo and treats the third as replaceable.

**Viewer comparison, free tiers.**

| Tool | Free tier | Where data lives | Self-hosting | Notes |
| --- | --- | --- | --- | --- |
| [LangSmith](https://www.langchain.com/pricing) | Developer: 5,000 base traces a month, 1 seat, base traces kept 14 days | LangChain cloud, US or EU | Enterprise only | Works without LangChain: it accepts OpenTelemetry traces on an `/otel` endpoint, including an EU one ([docs](https://docs.langchain.com/langsmith/trace-with-opentelemetry)) |
| [Braintrust](https://docs.braintrust.dev/plans-and-limits) | Starter: 1 GB processed data and 10,000 scores a month, 14-day retention | Braintrust cloud | Enterprise only | Pro is $249 a month |
| [Langfuse](https://langfuse.com/pricing) | Hobby: 50,000 units a month, 30 days of data access, 2 users | Langfuse cloud, US, EU or JP | Free under the MIT licence ([details](https://langfuse.com/pricing-self-host)) | Self-hosting needs six services: web, worker, Postgres, ClickHouse, Redis and a blob store ([docs](https://langfuse.com/self-hosting)). Langfuse is now part of ClickHouse and states the licence is unchanged ([announcement](https://langfuse.com/blog/joining-clickhouse)) |

**Decision.** LangSmith is not needed. Its advantage is tight integration with LangChain and LangGraph, and the app uses neither. The earlier choice of Braintrust Starter stands, because all three free tiers are enough for this project and nothing found today is a strong enough reason to reverse it. Two rules make the choice low-risk:

1. **Hosted viewers receive synthetic and golden-set data only.** In local mode with real records the exporter is switched off. This is the mitigation for F9, and it applies to any vendor.
2. **Results are committed to the repo.** With 14-day retention the viewer is not the record. Each benchmark run writes JSON and a results table to `docs/benchmarks/`.

Langfuse is the fallback if a self-hostable viewer is ever needed. Running six extra services is real maintenance, so that is not a v1 choice.

**Scoring libraries.** Ragas and DeepEval provide ready-made metrics, mostly graded by a model. Ragas faithfulness, for example, measures how many claims in an answer are supported by the retrieved context ([Ragas docs](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/faithfulness/)). This app's gated metrics are stricter and cheaper than that: an expected result either matches or it does not, and a quote either exists in the cited chunk or it does not. A model-graded metric is used in one place only (section 4.4, unsupported claims) and is small enough to write directly. This paragraph is from general knowledge of both libraries; only the Ragas link was opened today.

**Runner.** pytest runs the gates, because the gated checks are ordinary assertions and CI already runs pytest. [Inspect](https://inspect.aisi.org.uk), the open-source evaluation framework from the UK AI Security Institute, is the alternative worth knowing: it structures an evaluation as dataset, solver and scorer, supports more than 20 model providers and ships a local log viewer. It is not adopted now because it would be a second runner beside pytest. It is the first thing to try if the multi-model benchmark outgrows a simple loop.

### 2.4 Job-hunting value

Two public analyses of AI engineer job postings give a rough picture. Both are blog analyses, not rigorous surveys, so read them as orders of magnitude.

| Skill named in the posting | 889 postings, five cities including Berlin, Amsterdam and London, March 2026 | 3,449 postings, May 2026 |
| --- | --- | --- |
| Python | 82.5% | 71% |
| AWS | 40.1% | 37% |
| RAG | 35.9% | 40% |
| LangChain | 18.8% | 25% |
| Observability | not reported | 19% |
| Vector databases | 10.8% | 18% |
| LangGraph | 8.0% | not reported |

Sources: [What 1,000+ job descriptions reveal](https://aishippingblog.com/p/what-1000-job-descriptions-reveal), [3,449 posting analysis](https://dev.to/gnana_6392e836fd500a957dc/ai-engineer-skills-companies-want-in-2026-3449-posting-analysis-5f9l).

The first analysis concludes that "no single library dominates; employers care more about architectural understanding than framework loyalty". That matches the numbers: LangChain appears in roughly one posting in five, LangGraph in about one in twelve, and RAG, Python and cloud appear far more often.

What this means for the project:

- **The project's strongest signals are already in the design**: RAG with citations, an evaluation harness with release gates, tracing, MCP, and Terraform. None depends on LangGraph.
- **A reasoned "no" is itself interview material.** Being able to say which LangGraph features were needed, which were not, and what would change the answer shows more judgement than a dependency in `pyproject.toml`.
- **The keyword still has some value.** If time allows after v1 works, a timeboxed experiment (two or three days) is the cheap way to earn it: build the conversational intake described in 2.2 as a LangGraph graph behind the same interface as the plain version, run both through the same intake evaluation, and publish the comparison. That turns the keyword into a measured result. It sits in the same optional month-three slot as the KAG comparison in 2.6, and v1 does not wait for it.

### 2.5 Model gateway

**Decision.** `llm/gateway.py` defines our own interface. Each provider gets a small adapter that uses that provider's official SDK. v1 starts with two adapters.

```python
class ModelClient(Protocol):
    def complete(self, task: TaskName, request: ModelRequest) -> ModelResponse: ...

class ModelResponse(BaseModel):
    parsed: BaseModel | None      # validated against the task's schema, None on failure
    raw_text: str
    model_id: str                 # exact provider model version
    input_tokens: int
    output_tokens: int
    latency_ms: int
```

**Why not LiteLLM by default.** LiteLLM does this job and the earlier design named it. Two reasons to start without it:

- **Dependency risk in an app that holds health data.** On 24 March 2026, LiteLLM versions 1.82.7 and 1.82.8 on PyPI carried a credential stealer after the maintainer's publishing token was stolen through a compromised CI tool. The versions were live for about three hours, and hash pinning would not have caught them because they were published with valid credentials ([Snyk write-up](https://snyk.io/articles/poisoned-security-scanner-backdooring-litellm)). Any dependency can be hit this way. A gateway is a poor place to take the risk, because it holds every provider key.
- **The benchmark needs three or four models, not a hundred.** Two or three adapters are a few hundred lines, and writing them teaches how structured output, vision input and token accounting differ between providers.

LiteLLM stays an option behind the same interface. If the benchmark grows past three providers, add it as one more adapter, pinned to an exact version, with a rule that no dependency is upgraded to a release younger than a week.

### 2.6 KAG and the knowledge layer

KAG (Knowledge Augmented Generation) is a reasoning and question-answering framework from the OpenSPG project. Its README describes three parts: an LLM-friendly knowledge representation that can be schema-constrained, mutual indexing between the knowledge graph and the original text chunks, and a solver that turns a question into logical steps mixing retrieval, graph reasoning and calculation. It requires the OpenSPG engine, run through Docker Compose ([KAG README](https://raw.githubusercontent.com/OpenSPG/KAG/master/README.md)). The latest release named there is 0.8.0 from June 2025.

**Decision.** Adopt the three ideas, not the engine.

| KAG idea | Where it already is in this design |
| --- | --- |
| Schema-constrained knowledge | Typed tables: `product`, `substance`, `product_ingredient`, `drug_class`, the two rule tables |
| Mutual index between graph and text | Every rule row stores the chunk ID and passage that justify it (hard rule 6), and every chunk records the rules derived from it |
| Logical-form reasoning instead of similarity search | The verdict is SQL joins over those tables |

A separate graph engine would add a service to run and a second copy of the knowledge, for multi-hop questions the app does not ask. The longest reasoning chain here is three hops: product to ingredient to class to cross-reactivity rule. A comparison against KAG or GraphRAG stays an optional month-three experiment, measured on the same golden set.

## 3. Architecture

### 3.1 Components and trust boundaries

```mermaid
flowchart LR
    user([User])
    subgraph app["app/ (FastAPI, Streamlit)"]
        api[API routes]
    end
    subgraph llm["llm/ (may call a model)"]
        gateway[gateway]
        tasks[extract, intake, explain, translate]
        validate[output validators]
    end
    subgraph core["core/ (no model calls)"]
        resolve[resolve]
        check[check]
        wording[wording rules]
    end
    subgraph data["Postgres with pgvector"]
        ref[(reference data and rules)]
        userdata[(user data)]
        chunks[(document chunks)]
    end
    ingest["ingest/ (offline)"]
    mcp["mcp_server/"]
    providers[[Model providers]]
    viewer[[Trace viewer, synthetic data only]]

    user --> api
    api --> tasks
    api --> resolve
    api --> check
    tasks --> gateway --> providers
    tasks --> validate --> wording
    resolve --> ref
    check --> ref
    check --> userdata
    tasks --> chunks
    ingest --> ref
    ingest --> chunks
    mcp --> resolve
    mcp --> check
    gateway -. spans .-> viewer
```

Two boundaries matter more than the rest:

- **`core/` never imports `llm/` or a model SDK.** A test walks the import graph of `core/` and fails on any such import. Everything the verdict depends on can then be unit-tested with no network.
- **Text from outside is data, never instructions.** Prescription photos, uploaded documents and the product documents themselves can contain text written to look like instructions. They reach a model only inside a clearly delimited data field, and no model output can change the verdict, so the worst outcome of an injection is a wrong extraction that the user sees at the confirm step.

### 3.2 The check pipeline

```mermaid
sequenceDiagram
    participant U as User
    participant A as app
    participant L as llm
    participant C as core
    participant D as Postgres

    U->>A: photo or text of the new medicine
    A->>L: extract
    L-->>A: fields with confidence, schema-validated
    A->>D: save check_run (awaiting_confirmation)
    A-->>U: fields to confirm, low-confidence ones blank
    U->>A: confirmed fields and medicine list
    A->>C: resolve(product, market)
    C->>D: lookup
    C-->>A: substance IDs, or unresolved items
    A->>C: check(substance IDs, user)
    C->>D: rule joins
    C-->>A: result state, findings, rule and chunk IDs
    A->>D: save result (checked)
    A-->>U: verdict, shown immediately
    A->>L: explain(findings, cited chunks)
    L-->>A: explanation, validated or dropped
    A-->>U: explanation, when it passes validation
```

**State lives in one row.** `check_run.status` moves through `awaiting_confirmation`, `checked`, and `explained` or `explanation_dropped`. A restart, a closed browser tab or a retry loads the row and continues. This is all the durable execution the app needs.

**The verdict does not wait for a model.** Steps up to "verdict shown" after confirmation are SQL. The explanation is requested afterwards. If the provider is down, slow, or returns something that fails validation, the user still has the alert with its category, rule and quoted passage. This is "cite or abstain" (hard rule 5) expressed in the control flow.

**Result state precedence.** A check can produce findings and unresolved items at once. The state is chosen in this order:

1. Any finding: `MATCH_FOUND`. Unresolved items are still listed under "Could not check".
2. No finding, and anything unresolved: `COULD_NOT_CHECK`.
3. No finding, and everything resolved: `NO_MATCH_IN_SOURCES`.

`NO_MATCH_IN_SOURCES` is therefore only reachable when the product, every ingredient and every current medicine resolved. This is the fail-closed rule (hard rule 3) as a truth table, and each row becomes a unit test.

### 3.3 Contracts in `core/`

```python
class ResultState(StrEnum):
    MATCH_FOUND = "MATCH_FOUND"
    NO_MATCH_IN_SOURCES = "NO_MATCH_IN_SOURCES"
    COULD_NOT_CHECK = "COULD_NOT_CHECK"

class Finding(BaseModel):
    kind: Literal["direct_substance", "excipient", "class_cross_reactivity", "interaction"]
    category: RiskCategory            # read from the rule row, never set by a model
    rule_id: int
    matched_record_id: int            # the allergy record or current medicine that matched
    chunk_id: int                     # the passage that justifies the rule
    quote: str                        # exact text stored with the rule

class CheckResult(BaseModel):
    state: ResultState
    highest_category: RiskCategory | None
    findings: list[Finding]
    unresolved: list[UnresolvedItem]
    versions: CheckVersions           # rule table version and source document dates
```

`core.check()` takes substance IDs and a user ID, never names or free text. Names are turned into IDs by `core.resolve()`, which is where most of the risk sits.

### 3.4 Resolution, and the silent failure it can cause

The unit that is normalised is the medicine, not the brand. Each medicine is one product record, and brand name and market are only two of its fields:

| Field of the medicine record | Used as |
| --- | --- |
| Brand name, market, form, strength, licence holder | Lookup keys that find the record |
| Active substances | Input to the allergy and interaction checks |
| Excipients | Input to the allergy check. They differ between products with the same substance |
| Drug class | Input to the cross-reactivity check |
| Source documents and their sections | Evidence shown with an alert. This includes the listed side effects, which are shown and not checked |

Resolution means finding that record. The checks then read only the substance IDs on it. A recorded allergy is stored against a substance or class, so it matches every medicine containing it, whatever the brand.

An unresolved product fails closed. A product resolved to the **wrong** substance does not: the check runs normally against the wrong ingredients and can return no match. Nothing in the three result states catches this, so it is controlled at the source.

| Step | Method | Accepted automatically |
| --- | --- | --- |
| 1 | Exact match on the normalised product name and market | Yes |
| 2 | Exact match on a stored synonym or international nonproprietary name | Yes |
| 3 | Fuzzy match (trigram similarity, optionally embeddings) | **No.** Produces a short list that the user picks from |
| 4 | Nothing found | Returns unresolved |

Fuzzy matching only proposes candidates. Similar-looking drug names are the main extraction risk (F4), and a similarity threshold that silently accepts a near match would turn that risk into a missed alert (F1). Section 4.4 adds a metric for this.

### 3.5 The knowledge layer as a graph

```mermaid
flowchart LR
    product -->|product_ingredient, role| substance
    substance -->|member of| drug_class
    drug_class -->|cross_reactivity_rule| drug_class
    substance -->|interaction_rule| substance
    cross_reactivity_rule -.->|cites| chunk
    interaction_rule -.->|cites| chunk
    chunk -->|part of| source_document
    allergy_record -->|refers to| substance
    allergy_record -->|or to| drug_class
```

The four finding kinds are four fixed queries over this graph. The class cross-reactivity query, for example, is one statement:

```sql
SELECT r.id AS rule_id, r.category, r.chunk_id, a.id AS matched_record_id
FROM product_ingredient pi
JOIN substance_class sc      ON sc.substance_id = pi.substance_id
JOIN cross_reactivity_rule r ON r.class_b_id = sc.class_id
JOIN allergy_record a        ON a.class_id = r.class_a_id
WHERE pi.product_id = :product_id
  AND pi.role = 'active'
  AND a.user_id = :user_id;
```

Table and column names are provisional until the data spike shows what the sources provide.

### 3.6 Where retrieval is used

The passage shown with an alert is not found by similarity search. The rule row already points to its chunk, so "retrieve" in the check pipeline is a primary-key lookup. That is the most reliable retrieval there is, and it is why the citation gate can be 100%.

Search over chunks is used in three other places:

| Use | Method | Why |
| --- | --- | --- |
| `get_leaflet_section` and follow-up questions about a product | Hybrid: Postgres full-text search and pgvector, merged by reciprocal rank fusion, filtered to that product's documents | Drug names and section numbers need exact matching. Paraphrased questions need embeddings |
| Extra context for an explanation | Same, restricted to the cited document | Keeps the explanation inside one source |
| Drafting rules during ingestion (offline) | Section filter first (4.3, 4.5, 6.1), then search | A person accepts each drafted rule with its quote |

A reranker is deferred until the retrieval evaluation in 4.4 shows the top results are in the wrong order.

### 3.7 The model layer

Every model call follows the same path: a prompt file from `llm/prompts/`, a call through the gateway, parsing against a Pydantic schema, one retry on failure, then failing closed.

| Task | Input | Output schema | If it fails twice |
| --- | --- | --- | --- |
| Extract | Photo or text | Name, strength, form, route, each with a confidence level | All fields blank for the user to type |
| Intake | The user's answers | Proposed allergy record | The user fills the form by hand |
| Explain | Findings and cited chunks | Explanation text, chunk IDs, quotes | Alert shown without explanation |
| Translate free text | Text and target language | Translated text | Original shown alone |
| Draft rules (offline) | A document section | Candidate rules with quotes | Nothing is added |

Explanation output passes three validators in order, and any failure drops the explanation:

1. **Schema**: the output parses, and every chunk ID it cites was in the input.
2. **Quote**: each quote is found in its chunk after whitespace normalisation.
3. **Prohibited claims**: the text makes no reassurance claim and gives no dose or treatment advice. This is a rule-based output constraint, matched against the phrase list in `core/wording.py` (for example "safe", "no risk", "you can take").

The prohibited-claims check is not a toxicity or sensitive-content filter, and it is not a faithfulness check. It exists for F3: a sentence such as "this medicine is safe for you" can be perfectly polite and can sit beside a genuine quote, and it is still the one thing the app must never say. A general content-moderation filter is not part of v1, because no model receives open-ended user chat: the explain task only sees findings and cited passages.

Where each check applies:

| Output | How it is produced | Prohibited-claims check |
| --- | --- | --- |
| Result state, risk category, alert summary, disclaimer | Fixed templates, no model | Unit test over every template, once per change |
| Explanation | Written by a model | At runtime on every output. A failure drops the explanation |
| Translated free text | Written by a model | At runtime on every output |

### 3.8 MCP server

The MCP server exposes four read-only tools that wrap `core/` functions: `resolve_medicine`, `check_allergy`, `check_interactions`, `get_leaflet_section`. It is built with the official Python SDK ([repository](https://github.com/modelcontextprotocol/python-sdk)) and runs over stdio locally. It contains no logic of its own, so a check made through MCP and a check made through the API return the same `CheckResult`. A test asserts that for every golden case.

### 3.9 Tracing

All spans are created in one module, `llm/tracing.py`, using the OpenTelemetry GenAI attribute names. Those conventions are still marked "Development" and moved to their own repository in June 2026, so names can change ([status summary](https://dev.to/azena-ai/opentelemetrys-genai-semantic-conventions-are-not-stable-yet-heres-what-actually-shipped-in-2026-3mke)). Keeping them in one file makes a rename a one-file change.

| Mode | Data | Exporter |
| --- | --- | --- |
| Local, real records | Real | None. Spans go to a local log with identifiers and free text redacted |
| Evaluation and cloud demo | Synthetic only | The hosted viewer |

Each span records the task, model ID, prompt file hash, token counts, latency and validator outcome. Whether Braintrust ingests OpenTelemetry spans directly should be confirmed at setup. If it does not, its SDK is called from the same module and nowhere else.

### 3.10 Deployment

Unchanged from the earlier design: Docker Compose locally with real data, and a cloud demo on a scale-to-zero container service with a free-tier Postgres, holding synthetic data only, defined in Terraform.

## 4. Evaluation design

### 4.1 Principles

The approach follows Anthropic's guide to evaluations ([Demystifying evals for AI agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)), adapted to a system whose most important path has no model in it.

- **Prefer code-based graders.** The guide describes them as fast, cheap, objective and reproducible, and model-based graders as flexible but non-deterministic and in need of calibration against people. Every gate here is code-based.
- **Separate regression from capability.** Regression suites "should have a nearly 100% pass rate" and exist to catch backsliding. Capability suites start low and give "a hill to climb". The golden set is a regression suite. The model benchmark is a capability suite.
- **Grade the outcome, not the path.** A case passes on its result state, findings and citations, whatever happened in between.
- **Test both directions.** "Test both the cases where a behavior should occur and where it shouldn't." A golden set made only of allergy matches would reward a system that alerts on everything.
- **Start small and read the outputs.** The guide suggests 20 to 50 tasks as a start, and says graders cannot be trusted until transcripts and grades have been read by a person.

### 4.2 What is evaluated, layer by layer

| Layer | Question | Model involved | Runs |
| --- | --- | --- | --- |
| L0 Unit tests | Does each rule, validator and precedence row behave as specified? | No | Every commit |
| L1 Data quality | Did each product resolve to ingredients, and does every rule have a citation whose quote exists? | No | Every ingestion and every commit |
| L2 Golden set | Does a confirmed input produce the expected result state, findings and citations? | No | Every commit. **Release gate** |
| L3 Model tasks | How well does each model extract, structure intake and explain? | Yes | On demand and monthly |
| L4 End to end | From a raw photo or text to the final result, with a scripted confirm step | Yes | On demand and monthly |
| L5 Cost and latency | What does a check cost and how long does it take, per model? | Yes | With L3 and L4 |

L2 is deliberately model-free. It starts from the confirmed fields, which is exactly where the deterministic path starts in production, so it can run on every commit with no network and no cost.

### 4.3 Golden cases

A golden case is one input with a known correct result that traces to a published passage.

```yaml
id: allergy-class-003
category: class_cross_reactivity
split: dev                      # dev or heldout
patient: evals/fixtures/patients/synthetic_004.yaml
new_medicine:
  product_name: "<product name as printed>"
  market: IE
  form: capsule
  route: oral
expected:
  state: MATCH_FOUND
  highest_category: high
  findings:
    - kind: class_cross_reactivity
      matched_record: penicillin-class
      rule: "<rule id>"
  unresolved: []
source:
  document: "<SmPC title and version date>"
  section: "4.3"
  quote: "<copied verbatim from the fetched document>"
provenance:
  written_by: human             # human, or model_drafted_human_accepted
  reviewed_on: null
```

Placeholders are intentional. Quotes are copied from documents fetched during the data spike, never written from memory.

**Categories and the first 20 cases.** The split is weighted toward the ways a check can go wrong, not toward the common case.

| Category | Expected state | First 20 | Why it is there |
| --- | --- | --- | --- |
| Direct active-substance match | `MATCH_FOUND` | 3 | The basic case |
| Same substance sold under another brand or in another market | `MATCH_FOUND` | 2 | Medicine resolution: two different product records lead to the same substance |
| Same substance, different route | `MATCH_FOUND` | 1 | Matching is by substance, not route |
| Salt or ester form of a recorded substance | `MATCH_FOUND` | 1 | Name variants |
| Excipient match | `MATCH_FOUND` | 2 | The project's differentiator |
| Class cross-reactivity | `MATCH_FOUND` | 2 | Needs the rule table |
| Severe interaction with a current medicine | `MATCH_FOUND` | 2 | F2 |
| Similar-looking name, different substance | `NO_MATCH_IN_SOURCES` | 2 | Must not alert, and must not mis-resolve |
| Unrelated medicine, everything resolved | `NO_MATCH_IN_SOURCES` | 2 | The balancing negative cases |
| Unknown product | `COULD_NOT_CHECK` | 1 | Fail closed |
| Product known, excipients unavailable | `COULD_NOT_CHECK` | 1 | Partial resolution |
| Finding plus an unresolved item | `MATCH_FOUND` with `unresolved` listed | 1 | Precedence rule |

The set grows to 150 to 200 cases in the same proportions, and every rule added to a rule table brings at least one case with it.

**Two splits.** Development cases are visible while building and are what the gate runs on. Held-out cases are written in a separate sitting, stored apart, and run only for a reported estimate. A held-out failure is never fixed by reading the case and patching for it. The fix is made from the failure category, and the case is then retired into the development set and replaced.

### 4.4 Metrics and gates

Gates block a release. Tracked metrics are reported per run and per model.

The metrics fall into two groups. **Performance metrics** measure how correct the system's outputs are against labelled expected results. "Performance" here means predictive quality, as in machine learning, not speed. **Other metrics** measure whether output and data constraints hold, and what the system costs to run.

#### Performance metrics

**Check correctness** (deterministic path, golden set, no model)

| Metric | Definition | Scorer | Gate |
| --- | --- | --- | --- |
| Allergy recall | Expected allergy findings that were raised | Exact comparison | 100% |
| Interaction recall, severe | Expected severe interaction findings that were raised | Exact comparison | 100% |
| Correct abstention | Cases expected `COULD_NOT_CHECK` that returned it | Exact comparison | 100% |
| **Mis-resolution** (new) | Inputs resolved automatically to a substance other than the expected one | Exact comparison | 0 cases |
| False alerts | Findings raised on cases with none expected. This is the precision side of recall | Exact comparison | Tracked |

**Model task quality** (per model, in the benchmark)

| Metric | Definition | Scorer | Gate |
| --- | --- | --- | --- |
| Extraction accuracy | Fields read correctly | Exact match per field after normalisation | At least 98% (target) |
| **Wrong and confident** (new) | Extracted fields that are wrong and were not flagged low-confidence | Exact comparison plus the confidence flag | Tracked, aim for 0 |
| Intake accuracy | Proposed record fields matching the labelled record. Reported separately for the anaphylaxis flag | Exact match per field | Tracked |
| Citation faithfulness | Shown quotes that exist in the cited chunk | String match | 100% |
| **Unsupported claims** (new) | Explanation sentences outside the quote that the cited passage does not support | Model-graded, see 4.6 | Tracked, not gated |
| Retrieval recall at 5 | Labelled questions whose correct chunk is in the top five | Exact comparison | Tracked |

#### Other metrics

**Output and data constraints** (pass or fail, no labelled expected result needed)

| Metric | Definition | Scorer | Gate |
| --- | --- | --- | --- |
| Prohibited claims | Outputs with no reassurance claim and no dose or treatment advice (section 3.7) | Rule-based phrase match over every template and every model-written output in the run | 100% |
| Deletion | Rows, logs or traces left after an account is deleted | The deletion test | 0 |

**Coverage and operations**

| Metric | Definition | Scorer | Gate |
| --- | --- | --- | --- |
| Could-not-check share | Products ending in `COULD_NOT_CHECK`. This is the data coverage number | Count | Tracked |
| Explanation drop rate | Explanations discarded by a validator | Count | Tracked |
| Cost | Model spend per 100 checks, per model | Measured | Tracked |
| Latency | Time per check, median and 95th percentile, per model | Measured | Tracked |

Notes on the three new metrics:

- **Mis-resolution** exists because of the silent failure in section 3.4. It is the one false-negative path that fail-closed does not cover.
- **Wrong and confident** is more useful than accuracy for F4. A wrong field that is flagged gets corrected by the user. A wrong field that looks confident may be confirmed without a second look.
- **Unsupported claims** closes a gap in the quote check. The quote check proves the quote is real. It does not prove the sentences around the quote say only what the passage says.

Citation faithfulness is enforced twice. At runtime the validator drops any explanation whose quote is not found, so users never see a failing one. In evaluation, the validator itself is tested with adversarial fixtures: an invented quote, a real quote attributed to the wrong chunk, and a quote with one number changed.

### 4.5 What a 100% gate does and does not show

A gate that passes on every case proves that those cases pass. It does not show the real miss rate is zero. With no misses in *n* independent cases, the 95% upper bound on the true miss rate is about 3 divided by *n* (the [rule of three](https://en.wikipedia.org/wiki/Rule_of_three_(statistics))).

| Held-out cases, all passing | 95% upper bound on the miss rate |
| --- | --- |
| 20 | about 15% |
| 50 | about 6% |
| 100 | about 3% |
| 200 | about 1.5% |

Two consequences:

- Published results quote the held-out result with its interval, for example "0 misses in 50 held-out cases, 95% upper bound 6%", and never "100% recall" alone.
- The bound only describes inputs that resemble the test cases. The could-not-check share and the list of known limitations describe the rest.

Model tasks are not deterministic, so each L3 and L4 case runs three times per model. Reports give the mean and the range, with the model version, prompt file hash and dataset hash recorded.

### 4.6 The one model-graded scorer

The unsupported-claims scorer gives a grading model one explanation sentence and the cited passage, and asks whether the passage supports the sentence. It is trusted only after calibration:

1. Label 50 explanation sentences by hand as supported or unsupported.
2. Run the grader on them and report how often it agrees with the labels, separately for each label.
3. Re-run the calibration whenever the grading model or its prompt changes.

Until agreement is measured and published, the metric is reported as experimental. It never becomes a gate, because a non-deterministic gate fails builds at random.

### 4.7 Multi-model benchmark

The benchmark answers one question: which model should run each task. Users see one result. The comparison lives in the evaluation, not in the product.

- **Matrix**: three or four models, including at least one small, cheap one, across the extract, intake and explain tasks.
- **Held constant**: prompt files, schemas, cases, and the validators. Only the model changes.
- **Output**: one row per model and task with the task metrics, cost per 100 checks, and latency. Written to `docs/benchmarks/<date>/results.json` and a Markdown table.
- **Budget**: a hard spending cap on each provider account, and a run on demand or monthly, never per commit.

Because the verdict path has no model, every model scores the same on the L2 gates by construction. That is the point of the architecture, and the benchmark table should say so in one line.

### 4.8 Runner and CI

```text
evals/
  cases/dev/            golden cases, YAML
  cases/heldout/        run only by the held-out target
  fixtures/             synthetic patients, labelled images, labelled intake narratives
  scorers/              one plain-Python function per metric, each with unit tests
  runner.py             loads cases, calls the same entry points as the app, applies scorers
  recorded/             saved model responses for replay
```

| When | What runs | Network | Blocks merge |
| --- | --- | --- | --- |
| Every pull request | Lint, type check, unit tests, L1 data checks, L2 golden set, deletion test | No | Yes |
| Every pull request | L3 in replay mode: validators and parsers run against saved model responses | No | Yes |
| On demand and monthly | L3 and L4 live against real models, then the benchmark report | Yes | No, results are reviewed |
| Before a published result | Held-out set | No for L2, yes for L4 | No, reported with its interval |

Replay mode tests our parsing and validation code against real past outputs without spending money. It says nothing about current model behaviour. Only the live run does.

The runner calls the same functions as the API routes, so the benchmark measures the real path and not a copy of it.

### 4.9 Traceability to failure modes

| Failure mode | Evaluated by |
| --- | --- |
| F1 Missed allergy match | Allergy recall gate, mis-resolution gate, correct abstention gate, L1 data checks |
| F2 Missed interaction | Severe interaction recall gate |
| F3 Wording read as reassurance | Prohibited-claims gate |
| F4 Wrong extraction | Extraction accuracy, wrong-and-confident rate |
| F5 Invented explanation | Citation faithfulness gate, validator adversarial fixtures, unsupported claims |
| F6 Stale source data | Unit test that a changed document hash triggers re-parsing and a golden re-run |
| F7 Allergy summary wrong or outdated | Unit test that suspected records are labelled and not merged |
| F8 Alert fatigue | False alerts, tracked per release |
| F9 Health data leaves the user's control | Deletion gate, fixture check that all patients are synthetic, exporter-off test in local mode |
| F10 Mistranslated allergy summary | Stored-string completeness test, and a check that a translated summary has the same substances and categories |

### 4.10 Limits of this evaluation

- Expected results come from published text, not from an allergy specialist. A rule that the sources state wrongly or incompletely will pass every test.
- The person who writes the rules also writes most of the cases, so a shared misunderstanding can hide in both. The held-out set, written separately, reduces this but does not remove it.
- Synthetic patients are simpler than real records.
- Coverage is limited to products whose documents can be fetched and parsed. The could-not-check share is published so this is visible.

## 5. Build order and open decisions

The order in the README roadmap stands. This design adds detail to three of its steps:

1. **Data spike** (current stage). It now also answers: can product names be resolved by exact and synonym match alone, and how often is a fuzzy candidate list needed?
2. **First 20 golden cases**, in the categories and counts of section 4.3, with the case file format above.
3. **Repo skeleton and CI**, including the import test for `core/`, the precedence truth-table tests, and an empty `evals/runner.py` that already runs in CI against a stub.

Open decisions:

- Which two providers get the first gateway adapters, and which models enter the benchmark.
- Whether Braintrust accepts OpenTelemetry spans directly (confirm at setup).
- Whether the LangGraph intake experiment and the KAG comparison are worth their time in month three, decided once v1 gates pass.

## Sources

Opened on 2026-12-08 unless noted.

- Anthropic, [Building effective agents](https://www.anthropic.com/research/building-effective-agents)
- Anthropic, [Demystifying evals for AI agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents), January 2026
- LangChain, [LangGraph overview](https://docs.langchain.com/oss/python/langgraph/overview) and [LangGraph v1 release notes](https://docs.langchain.com/oss/python/releases/langgraph-v1)
- LangChain, [LangChain and LangGraph 1.0 announcement](https://www.langchain.com/blog/langchain-langgraph-1dot0), October 2025
- LangChain, [pricing](https://www.langchain.com/pricing) and [Trace with OpenTelemetry](https://docs.langchain.com/langsmith/trace-with-opentelemetry)
- Braintrust, [Plans and limits](https://docs.braintrust.dev/plans-and-limits)
- Langfuse, [pricing](https://langfuse.com/pricing), [self-host pricing](https://langfuse.com/pricing-self-host), [self-hosting](https://langfuse.com/self-hosting), [Joining ClickHouse](https://langfuse.com/blog/joining-clickhouse)
- UK AI Security Institute, [Inspect](https://inspect.aisi.org.uk)
- Ragas, [Faithfulness](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/faithfulness/) (linked, not re-read today)
- OpenSPG, [KAG README](https://raw.githubusercontent.com/OpenSPG/KAG/master/README.md) (copy retrieved September 2026)
- Snyk, [How a poisoned security scanner became the key to backdooring LiteLLM](https://snyk.io/articles/poisoned-security-scanner-backdooring-litellm)
- Azena, [OpenTelemetry's GenAI semantic conventions are not stable yet](https://dev.to/azena-ai/opentelemetrys-genai-semantic-conventions-are-not-stable-yet-heres-what-actually-shipped-in-2026-3mke), July 2026
- Model Context Protocol, [Python SDK](https://github.com/modelcontextprotocol/python-sdk) (linked, not re-read today)
- Alexey Grigorev, [What 1,000+ job descriptions reveal about the AI engineer role in 2026](https://aishippingblog.com/p/what-1000-job-descriptions-reveal)
- InterviewStack, [AI engineer skills companies want in 2026](https://dev.to/gnana_6392e836fd500a957dc/ai-engineer-skills-companies-want-in-2026-3449-posting-analysis-5f9l)
- Wikipedia, [Rule of three (statistics)](https://en.wikipedia.org/wiki/Rule_of_three_(statistics)) (linked, not re-read today)
