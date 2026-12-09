# Funcef — Advanced Databricks Training: Agenda

> Source of truth for slide generation. One section per block; every block uses the same fields.
> Research date: 2026-12-09. Feature status and dates come from web research (Exa, Tavily, Firecrawl, web search) and must be re-checked in the Funcef workspace before they go on a slide.

## 1. Overview

| Item | Value |
|---|---|
| Audience | Advanced data engineers and analysts at Funcef (Azure Databricks, Unity Catalog, Oracle sources) |
| Format | 5 days, 3 hours per day, 09:00–12:00, live and online |
| Structure | 20 blocks, 4 per day, 40 minutes each |
| Block recipe | What is new, tips from the trenches, quick live demo, Q&A |
| Language | English |
| Class 1 dates | 8, 9, 10, 11 and 14 December 2026 |

### Daily timetable

| Time | Segment |
|---|---|
| 09:00–09:10 | Recap of the previous day and the question of the day |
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

One dataset runs through the whole week: Funcef participants and their contributions, and one business question, **"will this participant withdraw the balance or convert it into a benefit?"** The case is only the thread. Each block is about a feature family; the case gives every demo the same tables.

| Day | Mon–Fri run | Class 1 date | Act | Question of the day | Hand-off line |
|---|---|---|---|---|---|
| 1 | Monday | Tue 8 Dec | The data arrives | How do we land and store Oracle data faster and cheaper? | "The data is here and cheap to keep. It is still raw." |
| 2 | Tuesday | Wed 9 Dec | The data becomes a product | How do we shape it, serve it and give it one meaning? | "Everyone reads the same numbers. Nobody predicts anything yet." |
| 3 | Wednesday | Thu 10 Dec | The data predicts and acts | How do models and agents use it safely? | "It works in my notebook. How does it reach production?" |
| 4 | Thursday | Fri 11 Dec | It ships | How does a business area deliver through the Funcef pipeline? | "It is in production. Who keeps it healthy?" |
| 5 | Friday | Mon 14 Dec | It stays healthy | How do we govern, watch and improve what we shipped? | Close: the 90-day roadmap. |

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
| 1 | 1.1 Ingestion | 1.2 Storage and open formats | 1.3 Engine and performance | 1.4 Cost and FinOps |
| 2 | 2.1 Pipelines | 2.2 Data warehousing | 2.3 Real-time and operational | 2.4 Semantic layer |
| 3 | 3.1 Machine learning | 3.2 RAG and vector | 3.3 Gateway and MCP | 3.4 Agents |
| 4 | 4.1 Bundles | 4.2 CI/CD on Azure DevOps | 4.3 Testing | 4.4 The Funcef delivery flow |
| 5 | 5.1 Governance | 5.2 Data quality and lineage | 5.3 Operations | 5.4 Backlog and roadmap |

---

## Day 1 — The data arrives

### Block 1.1 — Ingestion with Lakeflow Connect

**Goal:** replace the nightly JDBC copy of about 600 Oracle tables with managed, incremental ingestion.

**What is new**
- Query-based connectors, Oracle included — `GA` (29 May 2026). Cursor column, no gateway, no LogMiner, runs on serverless.
- Oracle integrated CDC through LogMiner — `Beta`. 250 tables per pipeline. No RAC, Exadata RAC, physical standby or Autonomous Database.
- MySQL integrated CDC — `GA` (15 Oct 2026). PostgreSQL integrated CDC — `Beta` (15 Nov 2026).
- Data freshness for CDC pipelines — `Preview` (30 Oct 2026).
- Zerobus Ingest — `GA`.
- 100+ connectors, community connectors (`Beta`) and a free tier of 100 DBUs per day — `Announced` 16 Jun 2026.

**From the trenches**
- Index the cursor column, or every run scans the full table. Oracle does not maintain a last-updated column; the application must. A table without a cursor is read in full. [source](https://community.databricks.com/t5/data-engineering/lakeflow-connect-oracle-connector-vs-foreign-catalog-connector/td-p/176867)
- Split tables over a few pipelines and run the heavy ones off-peak. CDC reads the primary, never a standby. [source](https://community.databricks.com/t5/data-engineering/best-practices-for-initial-large-scale-ingestion-from-on/td-p/155646)
- A full refresh replaces the table and erases earlier row versions. The target is a replica, not a ledger. [source](https://community.databricks.com/t5/community-articles/your-lakeflow-connect-table-is-a-replica-not-a-ledger/td-p/177399)
- Oracle CDC Beta: a triggered run after 100K deletes never ended and left 20 database sessions open (single source, no fix shown). [source](https://community.databricks.com/t5/data-engineering/title-oracle-cdc-pipeline-lakeflow-connect-never-terminates/td-p/166497)
- For what stays on JDBC: Oracle `fetchSize` defaults to 10. Without all four partition options the read is single-threaded, and the bounds do not filter rows. [source](https://community.databricks.com/t5/data-engineering/databricks-performance-extracting-data-from-a-wide-table-in/td-p/149098)

**Quick demo**
1. Create a query-based pipeline on a table with an `updated_at` cursor.
2. Update one row without touching the cursor. Insert one row with a NULL cursor.
3. Run the pipeline. Neither row arrives. Fix the cursor and run again.

**Progressive case step:** participants and contributions land incrementally.

**Limits that bite:** one cursor column; NULL-cursor rows are skipped; no views; latest state only. CDC: archive logs kept at least 48 hours, LOBs over 10 MB arrive empty, `ORA-01354` without supplemental logging.

### Block 1.2 — Storage and open formats

**Goal:** stop hand-tuning tables and know what "managed" gives you in 2026.

**What is new**
- Predictive optimization is on by default for managed tables: it runs OPTIMIZE, VACUUM and ANALYZE.
- Automatic liquid clustering — `GA` (12 Jun 2025). Default on new managed tables through automatic upgrades from 22 May 2026.
- Catalog commits — `GA` (8 May 2026). Unity Catalog coordinates the table across engines. Prerequisite for multi-statement transactions.
- Iceberg v3 and managed Iceberg — `GA`. External writes to managed Delta — `GA` (13 Oct 2026) `(verify)`.
- OneLake: access to OneLake data — `GA`. Native Delta in OneLake — `Beta`.
- External lineage — `GA`. UNDROP for catalogs and schemas — `GA` (Dec 2026).

**From the trenches**
- `CLUSTER BY AUTO` picked no keys on a small table. Keys appeared after about 1 million rows and an hour of repeated scans. [source](https://community.databricks.com/t5/data-engineering/issue-with-auto-liquid-clustering/td-p/131841)
- `CREATE OR REPLACE TABLE` without `CLUSTER BY AUTO` turns it off and drops the chosen columns. [source](https://community.databricks.com/t5/community-articles/stop-choosing-partition-keys-you-will-regret-a-practical-guide/td-p/175908)
- One blog says AUTO does nothing below about 256 MB or with fewer than about ten pruning scans (single source, numbers not in the docs). [source](https://cosmosthrace.com/resources/databricks/databricks-liquid-clustering-when-to-switch)
- Pipelines threw `CLUSTER_BY_AUTO_REQUIRES_PREDICTIVE_OPTIMIZATION` on materialized views (2025 thread, no resolution; docs now say it is supported). [source](https://community.databricks.com/t5/data-engineering/dlt-pipeline-amp-automatic-liquid-clustering-syntax/td-p/115388)

**Quick demo**
1. `ALTER TABLE ... CLUSTER BY AUTO` on a small table. `DESCRIBE DETAIL` shows no keys.
2. Open the History tab and read the `AUTO LIQUID` "Not applied" reason.
3. Query `system.storage.predictive_optimization_operations_history` for what ran last night.

**Progressive case step:** the contributions table becomes a managed table with automatic clustering.

**Limits that bite:** Unity Catalog managed tables only; predictive optimization required; DBR 15.4 LTS or above; `OPTIMIZE EXTENDED` is Beta.

### Block 1.3 — Engine and performance

**Goal:** pick the right runtime and read a slow query the 2026 way.

**What is new**
- DBR 18 LTS (Spark 4.1) — LTS since 10 Jun 2026, supported to June 2029. The safe pin for production.
- DBR 19 — `GA` (23 Jul 2026). JDK 21 only; about 90 Python packages removed. Spark version 4.2 or 4.3 `(verify)`.
- Query performance insights — `GA` (30 Nov 2026). Flags missing statistics, small files, skew and wide projection, with recommendations.
- Serverless performance modes — `GA`. Performance-optimized is the default. Standard mode starts in 4 to 6 minutes and uses fewer DBUs.
- Real-time mode for Structured Streaming — `GA`, date `(verify)`: sources give 19 Mar 2026 for Structured Streaming and 29 Oct 2026 for pipelines.

**From the trenches**
- DBR 19 removes `plotly`, `seaborn`, `openai` and `pyodbc` among others. Run the import check before any upgrade (documented, not a field report). [source](https://learn.microsoft.com/en-us/azure/databricks/release-notes/runtime/19)
- DBR 18 LTS moves to JDK 21 and changes `regr_r2` (documented). [source](https://learn.microsoft.com/en-us/azure/databricks/release-notes/runtime/18)
- Compare DBUs per run, not rates, using `product_features.performance_target` in `system.billing.usage`. [source](https://datapace.ai/blog/databricks-serverless-pricing)
- No independent field report was found for query performance insights; it is too new. Say so in class and collect the room's experience.

**Quick demo**
1. Run a deliberately bad query: wide projection, skewed join, no statistics.
2. Open the query profile and read each insight.
3. Fix them one by one and re-run.

**Progressive case step:** the join between participants and contributions is profiled and fixed.

**Limits that bite:** standard mode is not available for notebooks; real-time mode needs Kafka or Event Hubs sources, not Delta.

### Block 1.4 — Cost and FinOps

**Goal:** know what each job costs and who pays for it.

**What is new**
- System tables: `billing.usage`, `billing.list_prices`, `lakeflow.job_run_timeline`. Pipeline system tables — `GA` (21 Oct 2026).
- Serverless usage policies (formerly budget policies) — `Preview`.
- Serverless cost controls (29 Oct 2026): access controls `GA` (3 Aug 2026), rate limits `Beta`, compute tags `Beta`.
- Query tags — `GA` (Sep 2026).
- Budgets alert only. They never stop spend.
- Azure Standard tier retired; remaining workspaces auto-upgrade to Premium from 1 Oct 2026.

**From the trenches**
- Usage policies do not tag existing jobs, and pipelines triggered by a job do not inherit its policy. `budget_policy_id` is deprecated for `usage_policy_id`, which breaks old dashboards (single source). [source](https://www.celestinfo.com/databricks-cost-control-system-tables-policies.html)
- Tags only affect future usage. [source](https://www.dsstream.com/post/databricks-cost-optimization)
- A mandated `Env` tag ended up as "Prod", "prod", "PROD", "Production" and "main". Governed tags fixed it (single source). [source](https://community.databricks.com/t5/community-articles/building-a-practical-cost-governance-model-on-databricks/td-p/175213)
- Usage records lag by hours. Run the comparison jobs the day before the demo.
- Honest gap: only vendor and consultancy posts were found for serverless performance modes. No practitioner report.

**Quick demo**
1. Join `billing.usage`, `list_prices` and `job_run_timeline` to list the ten most expensive jobs.
2. Show one job's DBUs per run in performance-optimized and standard mode.
3. Attach a usage policy and show where the tag appears.

**Progressive case step:** the ingestion from block 1.1 gets a price tag and an owner.

**Limits that bite:** budgets are alerts, not caps; usage policies are Preview.

---

## Day 2 — The data becomes a product

### Block 2.1 — Spark Declarative Pipelines

**Goal:** build bronze, silver and gold declaratively and keep refreshes incremental.

**What is new**
- Standalone materialized views and streaming tables from notebooks on serverless — `GA` (11 Nov 2026).
- Materialized view refresh policies and `EXPLAIN CREATE MATERIALIZED VIEW` — `GA` (27 May 2026).
- Automatic change data feed — `GA` (31 Aug 2026). REPLACE USING flows — `GA` (Dec 2026). Pipeline parameters — `GA` (Oct 2026).
- Lakeflow Pipelines Editor — `GA` (4 May 2026). Lakeflow Designer — `GA` (16 Jun 2026); its visual flows run as declarative pipelines.
- Genie Migrate, T-SQL to pipelines — `Beta` (13 Nov 2026).

**From the trenches**
- Find why a materialized view does full recomputes by reading `planning_information` in its event log. Usual causes: classic compute, no row tracking, a non-incremental query. [source](https://community.databricks.com/t5/community-articles/why-your-materialized-view-keeps-doing-full-recomputes-and-how/td-p/176447)
- `SUM` or `AVG` over FLOAT or DOUBLE can force a full refresh. Cast to DECIMAL. The fallback is silent; only the bill shows it. [source](https://community.databricks.com/t5/data-engineering/declarative-until-it-isn-t-four-sharp-edges-of-lakeflow/td-p/165439)
- Views refreshed every 15 minutes still went full with `CHANGESET_SIZE_THRESHOLD_EXCEEDED`. The threshold is not tunable; use `REFRESH POLICY INCREMENTAL`. [source](https://community.databricks.com/t5/data-engineering/ldp-materialized-view-incremental-refreshes-changeset-size/td-p/154744)
- Row filters, column masks and temporary materialized views force a full refresh. Change data feed is not row tracking. [source](https://community.databricks.com/t5/data-engineering/materialized-view-always-load-full-table-instead-of-incremental/td-p/141339)
- AUTO CDC: two events with the same `SEQUENCE BY` value have no defined order. Use `STRUCT(timestamp, sequence)` (thread summary only). [source](https://community.databricks.com/t5/data-engineering/how-does-auto-cdc-resolve-same-timestamp-tie-in-sequence-by/m-p/172673)

**Quick demo**
1. Show `FULL_RECOMPUTE` in `planning_information` for a gold view.
2. Enable row tracking on the source.
3. Recreate the view with `REFRESH POLICY INCREMENTAL STRICT` and refresh again.

**Progressive case step:** bronze, silver and gold tables for participants and contributions.

**Limits that bite:** incremental refresh needs serverless and row tracking; NULL sequence values are unsupported in AUTO CDC. No field reports were found for the Pipelines Editor or Designer.

### Block 2.2 — Data warehousing: Databricks SQL in 2026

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

**Quick demo — "a full nightly load in SQL"**
1. A SQL script with a variable and a loop builds a temp table from the landed contributions.
2. `BEGIN TRANSACTION` updates two managed tables. Force an error: both roll back. Then `COMMIT`.
3. Dedupe with `QUALIFY ROW_NUMBER()`.
4. Open Query History: performance insights and a query tag for cost attribution.

**Progressive case step:** participant balance and benefit tables are updated atomically.

**Limits that bite:** transactions need catalog commits on every table written. Stored procedures GA date was not found. All published benchmarks are vendor-run. No warehouse price change was found.

### Block 2.3 — Real-time and operational: Lakehouse//RT, Lakebase and LTAP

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
- Deleting an agent deployment left its Lakebase project behind and later hit the project limit. Clean up projects explicitly. [source](https://medium.com/lab-notes/agent-bricks-cli-beta-on-databricks-free-edition-a-live-agent-in-188-seconds-72839cbca91b)

**Quick demo**
1. If the Beta is enabled: run one selective query on a serverless warehouse and on a Lakehouse//RT warehouse. Compare latency.
2. Run a heavy query on the RT warehouse to show the guardrail error.
3. Fallback without the Beta: create a Lakebase branch, write a row, and read the registered table from Unity Catalog.

**Progressive case step:** the participant lookup is served with low latency for an application.

**Limits that bite:** Beta; compliance security profile not supported; availability in Brazil South not confirmed. LTAP has no GA date.

### Block 2.4 — Semantic layer: Genie Ontology and metric views

**Goal:** define each business metric once and let people and agents read the same definition.

**What is new**
- Genie Ontology — `GA` (9 Nov 2026). Modeled knowledge (metric views, Domains, Pages, certification) plus knowledge learned from queries and dashboards.
- Domains and Discover — `GA` (8 Oct 2026). Pages — `GA` (11 Nov 2026). Wikis — `Beta`. Business Glossary — `Announced`.
- Metric views: parameters `GA` (Nov 2026), window measures `GA` (Oct 2026), relationships `Beta` (30 Oct), materialization `Preview`.
- Genie Agents: MCP tools `GA` (20 Nov 2026), Agent mode, Genie Agents as subagents `Beta` (Dec 2026).
- Genie for Teams and Microsoft 365 Copilot — `Beta`.

**From the trenches**
- Accuracy before and after curation, as reported by three teams: 8 of 15 to 12 of 15; 60–70% to 80–90%; 40% to 97% with metric views. Collected by a competing vendor; the original reports were not opened. [source](https://colrows.com/blogs/databricks-genie-semantic-layer)
- "Certify your top twenty metrics first." [source](https://community.databricks.com/t5/community-articles/databricks-as-a-semantic-engine-why-the-semantic-layer-was-never/td-p/165741)
- Two Genie spaces gave two revenue numbers because each defined revenue in its own instructions (snippet only). [source](https://levelup.gitconnected.com/the-genie-trap-battle-between-metric-views-vs-configuration-dacb59bfee61)
- Without metric view relationships, Genie guessed the joins and sometimes got them wrong. [source](https://www.advancinganalytics.co.uk/blog/why-databricks-metric-view-relationships-form-the-cornerstone-of-the-semantic-layer-in-the-agentic-era)
- No field reports exist yet for Genie Ontology, Domains, Pages or certification. They are too new.

**Quick demo**
1. Ask Genie "what is the withdrawal rate this year?" over the raw tables.
2. Create a metric view for withdrawal rate, certify it and add it to a Domain.
3. Ask the same question again and compare the answer and the citation.

**Progressive case step:** "withdrawal rate" exists as one certified metric.

**Limits that bite:** metric view materialization is not allowed on sources with row filters or masks (single source). Genie Agents Agent mode is listed as "Available*" for Brazil; check cross-geography processing.

---

## Day 3 — The data predicts and acts

### Block 3.1 — Machine learning: Feature Views and MLflow 3

**Goal:** train and ship a tabular model with governed features and an approval step.

**What is new**
- Feature Views — `GA` (12 Oct 2026). Point-in-time correct training sets.
- MLflow 3 — `GA`. Models in Unity Catalog with Champion and Challenger aliases.
- Deployment jobs — `Preview`.
- `ai_query` — `GA` (Jun 2026). It scores a classic model only through a Model Serving endpoint; `fe.score_batch` or a Spark UDF is the batch alternative.
- AutoML classification is still documented and needs a Databricks Runtime ML cluster.

**From the trenches**
- Deployment jobs: the first run always fails at the approval task. The job runs as the model owner, so make the owner a service principal (documented behavior). [source](https://docs.databricks.com/aws/en/mlflow/deployment-job)
- AutoML behind a private network: serverless runs failed until `pypi.org` and `files.pythonhosted.org` were on the egress allowlist. A reply says DBR 18.0 ML no longer preinstalls AutoML (single source). [source](https://community.databricks.com/t5/machine-learning/automl-on-azure-databricks-as-of-june-2026/td-p/160244)
- Model aliases defined in a bundle were not applied although the deploy succeeded (single source, thread not opened). [source](https://community.databricks.com/t5/data-engineering/dab-registered-model-aliases-not-being-applied-to-unity-catalog/m-p/140520)
- No field reports were found for Feature Views or batch scoring.

**Quick demo**
1. Register a new version of the withdrawal model.
2. Watch the deployment job fail at `Approval_Check`.
3. Click Approve and watch the repaired run continue.

**Progressive case step:** a score per participant is written to a gold table.

**Limits that bite:** Feature Views reject DATE and TIMESTAMP entity columns; the label column must not exist in the source tables. Deployment-job approval is experimental.

### Block 3.2 — RAG and vector: AI Functions and AI Search

**Goal:** turn PDFs into a searchable index using SQL, and know what each choice costs.

**What is new**
- AI Functions: `ai_parse_document` `GA` (Apr 2026), `ai_extract` `GA` (Jun 2026), `ai_classify` `GA`, `ai_query` `GA` (Jun 2026). `ai_prep_search`, `ai_search`, `ai_enrich` — `Beta`.
- AI Search (formerly Vector Search): storage-optimized endpoints `GA` (May 2026), hybrid search `GA`, reranker `GA` (Dec 2025), full-text search `Beta`. Empty endpoints are free (Mar 2026).
- AI Functions spend counts in Unity Gateway budgets since 1 Nov 2026.

**From the trenches**
- The endpoint showed ONLINE at once, but the index stayed "pending" for about 14 minutes. The reranker was not enabled in that workspace and the query asking for it failed (single source). [source](https://blog.leopardcode.ai/en/retrieval-pgvector-azure-ai-search-databricks/)
- Default to Triggered sync; Continuous raises cost over time. Dropping a column or changing a type breaks the sync until the index is rebuilt. Idle endpoints keep billing. [source](https://queryplane.com/blog/databricks-vector-search-in-practice/)
- Capacity is set from the source table size at index creation. Creating on a 10k-row sample and then loading 5M rows starts too small (single source). [source](https://kanerika.com/blogs/databricks-vector-search/)
- `ai_parse_document` was unreliable for exact names and identifiers on digital PDFs. PyMuPDF plus `ai_query` was cheaper; keep `ai_parse_document` for scans and complex tables (single source). [source](https://community.databricks.com/t5/generative-ai/testing-ai-parse-document-vs-pymupdf-for-pdf-extraction/td-p/151056)
- Batch `ai_query`: send the full dataset in one query and set `failOnError => false` so failed rows can be re-run. [source](https://community.databricks.com/t5/generative-ai/ai-query-execution/td-p/177469)

**Quick demo**
1. Parse one plan-regulation PDF and index the chunks.
2. Run the same question three ways: ANN, hybrid, hybrid with the reranker.
3. Show the added latency, or the error when the reranker is off.

**Progressive case step:** plan regulations are searchable.

**Limits that bite:** storage-optimized endpoints support Triggered sync only. Hybrid search caps the query at 1,024 words and uses about 4x the resources of ANN. Index rows are limited to 100 KB and 50 columns. `ai_parse_document` takes 500 pages and 100 MB per document. For Brazil, `ai_parse_document` v2, `ai_extract` v2, `ai_classify` v2, pay-per-token models and the reranker are listed as "Available*". [source](https://learn.microsoft.com/en-us/azure/databricks/resources/designated-services)

### Block 3.3 — Unity Gateway and MCP

**Goal:** put one governed door in front of every model, tool and coding agent.

**What is new**
- Unity Gateway (formerly AI Gateway) — `GA` (Aug 2026); API `GA` (Sep 2026). Models, MCP services, agents and skills are Unity Catalog securables.
- Budgets with daily thresholds (12 Nov 2026). Custom Python policies — `Beta` (11 Nov). Insights — `Beta` (17 Nov). Smart Routing — `Beta`.
- Governs Claude Code, Codex and Copilot through the `ug` CLI.
- Managed MCP services in `system.ai`: `genie_one_mcp` `GA` (Sep 2026); `dbsql`, `sandbox`, `web_search` — `Beta`.
- Unity Catalog agent skills — `Beta` (Aug 2026); sharing through the Marketplace `GA` (24 Nov 2026).

**From the trenches**
- At Databricks itself, 500 to 1,000 engineers hit a single monthly limit every month. The fix was a small daily limit with self-service acknowledgement plus a high monthly limit with manager approval (vendor source). [source](https://www.databricks.com/blog/how-databricks-manages-its-own-coding-agent-spend-unity-ai-gateway-budgets)
- Budgets are approximate. In-flight requests are not interrupted, and provisioned throughput and direct Model Serving traffic are not tracked. [source](https://learn.microsoft.com/en-us/azure/databricks/ai-gateway/budgets)
- Gateway rate limits did not apply to `ai_query` batch, only usage tracking (2025 thread from the AI Gateway era; re-check on Unity Gateway). [source](https://community.databricks.com/t5/generative-ai/ai-query-not-affected-by-ai-gateway-s-rate-limits/td-p/134257)
- The SQL MCP felt production-ready; default agents to `execute_sql_read_only`. The Genie MCP misroutes when space descriptions are generic (single source). [source](https://community.databricks.com/t5/community-articles/mcp-on-databricks/td-p/160791)
- A grant on an external MCP server is not a grant on what its tools do. Read the tool list before sharing (single source). [source](https://www.getorchestra.io/guides/databricks-mcp)

**Quick demo**
1. Set a small per-user daily budget on one model service and trip it live.
2. Query `system.ai_gateway.usage`.
3. Call `system.ai.dbsql` with `execute_sql_read_only` from a coding agent.

**Progressive case step:** the model and tools the agent will use are governed and budgeted.

**Limits that bite:** without the "Enhanced Unity Gateway" preview, Beta MCP services return `The MCP service is administratively suspended.` The workspace endpoint `/api/2.0/mcp/sql` bypasses gateway tracing and policies. The old Genie MCP endpoint reached end of life on 30 Nov 2026. Service principals cannot use MCP tools in Genie Agents.

### Block 3.4 — Agents: Agent Bricks, memory and evaluation

**Goal:** build a code-first agent, give it memory, and measure it.

**What is new**
- Knowledge Assistant and Supervisor Agent are legacy since 12 Oct 2026. No-code goes to Genie Agents; code goes to the Agent Bricks CLI.
- Agent Bricks CLI — `Beta` (Sep 2026). Agent Runtime runs a durable agent server on Databricks Apps.
- Managed agent memory and sessions on Lakebase — `Beta`. Memory pipelines — `Beta` (12 Oct 2026).
- MLflow 3: tracing `GA`, trace storage in Unity Catalog `GA` (Jul 2026), evaluation with judges `GA`, production monitoring `Beta`.
- Omnigent, an open-source agent harness with a managed version in `Beta`. [source](https://www.databricks.com/blog/agent-bricks-dais-2026)
- Genie ("always-on Genie") launch on 11 Nov 2026 — `(verify)` scope before presenting.

**From the trenches**
- CLI 0.3.0: a live agent in 188 seconds, but the default model returned 404 and deploy stopped until memory and sessions were unbound. [source](https://wiliamrosa.github.io/posts/agent-bricks-cli-beta-teste-pratico/)
- CLI 0.5.1: `agentbricks dev` does not use bound stores, so memory is off locally. API calls must pass `"actor"`, or memory splits per session (single source). [source](https://qiita.com/taka_yayoi/items/d2eaadcf24c378a824d7)
- Recovery can re-run agent code, so external tool calls must be idempotent. Without an `@app.recover` handler it is off. [source](https://docs.databricks.com/aws/en/agents/deploy/agent-runtime)
- The Knowledge Assistant to Genie Agent migration does not copy examples, traces, permissions or the serving endpoint, and is unavailable when a source is an AI Search index. [source](https://docs.databricks.com/aws/en/agents/agent-bricks/knowledge-assistant-migrate-to-genie-agents)
- Without a Unity Catalog trace location, an experiment caps at 100,000 traces (vendor source). Sample expensive judges at 0.05 to 0.2. [source](https://docs.databricks.com/aws/en/mlflow3/genai/eval-monitor/production-monitoring)

**Quick demo**
1. `agentbricks init`, then `dev`: show that memory is off locally.
2. `deploy`, then send two sessions with and without `"actor"`.
3. Open the MLflow trace and one judge result.

**Progressive case step:** a retention agent answers "why is this participant likely to withdraw, and what does the regulation allow?"

**Limits that bite:** deployment name is 17 characters at most. Memory is Beta: 50 stores per workspace, access control at store level only. Model Serving is labelled legacy for agents. Recovery in production and memory pipelines have no independent field reports yet.

---

## Day 4 — It ships

### Block 4.1 — Declarative Automation Bundles

**Goal:** package everything from days 1 to 3 and deploy only what was reviewed.

**What is new**
- Renamed from Databricks Asset Bundles on 16 Mar 2026. The `bundle` command and existing YAML are unchanged.
- Direct deployment engine — `GA` (10 Jun 2026). The Terraform engine was removed on 7 Oct 2026 (CLI 1.20).
- `bundle plan -o json` and `bundle deploy --plan plan.json`.
- Bundle deployment history — `Beta` (28 Oct 2026).
- Python for bundles — `GA`. Bundles in the workspace — `GA`. Custom templates in the workspace (29 Apr 2026).

**From the trenches**
- The first direct-engine deploy silently resets values that only the workspace remembered, for example `retry_on_timeout`. The log only says `Updated jobs.my_job`; `bundle plan -o json` shows the field with `remote` and no `old`. [source](https://medium.com/@agkepkowska/terraform-engine-vs-direct-engine-what-databricks-bundles-really-remember-6146beab7e85)
- `bundle deployment bind` writes remote state immediately. A "test" bind against production, with the config in an unmerged PR, blocked a colleague's deploy. [source](https://community.databricks.com/t5/technical-blog/dabs-migration-guide-terraform-to-the-direct-deployment-engine/ba-p/165694)
- Concurrent deploys during auto-migration panicked on CLI 1.24.0 with `DeploymentState must be opened first`. [source](https://github.com/databricks/cli/issues/7778)
- Renaming a secret scope recreates it and deletes its secrets, with no prompt. [source](https://github.com/databricks/cli/issues/7980)

**Quick demo**
1. Change a job setting in the UI.
2. Run `bundle plan -o json` and find the `remote`-only field.
3. Run `bundle deploy --plan plan.json`.

**Progressive case step:** the pipeline, the metric view, the model and the agent live in one bundle.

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

## Day 5 — It stays healthy

### Block 5.1 — Governance: ABAC, tags and masks

**Goal:** protect the participant data with policies that scale and do not slow queries down.

**What is new**
- ABAC policies and governed tags — `GA`, date `(verify)`: sources give April 2026 and 1 Oct 2026 (cross-engine).
- ABAC on views — `Beta` (Sep 2026). DENY policies — `Beta` (Sep 2026). Governed tag propagation through lineage — `Beta` (12 Oct 2026).
- Workspace-catalog binding — `GA`: the production catalog is reachable only from the production workspace.
- Governance Hub — private preview. Business Glossary — `Announced`.

**From the trenches**
- A row-level security rollout made a dashboard query 4x slower because the filter joined a large mapping table (single source, undated). [source](https://shirokoff.ca/blog/lakehouse-row-column-level-security)
- Any filter or mask adds a `SecureView` barrier that can block pruning (documented). [source](https://docs.databricks.com/aws/en/data-governance/unity-catalog/abac/performance)
- Deleting a governed tag used by a policy breaks all queries with `UC_ABAC_UNKNOWN_TAG_POLICY`, and nothing prevents the deletion (documented). [source](https://docs.databricks.com/aws/en/data-governance/unity-catalog/abac/policy-evaluation)
- Filters and masks on a source force materialized views to full refresh. Decide where the mask lives before building gold (see block 2.1).

**Quick demo**
1. `EXPLAIN` the same query with and without a column mask.
2. Apply one ABAC policy by governed tag.
3. Run `SHOW EFFECTIVE POLICIES` as two different users.

**Progressive case step:** CPF and balance columns are masked by tag.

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

### Block 5.3 — Operations

**Goal:** an on-call practice for jobs and pipelines that catches hangs, not only failures.

**What is new**
- Genie ZeroOps — `Beta` (Nov 2026; sources give 12 and 19 Nov). A background agent that finds the root cause of job and pipeline failures and proposes a fix.
- Bundle deployment history — `Beta`. Best effort, direct engine only, CLI 1.23.0 or above.
- Lakeflow Jobs: multiple triggers `Beta` (5 Oct 2026); trigger on upstream job completion across workspaces `Beta` (3 Nov 2026).
- `system.lakeflow.job_run_timeline` keeps 395 days and is regional.

**From the trenches**
- A failure-only alert misses a job that hangs for six hours. `timeout_seconds` and `max_retries` both default to 0. Add a `RUN_DURATION_SECONDS` health rule (single source). [source](https://community.databricks.com/t5/community-articles/lakeflow-jobs-retries-timeouts-and-alerts-that-actually-help/td-p/176649)
- Job-level notifications are not sent for retried tasks. Use task-level notifications with "mute until the last retry". Same source.
- ZeroOps does not detect performance or cost regressions. [source](https://learn.microsoft.com/azure/databricks/zeroops/)
- ZeroOps and deployment history are too new for independent field reports.

**Quick demo**
1. Run a job with a sleep and watch the duration warning fire.
2. Query `system.lakeflow.job_run_timeline` for the run.
3. If the Beta is enabled, open the ZeroOps finding for a failed run.

**Progressive case step:** the nightly load has a timeout, retries and a duration alert.

**Limits that bite:** at most three system destinations per event type.

### Block 5.4 — Backlog and roadmap

**Goal:** leave with a prioritized list of improvements for the Funcef pipeline.

**What is new**
- Nothing new. This block collects what the week exposed.

**From the trenches**
- No practitioner source was found on what to standardize first. The order below is inferred from blocks 4.1 to 5.3 and should be challenged by the room.
- Pin the CLI version in the pipeline.
- Attach the JSON plan to every pull request.
- Deploy with one service principal per environment.
- Define governed tags before ABAC policies and cost reports.
- Put timeout, retries and the duration rule in the bundle template.

**Quick demo**
1. Build the backlog live from the week's findings.
2. Put two defaults into a custom `bundle init` template.

**Progressive case step:** the case becomes the reference template for business areas.

**Limits that bite:** none. Close with the 90-day roadmap.

---

## 3. Checks before slides are built

| # | Check | Why |
|---|---|---|
| 1 | Workspace region and whether cross-geography processing is on | Brazil rows show "Available*" for pay-per-token models, AI Functions v2, the reranker, Genie Agents Agent mode and Genie Code |
| 2 | Which Betas are enabled: Lakehouse//RT, Agent Bricks CLI, managed memory, Enhanced Unity Gateway, Oracle CDC, ZeroOps | Blocks 2.3, 3.3, 3.4 and 5.3 fall back to recorded demos without them |
| 3 | Real-time mode GA date | Sources give 19 Mar 2026 and 29 Oct 2026 |
| 4 | ABAC GA date | Sources give April 2026 and 1 Oct 2026 |
| 5 | Spark version in DBR 19 | Sources give 4.2 and 4.3 |
| 6 | Billing label for AI Functions in `system.billing.usage` | Sources disagree; run the query |
| 7 | Stored procedures status | GA date not found |
| 8 | Funcef repository walkthrough with Andrey | Block 4.4 has no real content yet |

## 4. Primary references

- Summit recap: https://www.flexera.com/blog/perspectives/databricks-data-ai-summit-2026/
- Lakehouse//RT: https://www.databricks.com/company/newsroom/press-releases/databricks-launches-lakehousert-bring-real-time-analytics-directly
- LTAP: https://www.databricks.com/company/newsroom/press-releases/databricks-launches-ltap-first-lake-transactionalanalytical
- Unity Catalog at the summit: https://www.databricks.com/blog/whats-new-unity-catalog-data-ai-summit-2026
- Lakeflow at the summit: https://www.databricks.com/blog/lakeflow-new-era-agentic-data-engineering
- Agent Bricks at the summit: https://www.databricks.com/blog/agent-bricks-dais-2026
- Azure Databricks release notes: https://learn.microsoft.com/en-us/azure/databricks/release-notes/product/
- Databricks SQL release notes: https://learn.microsoft.com/en-us/azure/databricks/sql/release-notes/2026
- Designated services by geography: https://learn.microsoft.com/en-us/azure/databricks/resources/designated-services
- Feature region support: https://learn.microsoft.com/en-us/azure/databricks/resources/feature-region-support
