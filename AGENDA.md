# Funcef — Advanced Databricks Training: Agenda

> Source of truth for slide generation. One section per block; every block uses the same fields.
> Research dates: 2026-12-09 for days 4 and 5, block 2.1 to 2.3 feature status and the block 3.4 reference; 2026-12-14 for day 1 and block 2.4; 2026-12-15 for blocks 3.1 to 3.3. Feature status and dates come from web research (Exa, Tavily, Firecrawl, web search) and must be re-checked in the Funcef workspace before they go on a slide.

## 1. Overview

| Item | Value |
|---|---|
| Audience | 10 to 15 seasoned data engineers at Funcef (Azure Databricks, Unity Catalog, Oracle sources) |
| Starting point | The team already runs its own ingestion framework and an end-to-end pipeline engine. Ingestion is out of scope. |
| Aim | Unlock what the team does not use yet: context engineering, agent tools and multi-agent systems, then the 2026 changes in pipelines, warehousing, bundles, governance and cost |
| Format | 5 days, 3 hours per day, 09:00–12:00, live and online |
| Structure | 20 blocks, 4 per day, 40 minutes each |
| Block recipe | What is new, tips from the trenches, quick live demo, Q&A |
| Language | English |
| Dates | Monday 14 to Friday 18 December 2026 |

### Daily timetable

| Time | Segment |
|---|---|
| 09:00–09:10 | Recap of the previous day and the question of the day. On Monday this slot is the week kickoff. |
| 09:10–09:50 | Block 1 |
| 09:50–10:30 | Block 2 |
| 10:30–10:40 | Break |
| 10:40–11:20 | Block 3 |
| 11:20–12:00 | Block 4 and the hand-off to the next day |

### Inside one 40-minute block

| Minutes | Segment | Slide(s) |
|---|---|---|
| 0–3 | Why this matters at Funcef | 1 — Problem |
| 3–15 | What is new in 2026 and how it works | 2 — What changed · 3 — How it works |
| 15–25 | Tips from the trenches | 4 — Field notes · 5 — Limits that bite |
| 25–35 | Quick live demo | 6 — Demo script |
| 35–40 | Q&A and the progressive case step | 7 — Takeaways |

### Status legend

`GA` generally available · `Preview` public preview · `Beta` beta, usually needs enablement · `Announced` no availability date · `(verify)` sources disagree or only one source was found.

## 2. Storyline

One dataset runs through the whole week: Funcef participants and their contributions, and one business question, **"will this participant withdraw the balance or convert it into a benefit?"** The case is only the thread. Each block is about a feature family; the case gives every demo the same tables. From Monday the class builds one **retention agent** on that data. On Wednesday a pipeline feeds it tables and documents. Then the week ships it, governs it and pays for it.

| Day | Date | Act | Question of the day | Hand-off line |
|---|---|---|---|---|
| 1 | Mon 14 Dec | Context engineering | What should an agent see, and how do we prove a change helped? | "We know what the model should see. Now give it tools and colleagues." |
| 2 | Tue 15 Dec | Tools and multi-agents | What can agents reach, and how do several work together? | "The agents work. The data under them has to be fast and correct." |
| 3 | Wed 16 Dec | Data pipelines that feed agents | How does a file that lands this morning become a correct answer by noon? | "It works in the workspace. How does it reach production?" |
| 4 | Thu 17 Dec | Declarative Automation Bundles | How does a business area deliver through the Funcef pipeline? | "It is in production. Who governs it and who pays for it?" |
| 5 | Fri 18 Dec | Governance, cost and FinOps | How do we protect, watch and pay for what we shipped? | Close: the 90-day roadmap. |

### Name changes to use on every slide

| Old name | Current name |
|---|---|
| Vector Search | AI Search |
| AI Gateway | Unity Gateway |
| Genie Spaces | Genie Agents |
| Databricks Assistant | Genie Code |
| Databricks One | Genie One |
| Databricks Asset Bundles | Declarative Automation Bundles |
| Delta Sharing | OpenSharing |
| Delta Live Tables | Spark Declarative Pipelines |

### Block map

| Day | Block 1 | Block 2 | Block 3 | Block 4 |
|---|---|---|---|---|
| 1 | 1.1 The context window | 1.2 Select: retrieval and memory | 1.3 Compress and isolate | 1.4 Measure the context |
| 2 | 2.1 The context layer on Databricks | 2.2 Tools: Unity Gateway, MCP, skills | 2.3 Agent Bricks | 2.4 Multi-agent systems |
| 3 | 3.1 Data pipelines: techniques and best practices | 3.2 Tables and documents in one pipeline | 3.3 Visual data prep and Genie Agents | 3.4 Fast and correct: storage, warehouse, serving |
| 4 | 4.1 Bundles | 4.2 CI/CD on Azure DevOps | 4.3 Testing | 4.4 The Funcef delivery flow |
| 5 | 5.1 Governance | 5.2 Data quality and lineage | 5.3 Cost and FinOps | 5.4 Operations and roadmap |

---

## Day 1 — Context engineering

### Block 1.1 — The context window as a managed resource

**Goal:** read an agent failure as a context problem and give every step a context budget.

**What is new**
- Context engineering replaced prompt engineering as the working term in mid-2025. Anthropic's goal statement: find "the smallest possible set of high-signal tokens" that makes the outcome likely. [source](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)
- Databricks Certified Context Engineer Associate — exam guide dated August 2026. 45 questions, 90 minutes, USD 200. It covers instructions, retrieval with AI Search, memory on Lakebase and MLflow, MCP, compaction and trimming, Unity Catalog governance, multi-agent context and empirical evaluation. [source](https://www.databricks.com/learn/certification/context-engineer-associate)
- Two halves of the job: the window (what the model sees on each call) and the knowledge (metric definitions, business rules, table relationships). For data agents the second half fails most often. [source](https://delphina.ai/recently-published/what-is-context-engineering-for-ai-agents)
- Four operations, each with a different price: load eagerly, fetch just in time, compact, hand to a sub-agent. Writing state outside the window is what makes the other four safe. [source](https://blogs.oracle.com/developers/what-is-context-engineering-the-four-operations-that-decide-whether-your-agent-survives-production)
- Context rot: a model accepts far more tokens than it uses dependably. GPT-4o accepts 128,000 tokens and held up to about 8,000 on the NoLiMa test (as reported in the same source).

**From the trenches**
- In a production tutor agent, retrieved payloads and old tool outputs dominated the input, not the chat history. Each call could pull up to 100k tokens of retrieved material and turns landed near 200k input tokens. [source](https://www.louisbouchard.ai/context-engineering-2026/)
- Same system: median time to first token was about 22 seconds below 100k input tokens and about 76 seconds above 800k. Same source.
- Lost in the middle: on a twenty-document window, accuracy started near 75%, fell to the mid-forties for facts in the middle, and that dip was below the score with no documents at all (chart shown in the same talk).
- Stale context fails quietly: "the SQL runs, the chart renders, and the number is wrong" (vendor source). [source](https://delphina.ai/recently-published/what-is-context-engineering-for-ai-agents)
- The context budget is a per-step table: instructions, live task state, retrieved evidence, memory, tool definitions, each with a loading policy. [source](https://blogs.oracle.com/developers/what-is-context-engineering-the-four-operations-that-decide-whether-your-agent-survives-production)

**Quick demo**
1. Ask an agent "why is this participant likely to withdraw?" with every tool and every table description loaded. Open the MLflow trace and read the input tokens per span.
2. Fill in the context budget table for that step on screen.
3. Remove the unused tools and scope the retrieval. Run again and compare tokens, latency and the answer.

**Progressive case step:** the retention question gets a context budget.

**Limits that bite:** the dependable-length numbers come from 2024 and 2025 benchmarks; the source found no such measurement for current frontier models. Measure on your own workload.

### Block 1.2 — Select: retrieval, just-in-time context and memory

**Goal:** decide what is loaded on every step and what is fetched only when a step needs it.

**What is new**
- Just-in-time loading: keep identifiers in context (paths, stored queries, links) and fetch the content on demand. [source](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)
- Skills are just-in-time instructions: names and short descriptions stay visible, bodies load only on use. Unity Catalog agent skills — `Beta` (Aug 2026). Detail in block 2.2.
- Agent memory on Lakebase — `Beta`. A workspace admin turns on the "Agent Memory Sessions" preview. A memory store holds entries with `actor_id`, `path`, `content` and a `description` used for retrieval; agents list or search them. [source](https://docs.databricks.com/aws/en/agents/agent-memory/managed-memory)
- Sessions hold the state of one interaction; memory holds durable facts across interactions. [source](https://docs.databricks.com/aws/en/agents/custom-agents/stateful-agents)
- Memory pipelines — `Beta`. Distill, merge and maintain: they read a session store and write durable facts to a memory store. Manual, scheduled about every 24 hours, or always-on. Needs `databricks-agentbricks` 0.7.0 or above. [source](https://docs.databricks.com/aws/en/agents/agent-memory/memory-pipelines)
- Self-managed agent memory on Lakebase is now labelled legacy.

**From the trenches**
- Order of context for a Genie Agent: well-documented datasets first, then example SQL, then SQL expressions, and plain-text instructions last and sparingly. Too many instructions hurt. Aim for about five tables; 30 is the hard limit per agent. [source](https://community.databricks.com/t5/data-engineering/context-engineering-for-genie/td-p/164453)
- "Whatever your benchmark questions fail on" decides what goes into the context layer. Do not model everything up front. Same source.
- GraphRAG against plain hybrid retrieval on 41 real cases: both cited the correct source every time and tied on recall at 76%. GraphRAG sent 61% more input tokens and cost 44% more per turn. The team kept hybrid retrieval. [source](https://www.louisbouchard.ai/context-engineering-2026/)
- A memory pipeline can rewrite, merge, split or delete any entry under an actor it processes, including entries the agent saved itself (documented). [source](https://docs.databricks.com/aws/en/agents/agent-memory/memory-pipelines)
- API calls must pass `"actor"`, or memory splits per session (CLI 0.5.1, single source). [source](https://qiita.com/taka_yayoi/items/d2eaadcf24c378a824d7)

**Quick demo**
1. Create a memory store, save one preference for an actor and search for it.
2. Start a second session and show the recall. Repeat without the actor and show the split.
3. Run a memory pipeline over the session store and read what it kept and what it skipped.

**Progressive case step:** the retention agent remembers which plan and which source of truth each analyst works with.

**Limits that bite:** memory is Beta: 50 stores per workspace and access control at store level only. Scheduled pipelines run about every 24 hours with no cron option. One pipeline per pair of stores and one run at a time. Always-on runs start after 10 new items or 30 minutes of inactivity. Billing is the Lakebase instance plus serverless compute and model calls.

### Block 1.3 — Compress and isolate: compaction, caching and sub-agents

**Goal:** choose when to compact, protect the rules that must survive, and decide what a sub-agent may return.

**What is new**
- The compaction ladder, cheapest first: truncate one tool output, trim to the last N turns, clear consumed tool results; then summarize with a model; then offload detail to files and keep a pointer. [source](https://www.louisbouchard.ai/context-engineering-2026/)
- Prompt caching changes the math. A cache hit needs the earlier context resent unchanged, so every summary rewrites the prefix and is billed at full price. Same source.
- The Manus team calls the cache hit rate "the single most important metric for a production-stage AI agent" and reported cached input at USD 0.30 against USD 3 per million tokens on Claude Sonnet (as quoted in the next source).
- Isolation: a sub-agent keeps its trace out of the parent's window. The parent receives a claim in place of evidence. [source](https://blogs.oracle.com/developers/what-is-context-engineering-the-four-operations-that-decide-whether-your-agent-survives-production)
- Long-horizon techniques named by Anthropic: compaction, structured note-taking and sub-agent architectures. [source](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)

**From the trenches**
- With prompt caching, keeping the full history beat every summarization strategy tested on cost, latency and recall at once. [source](https://www.louisbouchard.ai/context-engineering-2026/)
- Capping every tool output at a stable size cut cost per turn by 38% with no measurable loss in recall. It shrinks the context without rewriting the cached prefix. Same source.
- Name the constraint before compacting: the window does not fit, the cached input price is above roughly USD 0.55 per million tokens, or quality rot was measured. Same source.
- ConstraintRot benchmark, June 2026: 1,323 runs over seven model families. When the policy survived the summary, violations stayed at zero; when the summary dropped it, they reached 38%. Single-author preprint, not replicated. [source](https://blogs.oracle.com/developers/what-is-context-engineering-the-four-operations-that-decide-whether-your-agent-survives-production)
- Sub-agent failure modes: a confident summary of a failed search, and inherited credentials. Same source.

**Quick demo**
1. Give the agent the rule "never show a CPF or a balance" at turn 1. Run a long session, force a summary and probe the rule.
2. Pin the rule in the instructions, outside the summarized history. Probe again.
3. Cap the tool outputs and compare tokens per turn in the trace.

**Progressive case step:** the rule about CPF and balance survives a long session.

**Limits that bite:** these results are from one workload and one preprint. The price threshold depends on the provider. Whether Unity Gateway reports cached tokens is not confirmed (see the checks).

### Block 1.4 — Measure the context: tracing and evaluation

**Goal:** prove that a context change helped, with traces, benchmark questions and judges.

**What is new**
- MLflow 3: tracing `GA`, trace storage in Unity Catalog `GA` (Jul 2026), evaluation with judges `GA`, production monitoring `Beta`.
- The same scorers run offline and in production, so development and monitoring share one definition of quality. [source](https://docs.databricks.com/aws/en/mlflow3/genai/eval-monitor/concepts/eval-harness)
- Multi-turn judges score a whole conversation; the assessment is attached to the first trace of the session. [source](https://docs.databricks.com/aws/en/mlflow3/genai/eval-monitor/production-monitoring)
- The certification lists "evaluating context engineering decisions empirically" as an exam topic. [source](https://www.databricks.com/learn/certification/context-engineer-associate)

**From the trenches**
- Write the benchmark questions with expected answers before tuning anything, then iterate against them. [source](https://community.databricks.com/t5/data-engineering/context-engineering-for-genie/td-p/164453)
- One team's production defaults scored 38% on memory probes and cost twice as much as doing nothing, yet a blind judge rated the answers as good. Answer quality alone does not show forgetting; add recall probes. [source](https://www.louisbouchard.ai/context-engineering-2026/)
- Track cache hit rate, abnormally long outputs and user frustration. Same source.
- Without a Unity Catalog trace location, an experiment caps at 100,000 traces (vendor source). Sample expensive judges at 0.05 to 0.2. [source](https://docs.databricks.com/aws/en/mlflow3/genai/eval-monitor/production-monitoring)

**Quick demo**
1. Write ten benchmark questions with expected answers for the withdrawal case.
2. Run `mlflow.genai.evaluate()` on two versions of the context from block 1.1.
3. Open one failing trace and find the missing or buried context.

**Progressive case step:** the retention agent has a benchmark set and a baseline score.

**Limits that bite:** production monitoring is Beta. Judges cost tokens. Judges miss recall failures unless a probe asks for the fact.

---

## Day 2 — Tools and multi-agents

### Block 2.1 — The context layer on Databricks: Genie Ontology, metric views and AI Search

**Goal:** give people and agents one governed definition of each metric and one searchable index of the plan regulations.

**What is new**
- Genie Ontology — `GA` (9 Nov 2026). Modeled knowledge (metric views, Domains, Pages, certification) plus knowledge learned from queries and dashboards. External agents read it through `system.ai.genie_one_mcp`. [source](https://pub.towardsai.net/giving-your-ai-coworker-enterprise-context-with-databricks-genie-a3bc8113790f)
- Domains and Discover — `GA` (8 Oct 2026). Pages — `GA` (11 Nov 2026). Wikis — `Beta`. Business Glossary — `Announced`.
- Metric views: parameters `GA` (Nov 2026), window measures `GA` (Oct 2026), relationships `Beta` (30 Oct), materialization `Preview`.
- AI Functions: `ai_parse_document` `GA` (Apr 2026), `ai_extract` `GA` (Jun 2026), `ai_classify` `GA`, `ai_query` `GA` (Jun 2026). `ai_prep_search`, `ai_search`, `ai_enrich` — `Beta`.
- AI Search (formerly Vector Search): storage-optimized endpoints `GA` (May 2026), hybrid search `GA`, reranker `GA` (Dec 2025), full-text search `Beta`. Empty endpoints are free (Mar 2026). Lakebase Search — `Beta`.

**From the trenches**
- Treat metric views as the anchor of the context layer. How the Ontology weighs each input is only partly documented, so build the documented parts first. [source](https://community.databricks.com/t5/data-engineering/context-engineering-for-genie/td-p/164453)
- Accuracy before and after curation, as reported by three teams: 8 of 15 to 12 of 15; 60–70% to 80–90%; 40% to 97% with metric views. Collected by a competing vendor; the original reports were not opened. [source](https://colrows.com/blogs/databricks-genie-semantic-layer)
- "Certify your top twenty metrics first." [source](https://community.databricks.com/t5/community-articles/databricks-as-a-semantic-engine-why-the-semantic-layer-was-never/td-p/165741)
- Without metric view relationships, Genie guessed the joins and sometimes got them wrong. [source](https://www.advancinganalytics.co.uk/blog/why-databricks-metric-view-relationships-form-the-cornerstone-of-the-semantic-layer-in-the-agentic-era)
- AI Search: default to Triggered sync; Continuous raises cost over time. Dropping a column or changing a type breaks the sync until the index is rebuilt. Idle endpoints keep billing. [source](https://queryplane.com/blog/databricks-vector-search-in-practice/)
- `ai_parse_document` was unreliable for exact names and identifiers on digital PDFs. PyMuPDF plus `ai_query` was cheaper; keep `ai_parse_document` for scans and complex tables (single source). [source](https://community.databricks.com/t5/generative-ai/testing-ai-parse-document-vs-pymupdf-for-pdf-extraction/td-p/151056)

**Quick demo**
1. Ask Genie "what is the withdrawal rate this year?" over the raw tables.
2. Create a metric view for withdrawal rate, certify it and add it to a Domain. Ask again and compare the answer and the citation.
3. Parse one plan-regulation PDF, index the chunks and run one question with hybrid search and the reranker.

**Progressive case step:** "withdrawal rate" exists as one certified metric and the plan regulations are searchable.

**Limits that bite:** metric view materialization is not allowed on sources with row filters or masks (single source). Storage-optimized endpoints support Triggered sync only. Hybrid search caps the query at 1,024 words and uses about 4x the resources of ANN. `ai_parse_document` takes 500 pages and 100 MB per document. For Brazil, Genie Agents Agent mode, AI Functions v2, pay-per-token models and the reranker are listed as "Available*". [source](https://learn.microsoft.com/en-us/azure/databricks/resources/designated-services)

### Block 2.2 — Tools: Unity Gateway, MCP and skills

**Goal:** put one governed door in front of every model, tool, skill and coding agent.

**What is new**
- Unity Gateway (formerly AI Gateway) — `GA` (Aug 2026); API `GA` (Sep 2026). Models, MCP services, agents and skills are Unity Catalog securables.
- Budgets with daily thresholds (12 Nov 2026). Custom Python policies — `Beta` (11 Nov). Insights — `Beta` (17 Nov). Smart Routing — `Beta`.
- Governs Claude Code, Codex and Copilot through the `ug` CLI. Admins set default models, MCP servers, skills and spending policies in one place. [source](https://www.databricks.com/blog/deploy-and-manage-coding-agents-scale-unity-gateway-cli)
- Managed MCP services in `system.ai`: `genie_one_mcp` `GA` (Sep 2026); `dbsql`, `sandbox`, `web_search` — `Beta`.
- Unity Catalog agent skills — `Beta` (Aug 2026). A skill is a folder in the open `SKILL.md` format, published to a schema and shared by grant. Sharing through the Marketplace `GA` (24 Nov 2026). [source](https://www.databricks.com/blog/make-your-agents-experts-databricks-marketplace-skills)

**From the trenches**
- At Databricks itself, 500 to 1,000 engineers hit a single monthly limit every month. The fix was a small daily limit with self-service acknowledgement plus a high monthly limit with manager approval (vendor source). [source](https://www.databricks.com/blog/how-databricks-manages-its-own-coding-agent-spend-unity-ai-gateway-budgets)
- Budgets are approximate. In-flight requests are not interrupted, and provisioned throughput and direct Model Serving traffic are not tracked. [source](https://learn.microsoft.com/en-us/azure/databricks/ai-gateway/budgets)
- Agents match a skill by its description, so a skill that matches every task is picked for every task. Keep skills narrow. [source](https://hiflylabs.com/blog/2026/10/8/databricks-unity-gateway-coding-agents)
- The SQL MCP felt production-ready; default agents to `execute_sql_read_only`. The Genie MCP misroutes when agent descriptions are generic (single source). [source](https://community.databricks.com/t5/community-articles/mcp-on-databricks/td-p/160791)
- A grant on an external MCP server is not a grant on what its tools do. Read the tool list before sharing (single source). [source](https://www.getorchestra.io/guides/databricks-mcp)
- Gateway rate limits did not apply to `ai_query` batch, only usage tracking (2025 thread from the AI Gateway era; re-check on Unity Gateway). [source](https://community.databricks.com/t5/generative-ai/ai-query-not-affected-by-ai-gateway-s-rate-limits/td-p/134257)

**Quick demo**
1. Set a small per-user daily budget on one model service, trip it live and query `system.ai_gateway.usage`.
2. Call `system.ai.dbsql` with `execute_sql_read_only` from a coding agent.
3. Publish one skill that describes the team's pipeline framework and load it in the coding agent through the `ug` CLI.

**Progressive case step:** the models, the tools and the team's framework skill are governed and budgeted.

**Limits that bite:** without the "Enhanced Unity Gateway" preview, Beta MCP services return `The MCP service is administratively suspended.` The workspace endpoint `/api/2.0/mcp/sql` bypasses gateway tracing and policies. The old Genie MCP endpoint reached end of life on 30 Nov 2026. Service principals cannot use MCP tools in Genie Agents.

### Block 2.3 — Agent Bricks: Agent Runtime, CLI and durable execution

**Goal:** build a code-first agent, deploy it and know how it recovers.

**What is new**
- Knowledge Assistant and Supervisor Agent are legacy since 12 Oct 2026. No-code goes to Genie Agents; code goes to the Agent Bricks CLI.
- Agent Bricks CLI — `Beta` (Sep 2026). Agent Runtime hosts agents built with any framework or harness on Databricks Apps.
- AgentKit adds durable execution so that runs survive restarts and crashes. Databricks Sandbox runs agent code in isolation. [source](https://docs.databricks.com/aws/en/agents/concepts/)
- Managed sessions and memory bind to a deployed agent (block 1.2).
- Genie ("always-on Genie") launch on 11 Nov 2026 — `(verify)` scope before presenting.

**From the trenches**
- CLI 0.3.0: a live agent in 188 seconds, but the default model returned 404 and deploy stopped until memory and sessions were unbound. [source](https://wiliamrosa.github.io/posts/agent-bricks-cli-beta-teste-pratico/)
- CLI 0.5.1: `agentbricks dev` does not use bound stores, so memory is off locally (single source). [source](https://qiita.com/taka_yayoi/items/d2eaadcf24c378a824d7)
- Recovery can re-run agent code, so external tool calls must be idempotent. Without an `@app.recover` handler it is off. [source](https://docs.databricks.com/aws/en/agents/deploy/agent-runtime)
- The Knowledge Assistant to Genie Agent migration does not copy examples, traces, permissions or the serving endpoint, and is unavailable when a source is an AI Search index. [source](https://docs.databricks.com/aws/en/agents/agent-bricks/knowledge-assistant-migrate-to-genie-agents)
- Deleting an agent deployment left its Lakebase project behind and later hit the project limit. Clean up projects explicitly. [source](https://medium.com/lab-notes/agent-bricks-cli-beta-on-databricks-free-edition-a-live-agent-in-188-seconds-72839cbca91b)

**Quick demo**
1. `agentbricks init`, then `dev`: show that memory is off locally.
2. `deploy`, bind the memory store from block 1.2 and call the agent.
3. Open the MLflow trace and one judge result from block 1.4.

**Progressive case step:** the retention agent is deployed and answers "why is this participant likely to withdraw, and what does the regulation allow?"

**Limits that bite:** deployment name is 17 characters at most. Model Serving is labelled legacy for agents. Recovery in production has no independent field reports yet.

### Block 2.4 — Multi-agent systems: orchestrator, subagents and Omnigent

**Goal:** split one agent into several only when it pays, and make the routing visible.

**What is new**
- The documented pattern is an orchestrator that treats each subagent as a tool and routes by instructions. Subagent types: another Databricks Apps agent, a Genie Agent through the built-in MCP server, or a serving endpoint. [source](https://docs.databricks.com/aws/en/agents/custom-agents/multi-agent-apps)
- That page and its template (`agent-openai-agents-sdk-multiagent`) use the legacy agent server. New multi-agent systems go through the Agent Bricks CLI. Same source.
- Genie Agents as subagents — `Beta` (Dec 2026).
- Omnigent: an open-source meta-harness (Apache 2.0) that supervises several coding agents in one session, such as Claude Code and Codex, plus custom agents declared in YAML. [source](https://github.com/omnigent-ai/omnigent)
- Omnigent on Databricks — `Beta`. Databricks runs the server; the runner works on your machine or in a Databricks Sandbox; models come through Unity Gateway. [source](https://atlan.com/know/ai-agent/databricks/databricks-omnigent-agent-runtime/)

**From the trenches**
- Description quality decides routing: the orchestrator picks a subagent from its description and from the orchestrator instructions (documented). [source](https://docs.databricks.com/aws/en/agents/custom-agents/multi-agent-apps)
- Granting `CAN_USE` with the service principal's display name succeeds and grants nothing. Use the client ID from `databricks apps get` (documented). Same source.
- `bundle deploy` uploads the app and does not start it. Run `bundle run` (documented). Same source.
- One production team runs a single agent on purpose: "No agent swarm." Start with one agent and split when a measured constraint forces it. [source](https://www.louisbouchard.ai/context-engineering-2026/)
- A sub-agent returns a claim, not evidence. Ask it for sources and identifiers, not only a summary (block 1.3).
- Honest gap: no independent field report was found on Omnigent on Databricks in production.

**Quick demo**
1. Configure an orchestrator with two subagents: a Genie Agent over the certified withdrawal metric and the regulations agent from block 2.3.
2. Ask one question that needs both and open the trace to read the routing.
3. Make one subagent description generic and watch the misroute.

**Progressive case step:** the retention system is an orchestrator with a numbers agent and a regulations agent.

**Limits that bite:** the orchestrator template is on the legacy agent server. `CAN_USE` on a target app cannot be declared in a bundle; grant it after deployment. Service principals cannot use MCP tools in Genie Agents. Omnigent on Databricks is Beta.

---

## Day 3 — Data pipelines that feed agents

**The story.** Two files land on Wednesday at 09:00. The first is the daily extract: one row per change in participants and contributions. The second is a new version of the regulation PDF, in which article 6 changes from 25% to 30% of the sponsor sub-account. On Tuesday the agent answered 25%. By 12:00 it must answer 30%, cite article 6, and use the new balances. Each block moves the two files one step closer to that answer.

| Time | Block | What happens to the two files | The room leaves with |
|---|---|---|---|
| 09:00 | Recap and question of the day | They land in two volumes | The map of the day |
| 09:10 | 3.1 Data pipelines: techniques and best practices | The extract becomes bronze, silver and gold | One pattern for each way data arrives, and a checklist for production |
| 09:50 | 3.2 Tables and documents in one pipeline | The PDF becomes searchable articles, in the same pipeline | A document flow that parses each version once |
| 10:30 | Break | | |
| 10:40 | 3.3 From pipeline to agent: Visual data prep and Genie Agents | Both become an answer | One job from file to agent, and a flow a business area can build |
| 11:20 | 3.4 Fast and correct: storage, warehouse and serving | The answer stays right and fast at full size | A nightly load that updates two tables or none |
| 11:55 | Close | The same question again: 25% becomes 30% | A new row on the scoreboard |

Everything in the story is fictional: the plan, the regulation, the new version and every participant. The 25% to 30% change is the one that the fictional board memo of Day 1 said was under study.

### Block 3.1 — Data pipelines: techniques and best practices

**Goal:** choose the right pattern for each source, keep refreshes incremental, and know when a pipeline is ready to run without anyone watching.

**What is new**
- A page of patterns by how data arrives (9 Dec 2026): append flow, AUTO CDC, AUTO CDC FROM SNAPSHOT, REPLACE WHERE, REPLACE USING, materialized view. [source](https://learn.microsoft.com/en-us/azure/databricks/ldp/best-practices/choose-pattern)
- AUTO CDC FROM SNAPSHOT fits "a nightly export, a full read over JDBC". It compares each snapshot with the previous one and applies inserts, updates and deletes. This looks like the closest match to the Oracle D-1 loads at Funcef (inferred; ask the room). Same source.
- REPLACE USING flows — `GA` (Dec 2026): a re-sent file replaces every row that came from its earlier version. Needs DBR 18.2 or above and `SEQUENCE BY`. Same source.
- Materialized view refresh policies and `EXPLAIN CREATE MATERIALIZED VIEW` — `GA` (27 May 2026).
- Standalone materialized views and streaming tables from notebooks on serverless — `GA` (11 Nov 2026). Automatic change data feed — `GA` (31 Aug 2026). Pipeline parameters — `GA` (Oct 2026). Lakeflow Pipelines Editor — `GA` (4 May 2026).
- Genie Migrate, T-SQL to pipelines — `Beta` (13 Nov 2026).

**Techniques: how the data arrives decides the pattern**

| How it arrives | Pattern | In the case |
|---|---|---|
| New rows, never changed | Append flow into a streaming table | `contribuicao` |
| The same row can arrive twice | AUTO CDC, SCD type 1, keyed on the row id | `atendimento` (planted duplicates) |
| One row per change, with an operation and a time | AUTO CDC, SCD type 1 or 2 | `participante` |
| A full copy on every run | AUTO CDC FROM SNAPSHOT | An Oracle table read over JDBC |
| A corrected file, sent again | REPLACE USING | The regulation PDF (block 3.2) |
| A join or an aggregation over all of it | Materialized view | `participante_360`, `taxa_resgate_mensal` |

**Best practices**
- Group tables in one pipeline by domain, cadence and dependency. Split where the owner, the layer or the latency changes. One triggered update runs at most 16 datasets in parallel; the others wait. [source](https://learn.microsoft.com/en-us/azure/databricks/ldp/best-practices/organize-datasets)
- Two pieces of advice in the docs pull in different directions. One page says to separate ingestion from transformation "whenever possible". Another says to keep one domain's bronze, silver and gold together. For this team the first one already holds: its own framework does the ingestion.
- Put an expectation on every table that can receive bad data, and choose `warn`, `drop` or `fail` on purpose. Keep dropped rows in a quarantine table. [source](https://learn.microsoft.com/en-us/azure/databricks/ldp/best-practices/)
- Inside managed tables, processing is exactly once by default. A source that sends a row twice still writes it twice: removing it is your job. [source](https://learn.microsoft.com/en-us/azure/databricks/ldp/best-practices/processing-guarantees)
- Before production: triggered mode, a schedule, failure alerts, a service principal, a bundle with `dev` and `prod`, and parameters instead of fixed catalog names. [source](https://learn.microsoft.com/en-us/azure/databricks/ldp/best-practices/production-readiness)
- Protect tables that cannot be rebuilt with `pipelines.reset.allowed = false`. A full refresh clears the table, and old files may be gone.

**From the trenches**
- Find why a materialized view does full recomputes by reading `planning_information` in its event log. Usual causes: classic compute, no row tracking, a non-incremental query. [source](https://community.databricks.com/t5/community-articles/why-your-materialized-view-keeps-doing-full-recomputes-and-how/td-p/176447)
- `SUM` or `AVG` over FLOAT or DOUBLE can force a full refresh. Cast to DECIMAL. The fallback is silent; only the bill shows it. [source](https://community.databricks.com/t5/data-engineering/declarative-until-it-isn-t-four-sharp-edges-of-lakeflow/td-p/165439)
- Views refreshed every 15 minutes still went full with `CHANGESET_SIZE_THRESHOLD_EXCEEDED`. The threshold is not tunable; use `REFRESH POLICY INCREMENTAL`. [source](https://community.databricks.com/t5/data-engineering/ldp-materialized-view-incremental-refreshes-changeset-size/td-p/154744)
- Row filters, column masks and temporary materialized views force a full refresh. Change data feed is not row tracking. [source](https://community.databricks.com/t5/data-engineering/materialized-view-always-load-full-table-instead-of-incremental/td-p/141339)
- AUTO CDC: two events with the same `SEQUENCE BY` value have no defined order. Use `STRUCT(timestamp, sequence)` (thread summary only). [source](https://community.databricks.com/t5/data-engineering/how-does-auto-cdc-resolve-same-timestamp-tie-in-sequence-by/m-p/172673)

**Quick demo**
1. Run the pipeline once and read the graph: nobody wrote the order of the steps.
2. Show `FULL_RECOMPUTE` in `planning_information` for a gold view that sums a DOUBLE.
3. Cast to DECIMAL, turn on row tracking on the source, and recreate the view with `REFRESH POLICY INCREMENTAL STRICT`.
4. Add this morning's extract and refresh again.

**Progressive case step:** the extract file is now in gold, and gold reads only what changed.

**Limits that bite:** incremental refresh needs serverless and, for most queries, row tracking. NULL sequence values are unsupported in AUTO CDC. No independent field report was found for the Pipelines Editor.

### Block 3.2 — Tables and documents in one pipeline

**Goal:** turn Tuesday's hand-run document notebook into a flow of the same pipeline, so that a new PDF is handled like a new data file.

**The idea.** A RAG pipeline is a data pipeline whose last table is read by meaning. Land, parse, cut and index are bronze, silver, gold and serving. The same rules apply: read each file once, declare the order, test the rows, know what a refresh costs.

| Step | Table | Pattern | Runs again when |
|---|---|---|---|
| Land | `documentos_bronze` | Streaming table over `read_files`, `binaryFile` | A file is new or changed |
| Parse | `documentos_parsed` | Streaming table with `ai_parse_document` | A new version lands. This is the step you pay for |
| Cut | `regulamento_chunks` | REPLACE USING the file path | The same file has a new version |
| Index | `regulamento_chunks_idx` | Delta Sync index, triggered | The job calls `sync()` |

**What is new**
- `ai_parse_document` — `GA`. Runs in pipelines and jobs. Up to 500 pages and 100 MB per file. [source](https://learn.microsoft.com/en-us/azure/databricks/sql/language-manual/functions/ai_parse_document)
- `ai_prep_search` — `Beta`: cuts a parsed document into chunks and adds the title, headers and page to each one. Off in the training workspace on 15 Dec 2026, so the demo cuts by article. [source](https://learn.microsoft.com/en-us/azure/databricks/sql/language-manual/functions/ai_prep_search)
- AI Search reads Delta tables, streaming tables and materialized views, and updates the index incrementally. Portuguese is a supported language for keyword search. [source](https://learn.microsoft.com/en-us/azure/databricks/ai-search/create-ai-search)
- An AI Function can run as its own task in a job, and "processes only the inputs that are new or changed since the previous run" — `Beta`.
- A public bundle example parses documents as a job. [source](https://github.com/databricks/bundle-examples/tree/main/contrib/job_with_ai_parse_document)

**From the trenches**
- Measured on 15 Dec 2026 in the Day 2 notebook: the PDF gives 13 elements and 12 articles; a second run inserts 0 rows because the file hash did not change; hybrid search finds `art-07` and vector search alone misses it.
- By default `read_files` reads each file path once. A corrected PDF saved under the same name is ignored until you set `allowOverwrites`. [source](https://learn.microsoft.com/en-us/azure/databricks/ldp/best-practices/choose-pattern)
- Replace by file, not by article. An update keyed on the article leaves an article in the index after the new version removed it (inferred from how the two patterns work).
- Do not put a model call in a materialized view. A full recompute would send every document to the model again (inferred). Use a streaming table and `pipelines.reset.allowed = false`.
- The access group is set when the file lands and travels to every chunk. Adding it later means indexing again.
- When the regulation changes, the benchmark's expected answer changes too. Version both together, or a correct agent fails the test.

**Quick demo**
1. Ask the agent: "What share of the sponsor sub-account does a participant with 6 years of tenure get on withdrawal?" It answers 25%.
2. Copy version 2 of the PDF over version 1 and run the pipeline. One document is parsed.
3. Read article 6 in `regulamento_chunks`, then call `sync()` on the index.
4. Ask again.

**Progressive case step:** the new regulation is in the index, with its source file and its access group.

**Limits that bite:** the index is not a pipeline table: a triggered index waits for someone to call `sync()`. Changing the index schema means building a new index. REPLACE USING on a document table has not been tested in the training workspace.

### Block 3.3 — From pipeline to agent: Visual data prep and Genie Agents

**Goal:** run the whole path as one job, let a business area build its own step without code, and give the result to a Genie Agent.

**The whole path in one job.** A file arrival starts `retencao_diario`: run the pipeline, sync the index, run the area's visual data prep, then run the benchmark. The Genie Agent is not a task. It reads the tables when someone asks, with that person's permissions.

**What is new: Visual data prep**
- Lakeflow Designer — `GA` (June 2026). You create a **visual data prep**: "a Lakeflow Designer file that holds one data workflow, from sources through transformations to outputs". [source](https://learn.microsoft.com/en-us/azure/databricks/designer/what-is-lakeflow-designer)
- Operators: Source, Filter, Unique, Join, Aggregate, Pivot, AI Function, SQL, Python, Output and others. Each step previews a sample of rows. Genie Code adds or changes operators from a sentence. [source](https://learn.microsoft.com/en-us/azure/databricks/designer/built-in-operators)
- The output can be a table (overwrite, append or merge), a materialized view, or a CSV, Excel or JSON file. Same source.
- The file is a notebook, `<name>.designer.ipynb`. It goes to Git, runs as a job task, and deploys in a bundle with `notebook_task`. It does **not** run as a declarative pipeline. [source](https://learn.microsoft.com/en-us/azure/databricks/designer/production)
- If someone changes an operator's code outside Designer, the canvas locks that operator until the code is generated again. Same source.

**What is new: Genie Agents**
- A Genie Agent can read files in volumes next to tables. It parses and indexes them, keeps the index in sync, and cites the page. Agent mode only. [source](https://learn.microsoft.com/en-us/azure/databricks/genie-agents/volumes)
- Subagents: a Genie Agent can ask other Genie Agents — `Beta`. [source](https://learn.microsoft.com/en-us/azure/databricks/genie-agents/concepts)
- Genie Agents can be declared in a bundle (`genie_agents`, CLI 1.29.0 or above). This is the bridge to Day 4. [source](https://learn.microsoft.com/en-us/azure/databricks/dev-tools/bundles/resources)

**Three ways to give the regulation to an agent**

| Way | Choose it when | What to know |
|---|---|---|
| Attach the volume to the Genie Agent | A folder of documents, no code | Agent mode only. In Brazil South it needs cross-Geo processing. You do not control the chunks |
| A view with one row per article | A short, well-structured document | Works in Chat mode. Measured on 15 Dec 2026: 25%, citing `art-06` |
| The AI Search index, through a tool | Many documents, filters, your own chunks | For the agent in code. Called through Genie, `vector_search` was refused permission on the index (15 Dec 2026) |

**From the trenches**
- Start with five tables or fewer. The limit is 50 tables or views per agent (Azure page of 11 Sep 2026; block 1.2 quotes 30 from an older post). Prefer SQL expressions and example SQL; use text instructions last. [source](https://learn.microsoft.com/en-us/azure/databricks/genie-agents/best-practices)
- Two agents, one question, two answers: **Retenção · contexto** said 65.3% from the metric view; **Retenção · raw** said 64.9% from a table with another definition (measured, 15 Dec 2026).
- Visual data prep suits one area's own flow. Use a declarative pipeline when you need change capture, expectations or incremental refresh across many tables (our recommendation, not a docs quote).
- No independent field report was found for Lakeflow Designer in production.

**Quick demo**
1. New → Visual data prep. Build the retention call list: `participante_360`, keep people with a pending option, remove duplicate contacts, join, count by plan and exit reason.
2. Ask Genie Code for one more step and read what it added.
3. Set the output to a materialized view and add the file to the job.
4. Add the view to **Retenção · contexto** and ask: "Who should we call first, and what does article 6 give them?"

**Progressive case step:** the retention team owns one step of the pipeline, and its Genie Agent answers from the tables and from the new regulation.

**Limits that bite:** files in volumes need Agent mode, managed volumes, and at most 10 volumes per agent. A scheduled visual data prep shows only the last operators' output unless you change the setting. Consumer access to Designer is `Preview`.

### Block 3.4 — Fast and correct: storage, warehouse and serving

**Goal:** keep the answer right and fast when the table has 13 million rows and the load runs every night.

**Three questions, one for each speed**

| Speed | Question | Feature | What to show |
|---|---|---|---|
| Every night, minutes | Can two tables disagree? | Multi-table transactions — `GA`; SQL scripting — `GA` | Both tables update, or neither does |
| Every query, seconds | Why is it slow? | `CLUSTER BY AUTO` — `GA`; query performance insights — `GA` (30 Nov 2026) | One slow query, read and fixed |
| Every lookup, milliseconds | Who serves one participant? | Lakebase — `GA`; Lakehouse//RT — `Beta` | The lookup behind `get_participant` |

**From the trenches**
- `CLUSTER BY AUTO` picked no keys on a small table. Keys appeared after about 1 million rows and an hour of repeated scans. [source](https://community.databricks.com/t5/data-engineering/issue-with-auto-liquid-clustering/td-p/131841)
- `CREATE OR REPLACE TABLE` without `CLUSTER BY AUTO` turns it off and drops the chosen columns. [source](https://community.databricks.com/t5/community-articles/stop-choosing-partition-keys-you-will-regret-a-practical-guide/td-p/175908)
- Size and clusters fix different problems. A slow or spilling query needs a larger size; queued queries need more clusters. [source](https://ruhrdot.com/databricks/business-intelligence/sql-warehouses)
- Lakehouse//RT guardrails are hard limits. A query over the limit fails with an error naming the feature. It does not support Genie Agents or Jobs tasks. [source](https://docs.databricks.com/aws/en/compute/sql-warehouse/real-time)

**Quick demo — "two tables or none"**
1. `BEGIN TRANSACTION` updates `saldo_mensal` and `beneficio_projetado`. Force an error: both roll back. Then `COMMIT`.
2. Open the query profile of one bad query and read the first insight.
3. 11:55, the close: point `data_source` at the new gold, run the benchmark, and ask Monday's question again.

**Progressive case step:** the agent answers from production tables. The scoreboard gets the row `v2 on new data`.

**Limits that bite:** transactions need catalog commits on every table written. Lakehouse//RT is Beta and not confirmed in Brazil South, so Lakebase is the main path. LTAP has no GA date.

### Reference for block 3.4 (not on the timetable)

Until 15 Dec 2026 these were three full blocks. They are kept here for questions from the room and for a follow-up session.

#### Storage and performance

**Goal:** stop hand-tuning tables, pick the right runtime and read a slow query the 2026 way.

**What is new**
- Predictive optimization is on by default for managed tables: it runs OPTIMIZE, VACUUM and ANALYZE.
- Automatic liquid clustering — `GA` (12 Jun 2025). Default on new managed tables through automatic upgrades from 22 May 2026.
- Catalog commits — `GA` (8 May 2026). Unity Catalog coordinates the table across engines. Prerequisite for multi-statement transactions.
- Managed Iceberg — `(verify)`: the earlier research says `GA`; the November 2026 release notes list managed Iceberg tables as `Beta`.
- DBR 18 LTS (Spark 4.1) — LTS since 10 Jun 2026, supported to June 2029. The safe pin for production. DBR 19 — `GA` (23 Jul 2026): JDK 21 only, about 90 Python packages removed, Spark version 4.2 or 4.3 `(verify)`.
- Query performance insights — `GA` (30 Nov 2026). Flags missing statistics, small files, skew and wide projection, with recommendations.
- Serverless performance modes — `GA`. Performance-optimized is the default. Standard mode starts in 4 to 6 minutes and uses fewer DBUs.

**From the trenches**
- `CLUSTER BY AUTO` picked no keys on a small table. Keys appeared after about 1 million rows and an hour of repeated scans. [source](https://community.databricks.com/t5/data-engineering/issue-with-auto-liquid-clustering/td-p/131841)
- `CREATE OR REPLACE TABLE` without `CLUSTER BY AUTO` turns it off and drops the chosen columns. [source](https://community.databricks.com/t5/community-articles/stop-choosing-partition-keys-you-will-regret-a-practical-guide/td-p/175908)
- DBR 19 removes `plotly`, `seaborn`, `openai` and `pyodbc` among others. Run the import check before any upgrade (documented, not a field report). [source](https://learn.microsoft.com/en-us/azure/databricks/release-notes/runtime/19)
- Compare DBUs per run, not rates, using `product_features.performance_target` in `system.billing.usage`. [source](https://datapace.ai/blog/databricks-serverless-pricing)
- No independent field report was found for query performance insights; it is too new. Say so in class and collect the room's experience.

**Demo idea**
1. `ALTER TABLE ... CLUSTER BY AUTO` on a small table. Open the History tab and read the `AUTO LIQUID` "Not applied" reason.
2. Run a deliberately bad query: wide projection, skewed join, no statistics. Open the query profile and read each insight.
3. Fix them one by one and re-run.

**Case step, if taught:** the contributions table is managed with automatic clustering, and its join with participants is profiled and fixed.

**Limits that bite:** automatic clustering needs Unity Catalog managed tables, predictive optimization and DBR 15.4 LTS or above. Standard mode is not available for notebooks. Real-time mode needs Kafka or Event Hubs sources, not Delta.

#### Data warehousing: Databricks SQL in 2026

**Goal:** run a full warehouse workload in SQL, with transactions, on one serverless warehouse.

**What is new**
- Keynote claim: more than 110 new SQL features in the past year. [source](https://www.flexera.com/blog/perspectives/databricks-data-ai-summit-2026/)
- Multi-statement, multi-table transactions — `GA`. Release notes say 22 Jul 2026; the formal announcement came 14–16 Oct 2026 with a staged rollout. Managed Delta and Iceberg with catalog commits. [source](https://tecyfy.com/blog/databricks-transactions)
- SQL scripting — `GA` (11 Feb 2026). Cursors and `INSERT WITH SCHEMA EVOLUTION` (26 Mar). `CREATE OR REPLACE TEMP TABLE` (26 May).
- `QUALIFY` and `NEAREST BY` (29 Jun). `MATCH_RECOGNIZE` — `Beta` (30 Jun). UNIQUE constraints — `Preview` (5 Jun).
- `INSERT ... REPLACE USING/ON` (11 Aug). `SET PATH` (19 Oct). `CREATE OR REPLACE VIEW` keeps grants and tags (2 Dec).
- Warehouses: 5X-Large — `Preview` (Apr 2026). Warehouse activity details — `GA` (13 Jul). Query tags — `GA` (Sep).
- Metric views published to Power BI as semantic models — `Beta` (30 Nov). Excel add-in — `Preview`.
- Migration: Lakebridge — `GA`, free. Genie Migrate — `Beta` (13 Nov).

**From the trenches**
- Set `auto_stop_mins` explicitly in bundles. One deployment omitted it and got 120 minutes; the bundle default is 120 for pro and classic, 10 for serverless. [source](https://select.dev/blog/serverless-sql-warehouse-cost-optimization)
- Size and clusters fix different problems. A slow or spilling query needs a larger size; queued queries need more clusters. [source](https://ruhrdot.com/databricks/business-intelligence/sql-warehouses)
- Power BI: mixing Import and DirectQuery tables without Dual mode pulls the whole fact table into Power BI and hits the 1M row limit. Set dimensions to Dual. [source](https://medium.com/@lukkrool/using-databricks-serverless-warehouse-with-power-bis-directquery-and-dual-modes-05d0f9fe1649)
- DirectQuery with SSO is the only Power BI pattern where Unity Catalog row filters, masks and ABAC stay the single source of truth (the author says it is not benchmarked). [source](https://community.databricks.com/t5/community-articles/databricks-to-power-bi-and-beyond-how-i-d-serve-the-data-in-2026/td-p/178934)
- Keeping a warehouse warm all day turns elastic compute into a rented server. Serverless starts in 2 to 6 seconds. [source](https://analyticendeavors.com/databricks-compute-guide)
- Materialized views fall back to full recompute without warning. Set a refresh policy that fails instead. [source](https://learn.microsoft.com/en-us/azure/databricks/optimizations/incremental-refresh)

**Demo idea — "a full nightly load in SQL"**
1. A SQL script with a variable and a loop builds a temp table from the landed contributions.
2. `BEGIN TRANSACTION` updates two managed tables. Force an error: both roll back. Then `COMMIT`.
3. Dedupe with `QUALIFY ROW_NUMBER()`.
4. Open Query History: performance insights and a query tag for cost attribution.

**Case step, if taught:** participant balance and benefit tables are updated atomically.

**Limits that bite:** transactions need catalog commits on every table written. Stored procedures GA date was not found. All published benchmarks are vendor-run. No warehouse price change was found.

#### Real-time and operational: Lakehouse//RT, Lakebase and LTAP

**Goal:** understand the three Data + AI Summit 2026 announcements that remove the separate serving layer and the separate operational database.

**What is new**
- Lakehouse//RT — `Beta` since 16 Jun 2026. A new SQL warehouse type on the Reyden engine. Reads and CTAS only. Vendor claims: 10 ms on small data, sub-100 ms at 12,000 queries per second, up to 16x against dedicated serving stacks. 30% off through January 2027. [source](https://www.databricks.com/company/newsroom/press-releases/databricks-launches-lakehousert-bring-real-time-analytics-directly)
- Lakebase (serverless Postgres) — `GA` on Azure (3 Mar 2026): autoscaling, scale to zero, branching. Cross-cloud disaster recovery and snapshots announced June 2026. Streaming sink — `GA` (17 Nov 2026). Lakebase Search — `Beta`.
- LTAP — `Announced` 16 Jun 2026, "coming soon as a part of Lakebase". One copy of data in open formats for both Postgres and lakehouse engines. [source](https://www.databricks.com/company/newsroom/press-releases/databricks-launches-ltap-first-lake-transactionalanalytical)
- LTAP on Azure today: register Lakebase in Unity Catalog — `GA`; Lakehouse//RT querying Lakebase — private preview. [source](https://learn.microsoft.com/en-us/azure/databricks/oltp/projects/ltap-overview)
- Databricks Apps: horizontal scaling — `GA` (29 Sep 2026). Genie App Builder — `Beta` (23 Sep 2026).

**From the trenches**
- Lakehouse//RT guardrails are hard limits. A query over the limit fails with an error naming the feature; it does not run slowly. [source](https://docs.databricks.com/aws/en/compute/sql-warehouse/real-time)
- It does not support Genie, Genie Agents, Jobs tasks, AI functions or Python UDFs. It runs ANSI mode only, so queries that relied on implicit casts change behavior. The Simba ODBC driver is not supported; use the open-source driver. Same source.
- Row filters, masks and ABAC policies must be created on other compute. Existing warehouses cannot be upgraded. [source](https://b-eye.com/blog/databricks-ltap-lakehouse-rt)
- Governance is only partly unified today: Unity Catalog governs analytical access; Postgres privileges still govern transactional access. Same source.
- A competitor's critique worth debating: no published P99, freshness still depends on the batch pipeline, no production reference at scale. [source](https://startree.ai/resources/databricks-lakehouse-rt-vs-startree)
- One independent benchmark exists (single source). [source](https://www.sunnydata.ai/blog/databricks-rt-lakehouse-benchmark-results)

**Demo idea**
1. If the Beta is enabled: run one selective query on a serverless warehouse and on a Lakehouse//RT warehouse. Compare latency.
2. Run a heavy query on the RT warehouse to show the guardrail error.
3. Fallback without the Beta: create a Lakebase branch, write a row, and read the registered table from Unity Catalog.

**Case step, if taught:** the participant lookup is served with low latency for the retention agent and for an application.

**Limits that bite:** Beta; compliance security profile not supported; availability in Brazil South not confirmed. LTAP has no GA date.

---

## Day 4 — Declarative Automation Bundles

### Block 4.1 — Declarative Automation Bundles

**Goal:** package everything from days 1 to 3 and deploy only what was reviewed.

**What is new**
- Renamed from Databricks Asset Bundles on 16 Mar 2026. The `bundle` command and existing YAML are unchanged.
- Direct deployment engine — `GA` (10 Jun 2026). The Terraform engine was removed on 7 Oct 2026 (CLI 1.20).
- `bundle plan -o json` and `bundle deploy --plan plan.json`.
- Bundle deployment history — `Beta` (28 Oct 2026).
- Python for bundles — `GA`. Bundles in the workspace — `GA`. Custom templates in the workspace (29 Apr 2026).
- Agents ship the same way: the multi-agent orchestrator from block 2.4 declares its resources in `databricks.yml` and deploys with `bundle deploy`.

**From the trenches**
- The first direct-engine deploy silently resets values that only the workspace remembered, for example `retry_on_timeout`. The log only says `Updated jobs.my_job`; `bundle plan -o json` shows the field with `remote` and no `old`. [source](https://medium.com/@agkepkowska/terraform-engine-vs-direct-engine-what-databricks-bundles-really-remember-6146beab7e85)
- `bundle deployment bind` writes remote state immediately. A "test" bind against production, with the config in an unmerged PR, blocked a colleague's deploy. [source](https://community.databricks.com/t5/technical-blog/dabs-migration-guide-terraform-to-the-direct-deployment-engine/ba-p/165694)
- Concurrent deploys during auto-migration panicked on CLI 1.24.0 with `DeploymentState must be opened first`. [source](https://github.com/databricks/cli/issues/7778)
- Renaming a secret scope recreates it and deletes its secrets, with no prompt. [source](https://github.com/databricks/cli/issues/7980)

**Quick demo**
1. Change a job setting in the UI.
2. Run `bundle plan -o json` and find the `remote`-only field.
3. Run `bundle deploy --plan plan.json`.

**Progressive case step:** the pipeline, the metric view and the retention agent live in one bundle.

**Limits that bite:** the engine migration is permanent; staying on Terraform means pinning CLI 1.19.x. `deploy --plan` is direct engine only. Development mode does not prefix secret scopes or volumes.

### Block 4.2 — CI/CD on Azure DevOps

**Goal:** a pipeline with no stored secrets that validates on pull request and deploys on merge.

**What is new**
- Workload identity federation is the recommended authentication: `DATABRICKS_AUTH_TYPE=azure-devops-oidc` with a service principal federation policy, or an `AzureCLI@2` service connection.
- Recommended flow: on pull request, unit tests and `bundle validate`; on merge, `bundle deploy -t <target>`.
- Genie Code tasks in Lakeflow Jobs — `GA` (Oct 2026). Genie Code CLI — `GA` (Nov 2026) `(verify)`; one source says Beta.

**From the trenches**
- With `azure-devops-oidc`, `bundle validate` passed but `bundle deploy` failed with "missing env var SYSTEM_PLANID" on CLI v0.282.0. It is fixed, so old pinned CLIs are exposed. [source](https://github.com/databricks/cli/issues/4226)
- Federation failures are generic. The usual cause is a case-sensitive mismatch in the subject claim. Check authentication before grants. [source](https://community.databricks.com/t5/community-articles/ci-cd-using-workload-identity-federation/td-p/157324)
- `AADSTS700223` and `AADSTS700238` mean federation is restricted in the Entra tenant. `system.debug: true` shows the subject claim. [source](https://learn.microsoft.com/en-us/azure/devops/pipelines/release/troubleshoot-workload-identity)
- In CI, a destructive change aborts with "the deployment requires destructive actions, but the current console does not support prompting". Plan first, approve, then deploy the plan.

**Quick demo**
1. Break the subject claim in the federation policy and read the error.
2. Fix it.
3. Open a pull request and watch validation run.

**Progressive case step:** the bundle from block 4.1 has a pull-request check.

**Limits that bite:** one external identity per service principal federation policy. The docs do not prescribe a dev, staging and production pattern; it is built from bundle targets.

### Block 4.3 — Testing

**Goal:** three test layers that catch a bad change before the reviewer has to.

**What is new**
- Layer 1: pytest on plain PySpark functions.
- Layer 2: `databricks pipelines dry-run` — no data written, fits a pull-request check.
- Layer 3: expectations at runtime.
- Pipeline unit tests in the Lakeflow Pipelines Editor — `Beta` (needs DBR 18.1 or above and triggered mode).
- For agents, the benchmark set from block 1.4 is the fourth layer: run it in the pull-request check.

**From the trenches**
- Keep `@dp.table` functions thin and test the DataFrame logic with pytest. AUTO CDC, expectations and Auto Loader cannot be tested locally, and leftover checkpoints poison integration runs. [source](https://community.databricks.com/t5/technical-blog/from-experiment-to-prod-lakeflow-spark-declarative-pipelines/ba-p/164292)
- Beta pipeline unit tests: `test_pipeline.run()` returns a status and does not raise, so a failed update shows up as "table not found" (single source). [source](https://community.databricks.com/t5/data-engineering/how-to-unit-test-spark-declarative-pipelines/td-p/172364)
- Test isolation is by table name only. Paths, connectors and DDL hit real systems.
- No official lint or format standard was found. Pick one (for example ruff) and put it in the template.

**Quick demo**
1. Run pytest on one transformation function.
2. Break a column name and run `databricks pipelines dry-run`.
3. Show an expectation dropping bad rows at runtime.

**Progressive case step:** the silver transformation has a unit test and a dry-run check.

**Limits that bite:** local tests do not cover streaming semantics; dry-run validates the graph, not the data.

### Block 4.4 — The Funcef delivery flow

**Goal:** walk the real Funcef pipeline end to end: a business area develops, the central team approves the pull request.

**What is new**
- This block is a guided walkthrough of the Funcef Azure DevOps repository. Its content is filled in after the repository review with Andrey.
- Bundle `run_as` supports pipelines, so production runs as a service principal, not as the author.
- Genie Agents are deployable from bundles, so a Genie Agent can ship through the same flow.

**From the trenches**
- A core team could not redeploy a bundle first deployed by a product-team user: "permission denied creating or updating job_XXXXX". `run_as` does not change ownership. The fix was deploying with a service principal in production mode. [source](https://community.databricks.com/t5/data-engineering/redeploy-databricks-asset-bundle-created-by-others/td-p/144937)
- Several open pull requests deploying with one service principal overwrote and deleted each other's resources. The fix was a per-branch `root_path` variable (2024 thread). [source](https://community.databricks.com/t5/data-engineering/is-there-a-way-to-use-name-prefixes-for-asset-bundle-deployments/td-p/93324)
- A regulated financial institution with about 30 engineers and 5 domains kept a monorepo until CI passed 15 minutes or access control became a compliance requirement (single source). [source](https://community.databricks.com/t5/community-articles/monorepo-vs-multi-repo-for-databricks-asset-bundles-a-decision/td-p/165123)
- Honest gap: no practitioner write-up was found on the review bottleneck in this model. Use the room: ask the central team how long a pull request waits today.

**Quick demo**
1. Deploy as user A, redeploy as user B and read the permission error.
2. Repeat with the service principal.
3. Merge the week's pull request through the Funcef flow.

**Progressive case step:** the whole case is in production through the official flow.

**Limits that bite:** when `run_as` differs from the deployer, only jobs and pipelines are supported; `run_as` does not accept groups; development mode disables the deployment lock.

---

## Day 5 — Governance, cost and FinOps

### Block 5.1 — Governance: ABAC, tags and masks

**Goal:** protect the participant data with policies that scale, do not slow queries down, and also bind what agents read.

**What is new**
- ABAC policies and governed tags — `GA`, date `(verify)`: sources give April 2026 and 1 Oct 2026 (cross-engine).
- ABAC on views — `Beta` (Sep 2026). DENY policies — `Beta` (Sep 2026). Governed tag propagation through lineage — `Beta` (12 Oct 2026).
- Workspace-catalog binding — `GA`: the production catalog is reachable only from the production workspace.
- Governance Hub — private preview. Business Glossary — `Announced`.
- Agents read through the same policies: models, MCP services, agents and skills are Unity Catalog securables (block 2.2).

**From the trenches**
- A row-level security rollout made a dashboard query 4x slower because the filter joined a large mapping table (single source, undated). [source](https://shirokoff.ca/blog/lakehouse-row-column-level-security)
- Any filter or mask adds a `SecureView` barrier that can block pruning (documented). [source](https://docs.databricks.com/aws/en/data-governance/unity-catalog/abac/performance)
- Deleting a governed tag used by a policy breaks all queries with `UC_ABAC_UNKNOWN_TAG_POLICY`, and nothing prevents the deletion (documented). [source](https://docs.databricks.com/aws/en/data-governance/unity-catalog/abac/policy-evaluation)
- Filters and masks on a source force materialized views to full refresh. Decide where the mask lives before building gold (see block 3.1).

**Quick demo**
1. `EXPLAIN` the same query with and without a column mask.
2. Apply one ABAC policy by governed tag.
3. Run `SHOW EFFECTIVE POLICIES` as two different users, then ask the retention agent for a masked column.

**Progressive case step:** CPF and balance columns are masked by tag, for people and for the agent.

**Limits that bite:** compute below DBR 16.4 cannot read tables with ABAC policies.

### Block 5.2 — Data quality and lineage

**Goal:** find a broken table before the business does, and know what a change will break.

**What is new**
- Data quality monitoring anomaly detection — `GA` (29 Oct 2026). Enabled per schema or catalog. Checks freshness and completeness. Billed as serverless.
- Impact analysis in lineage — `Beta` (23 Nov 2026).
- External lineage — `GA`.
- `pipeline_events` table — `Beta` (31 Aug 2026).

**From the trenches**
- No independent report was found on anomaly-detection noise or cost. Present it as new and measure it in the Funcef workspace before recommending it broadly.
- Anomaly detection covers freshness and completeness only. Value rules still belong in pipeline expectations.
- Expectations cannot be tested locally (see block 4.3). Keep the rule logic in plain functions.

**Quick demo**
1. Show a schema with anomaly detection enabled the day before, with one table deliberately not loaded.
2. Read the freshness finding.
3. Open lineage impact analysis for a column rename.

**Progressive case step:** the contributions schema is monitored.

**Limits that bite:** results need history, so enable it before class. Impact analysis is Beta.

### Block 5.3 — Cost and FinOps

**Goal:** know what each job and each agent costs and who pays for it.

**What is new**
- System tables: `billing.usage`, `billing.list_prices`, `lakeflow.job_run_timeline`. Pipeline system tables — `GA` (21 Oct 2026).
- Serverless usage policies (formerly budget policies) — `Preview`.
- Serverless cost controls (29 Oct 2026): access controls `GA` (3 Aug 2026), rate limits `Beta`, compute tags `Beta`.
- Query tags — `GA` (Sep 2026).
- AI spend: Unity Gateway budgets with daily thresholds (12 Nov 2026). AI Functions spend counts in Unity Gateway budgets since 1 Nov 2026.
- Cost system tables with attributed cost — `Beta` (Dec 2026) `(verify)`: read from a summary of the December release notes only. [source](https://docs.databricks.com/aws/en/release-notes/product/2026/december)
- Budgets alert only. They never stop spend.
- Azure Standard tier retired; remaining workspaces auto-upgrade to Premium from 1 Oct 2026.

**From the trenches**
- Usage policies do not tag existing jobs, and pipelines triggered by a job do not inherit its policy. `budget_policy_id` is deprecated for `usage_policy_id`, which breaks old dashboards (single source). [source](https://www.celestinfo.com/databricks-cost-control-system-tables-policies.html)
- Tags only affect future usage. [source](https://www.dsstream.com/post/databricks-cost-optimization)
- A mandated `Env` tag ended up as "Prod", "prod", "PROD", "Production" and "main". Governed tags fixed it (single source). [source](https://community.databricks.com/t5/community-articles/building-a-practical-cost-governance-model-on-databricks/td-p/175213)
- Usage records lag by hours. Run the comparison jobs the day before the demo.
- For agents, the token bill follows the context: capped tool outputs and a stable cached prefix were the cheapest wins in block 1.3.
- Honest gap: only vendor and consultancy posts were found for serverless performance modes. No practitioner report.

**Quick demo**
1. Join `billing.usage`, `list_prices` and `job_run_timeline` to list the ten most expensive jobs.
2. Show one job's DBUs per run in performance-optimized and standard mode.
3. Attach a usage policy and show where the tag appears. Then read the week's agent spend in `system.ai_gateway.usage`.

**Progressive case step:** the nightly load and the retention agent each get a price tag and an owner.

**Limits that bite:** budgets are alerts, not caps; usage policies are Preview; gateway budgets are approximate (block 2.2).

### Block 5.4 — Operations and roadmap

**Goal:** an on-call practice that catches hangs, not only failures, and a prioritized list of improvements to leave with.

**What is new**
- Genie ZeroOps — public `Beta` (Nov 2026; sources give 12 and 19 Nov). A background agent that investigates job and pipeline issues and proposes a fix. The Beta adds inbox sharing, notifications, one-click pull request creation and custom business instructions. It never changes production code or data without approval. [source](https://www.databricks.com/blog/genie-zeroops-now-public-beta-autonomous-agent-fixes-data-pipelines-lessons-80000-customer)
- Bundle deployment history — `Beta`. Best effort, direct engine only, CLI 1.23.0 or above.
- Lakeflow Jobs: multiple triggers `Beta` (5 Oct 2026); trigger on upstream job completion across workspaces `Beta` (3 Nov 2026).
- `system.lakeflow.job_run_timeline` keeps 395 days and is regional.

**From the trenches**
- A failure-only alert misses a job that hangs for six hours. `timeout_seconds` and `max_retries` both default to 0. Add a `RUN_DURATION_SECONDS` health rule (single source). [source](https://community.databricks.com/t5/community-articles/lakeflow-jobs-retries-timeouts-and-alerts-that-actually-help/td-p/176649)
- Job-level notifications are not sent for retried tasks. Use task-level notifications with "mute until the last retry". Same source.
- ZeroOps does not detect performance or cost regressions. [source](https://learn.microsoft.com/azure/databricks/zeroops/)
- No practitioner source was found on what to standardize first. The backlog order below is inferred from the week and should be challenged by the room.
- Backlog candidates: pin the CLI version in the pipeline; attach the JSON plan to every pull request; deploy with one service principal per environment; define governed tags before ABAC policies and cost reports; put timeout, retries and the duration rule in the bundle template; write benchmark questions before tuning any agent; pin hard rules outside summarized history.

**Quick demo**
1. Run a job with a sleep and watch the duration warning fire. If the Beta is enabled, open the ZeroOps finding for a failed run.
2. Build the backlog live from the week's findings.
3. Put two defaults into a custom `bundle init` template.

**Progressive case step:** the nightly load has a timeout, retries and a duration alert, and the case becomes the reference template for business areas.

**Limits that bite:** at most three system destinations per event type. ZeroOps and deployment history are too new for independent field reports. Close with the 90-day roadmap.

---

## 3. Checks before slides are built

| # | Check | Why |
|---|---|---|
| 1 | Workspace region and whether cross-geography processing is on | Brazil rows show "Available*" for pay-per-token models, AI Functions v2, the reranker, Genie Agents Agent mode and Genie Code |
| 2 | Which previews are enabled: Agent Memory Sessions, Agent Bricks CLI, Enhanced Unity Gateway, Omnigent on Databricks, Lakehouse//RT, ZeroOps | Blocks 1.2, 2.2, 2.3, 2.4, 3.4 and 5.4 fall back to recorded demos without them |
| 3 | Day 1 and block 2.4 demos are new and not rehearsed | They were written on 14 Dec from documentation and field reports |
| 4 | Whether Unity Gateway passes prompt caching through and reports cached tokens in `system.ai_gateway.usage` | Block 1.3 argues from cache hit rate; not confirmed for Databricks |
| 5 | Managed Iceberg status | Earlier research says GA; November 2026 release notes say Beta |
| 6 | Cost system tables with attributed cost | Read from a page summary only |
| 7 | Real-time mode GA date | Sources give 19 Mar 2026 and 29 Oct 2026 |
| 8 | ABAC GA date | Sources give April 2026 and 1 Oct 2026 |
| 9 | Spark version in DBR 19 | Sources give 4.2 and 4.3 |
| 10 | Billing label for AI Functions in `system.billing.usage` | Done, 17 Dec 2026: `ai_parse_document` inside the pipeline is billed as `AI_FUNCTIONS`, on its own line, with the id of the pipeline |
| 11 | Stored procedures status | GA date not found |
| 12 | Funcef repository walkthrough with Andrey | Block 4.4 has no real content yet |
| 13 | Cross-Geo processing turned on by an account admin | In Brazil South, files in volumes for Genie Agents (block 3.3) need it |
| 14 | "Visual data prep" appears under **New** in the workspace | Block 3.3 demo. An admin may have to turn Designer on |
| 15 | A REPLACE USING flow runs in a serverless pipeline here | Done, 15 Dec 2026: it runs on channel PREVIEW. After version 2 of the PDF the table had 12 articles, not 24. A search index does not accept that table, or a materialized view, as its source, so a job task copies the articles to a plain table first |
| 16 | `ai_prep_search` | Beta, off on 15 Dec 2026. Block 3.2 cuts by article instead |
| 17 | Version 2 of the fictional regulation, and the new expected answer in the benchmark | Done, 15 Dec 2026: `demo/setup/regulamento_plano_exemplo_v2.md` and the PDFs in `demo/day3/files/`. The benchmark task reads the expected answer from article 6 in force |
| 18 | The Day 3 pipeline, landing files, job and visual data prep | Built and rehearsed end to end on 15 Dec 2026, evening: see `demo/day3/RUNBOOK.md`. Still open: the canvas of the visual data prep, which has to be made by hand in the workspace |
| 19 | The Day 4 bundle, its check and a production target | Built and rehearsed in class order on 16 Dec 2026, evening: see `demo/day4/RUNBOOK.md`. Dev is the training workspace, prod is a second workspace. Still open: an Azure DevOps project, so the pipeline files and the login with no stored secret were not run |
| 20 | The Day 5 masks, the late load, the bill and the job that hangs | Built and rehearsed in class order on 17 Dec 2026, evening: see `demo/day5/RUNBOOK.md`. It runs in the second workspace. Still open: the Betas Impact Analysis (account admin) and ZeroOps (workspace admin) are not turned on |

## 4. Primary references

- Context engineering (Anthropic): https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents
- Context Engineer Associate certification: https://www.databricks.com/learn/certification/context-engineer-associate
- Compaction and prompt caching field report: https://www.louisbouchard.ai/context-engineering-2026/
- Four operations of context engineering: https://blogs.oracle.com/developers/what-is-context-engineering-the-four-operations-that-decide-whether-your-agent-survives-production
- Agent memory and sessions: https://docs.databricks.com/aws/en/agents/custom-agents/stateful-agents
- Multi-agent orchestrator: https://docs.databricks.com/aws/en/agents/custom-agents/multi-agent-apps
- Omnigent: https://github.com/omnigent-ai/omnigent
- Summit recap: https://www.flexera.com/blog/perspectives/databricks-data-ai-summit-2026/
- Pipeline patterns by how data arrives: https://learn.microsoft.com/en-us/azure/databricks/ldp/best-practices/choose-pattern
- Pipeline best practices and production checklist: https://learn.microsoft.com/en-us/azure/databricks/ldp/best-practices/
- Documents with Lakeflow: https://www.databricks.com/blog/building-databricks-document-intelligence-and-lakeflow
- Visual data prep in Lakeflow Designer: https://learn.microsoft.com/en-us/azure/databricks/designer/what-is-lakeflow-designer
- Genie Agents and files in volumes: https://learn.microsoft.com/en-us/azure/databricks/genie-agents/volumes
- Lakehouse//RT: https://www.databricks.com/company/newsroom/press-releases/databricks-launches-lakehousert-bring-real-time-analytics-directly
- LTAP: https://www.databricks.com/company/newsroom/press-releases/databricks-launches-ltap-first-lake-transactionalanalytical
- Unity Catalog at the summit: https://www.databricks.com/blog/whats-new-unity-catalog-data-ai-summit-2026
- Lakeflow at the summit: https://www.databricks.com/blog/lakeflow-new-era-agentic-data-engineering
- Agent Bricks at the summit: https://www.databricks.com/blog/agent-bricks-dais-2026
- Azure Databricks release notes: https://learn.microsoft.com/en-us/azure/databricks/release-notes/product/
- Databricks SQL release notes: https://learn.microsoft.com/en-us/azure/databricks/sql/release-notes/2026
- Designated services by geography: https://learn.microsoft.com/en-us/azure/databricks/resources/designated-services
- Feature region support: https://learn.microsoft.com/en-us/azure/databricks/resources/feature-region-support
