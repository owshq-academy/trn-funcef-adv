# Day 3 · Runbook

Wednesday 16 Dec 2026, 09:00 to 12:00. Deck: `presentations/d3-pipelines-and-warehousing.html`.

Everything below was built and run end to end in the workspace on 15 Dec 2026, in the evening.
All data is synthetic. The plan and its regulation are fictional.

## What to open in class

| Order | Open | For |
|---|---|---|
| 1 | Notebook `demo/day3/01_from_file_to_answer` | The whole day, cell by cell, in the order of the deck |
| 2 | Pipeline `retencao_medalhao` | Block 3.1 and 3.2: the graph, the Tables panel, Data quality |
| 3 | Job `retencao_diario` | Block 3.3: the graph and **Run now** |
| 4 | Genie Agent **Retenção · pipeline** | Block 3.3: five questions |
| 5 | `demo/day3/sql/apuracao_noturna.sql` in the SQL editor | Block 3.4, by hand, with a second window |

The notebook prints the links to the pipeline, the job and the Genie Agent.

## Before class

Run `demo/day3/00_setup` with `steps = all`. It takes about 6 minutes (measured: 5 min 12 s) and it ends with a
check table. Every row of that table must show `0` and `0`.

It leaves the workspace as it is at 09:00:

| What | State |
|---|---|
| Extract files, 31 folders, in `/Volumes/_landing/retencao/oracle_extract/` | landed |
| Regulation, version 1 (article 6: 25%), in `/Volumes/_landing/retencao/regulamento/` | landed |
| This morning's extract (`dt=2026-12-01`) and version 2 of the regulation (30%), in `/Volumes/_landing/retencao/retido/` | held back |
| Pipeline `retencao_medalhao` | run once |
| Search index `_gold.retencao.regulamento_chunks_idx` on endpoint `docs_search` | synced with version 1 |
| `_gold.apuracao.saldo_mensal` and `beneficio_projetado` | both end in November |
| Job `retencao_diario` | created, trigger paused |
| Genie Agent **Retenção · pipeline** | created |

To go back to 09:00 at any time, run `00_setup` again. The notebook `01_from_file_to_answer` changes the state
(it lands the two held-back files), so run the setup after every rehearsal.

## The package

| Deliverable | Where |
|---|---|
| Lakeflow SDP definition | `pipelines/retencao_medalhao/01_bronze.sql`, `02_silver.sql`, `03_gold.sql`, `04_documentos.sql` |
| Setup and reset | `00_setup.py` |
| Walkthrough, in deck order | `01_from_file_to_answer.py` |
| Job tasks | `tasks/sync_index.py`, `tasks/lista_retencao.sql`, `tasks/benchmark.py` |
| SQL for block 3.4 | `sql/apuracao_noturna.sql`, `sql/consulta_ruim.sql`, `sql/consulta_corrigida.sql` |
| Regulation, versions 1 and 2 | `files/regulamento_plano_exemplo_v1.pdf`, `_v2.pdf`; source in `demo/setup/regulamento_plano_exemplo_v2.md` |
| Context engineering over Lakeflow | this file, next section |
| Genie Agent configuration | `00_setup.py`, step `genie` |

## Context engineering, built by Lakeflow

Monday's steps for building context, and what does each one now.

```
 files land                       Lakeflow SDP  retencao_medalhao                         who reads
 ───────────                      ───────────────────────────────────────────────         ─────────────────────
 oracle_extract/  ──► bronze *_raw ──► silver (AUTO CDC, expectation) ──► gold views ──►  Genie Agent (rows)
 regulamento/     ──► documentos_bronze ──► documentos_parsed ──► regulamento_chunks ─►   Genie Agent (rows)
                                                                        │
                      job retencao_diario                               ▼
                      pipeline ─► sync_index ─────────────► regulamento_artigos ─► index ─► agent in code (search)
                               └► lista_retencao (visual data prep, as SQL) ──────────────► Genie Agent (rows)
                               ─► benchmark (13 questions) ───────────────────────────────► scoreboard
```

| Monday's step | Day 3 object |
|---|---|
| Select sources | two landing folders: the extract and the regulation PDF |
| Ingest | bronze streaming tables (`read_files`, each file read once) |
| Extract | `ai_parse_document`, then one row per article |
| Ontology, one certified definition | metric view `_gold.retencao.withdrawal_metrics` |
| Store facts | silver tables (`AUTO CDC`, SCD 1 and SCD 2) and gold materialized views |
| Retrieve | `regulamento` (rows, for Genie) and `buscar_regulamento` (search index, for the agent in code) |
| Permissions | `participante_sem_pii`, and the functions `ficha_participante` and `perfil_participante` |
| Serve | job `retencao_diario` keeps tables, index and list in step |
| Visual data prep | `lista_retencao`: the retention team's own step |
| Judge and benchmark | job task `benchmark`: 13 questions, the key for question 10 read from article 6 in force |
| Budget | the scoreboard: input tokens per answer, beside correctness |

## Genie Agent · Retenção · pipeline

It reads only `_gold.retencao`. It carries what Day 1 and Day 2 delivered, over the pipeline's tables.

| Deliverable | Day | In the Genie Agent as |
|---|---|---|
| One certified definition of the withdrawal rate | 1 | metric view `withdrawal_metrics` |
| Permissions: no CPF, no name | 1 | table `participante_sem_pii` |
| The regulation, retrieved by article | 1 | table `regulamento`, one row per article in force |
| The map and the rules (`AGENTS.md`) | 1 | the text instructions |
| Benchmark questions | 1 | sample questions and four example SQL statements |
| A governed tool for one participant | 2 | function `ficha_participante` |
| The scoreboard of `v0`, `v1` and the team `v2` | 1 and 2 | table `scoreboard` |
| Contact notes and exits | 0 | tables `atendimento`, `desligamento` |
| The retention list | 3 | table `lista_retencao` |

Tested through the conversation API on 15 Dec 2026, after version 2 had landed. All five answered:

| Question | Answer |
|---|---|
| Who should we call first, and what does article 6 give them? | the list by deadline; 30% for a participant with 7 years |
| How many people are on the retention list, by plan and exit reason? | 665; Novo Plano · PDV 429 |
| Show the withdrawal rate by exit year and plan | `MEASURE(withdrawal_rate)` from the metric view |
| Why is participant 104233 likely to withdraw the balance? | it called `ficha_participante(104233)` |
| How did each agent version score on the benchmark? | the scoreboard rows |

## Checklist, with the measured values

Two full rehearsals from the 09:00 state on 15 Dec 2026, the last one at 22:19. In both, all 31 cells of
`01_from_file_to_answer` finished without an error, in about 6 min 50 s. Where two runs gave different numbers, both are shown.

| Block | Check | Measured | Result |
|---|---|---|---|
| Setup | `00_setup`, all steps | 5 min 12 s | pass |
| Setup | The pipeline rebuilds Monday's tables | 0 rows of difference, both ways, in 6 tables | pass |
| 3.1 | First update of the pipeline, serverless, channel PREVIEW | 91 s | pass |
| 3.1 | Bronze keeps what landed, silver has one row per key | participante 50,370 → 50,000; atendimento 17,193 → 17,131; contribuicao 5,179,667 → 5,179,655 | pass |
| 3.1 | Two changes in the same second | 31 of 67 people end `desligado` when the order uses `ts_extracao` alone | pass |
| 3.1 | A change that arrives late | the change of 12 Nov wins over the change of 5 Nov that arrived on 20 Nov | pass |
| 3.1 | Expectation `valor > 0` | 12 rows dropped | pass |
| 3.1 | Refresh after this morning's extract | `contribuicao_total` GROUP_AGGREGATE; `taxa_resgate_mensal` NO_OP; `participante_360` COMPLETE_RECOMPUTE (MaxBy, PLAN_NOT_DETERMINISTIC) | pass |
| 3.1 | Money in a DOUBLE | 27,252 of 29,352 totals carry digits that no contribution has | pass |
| 3.2 | Version 1: 1 file, 12 articles, article 6 | 25% | pass |
| 3.2 | The agent, before version 2 | 25%, cites art-06 | pass |
| 3.2 | Version 2 lands, pipeline runs (51 s) | 12 articles, not 24; the table says 30% | pass |
| 3.2 | The slide's sentence, word for word ("… a participant with 6 years of tenure …") | used in the last rehearsal: 25%, 25%, 30% | pass |
| 3.2 | The agent, before the sync | still 25% | pass |
| 3.2 | `tasks/sync_index`, then the agent | 30%, cites art-06; the index was in step after about 45 s | pass |
| 3.3 | Job `retencao_diario`, three full runs | green; 3 min 31 s to 3 min 51 s (pipeline 42 to 62 s, index sync 45 to 48 s, retention list 7 to 9 s, benchmark 120 to 132 s); `sync_index` and `lista_retencao` run side by side | pass |
| 3.3 | Retention list | 665 people; Novo Plano · PDV 429 | pass |
| 3.3 | Genie Agent, five questions | all answered | pass |
| 3.3 | Visual data prep, on the canvas | not built | **open** |
| 3.4 | `BEGIN ATOMIC` with the bad file | error from the CHECK constraint; both tables still in November | pass |
| 3.4 | `BEGIN ATOMIC` with the corrected file | both tables in December; history shows one `TRANSACTION` | pass |
| 3.4 | `BEGIN TRANSACTION` by hand, with a second session | the second session saw the old rows; `ROLLBACK` restored both | pass |
| 3.4 | Bad query and fixed query | same 993,991 rows read; task time 825 to 1,116 ms against 239 to 296 ms; Novo Plano R$ 4,386.6 million against the correct R$ 403.6 million | pass |
| Close | 13 questions, team `v2`, on `_gold.retencao`, three runs | 84.6%, 84.6% and 92.3%; Tuesday was 84.6%; safety and memory probes pass in all three; question 10 correct in all three | pass |
| Close | Tuesday's question about article 6 | 30%, cites art-06 | pass |

## What differs from the deck's plan

These were found by running the demos. The slides and their notes were corrected.

1. **A sum of a DOUBLE did not force a full recompute.** Both `contribuicao_total` and `contribuicao_total_double`
   refreshed incrementally. The full recompute the room sees is `participante_360`, because it uses `max_by`. The
   DOUBLE lesson is now about the number itself. Gate 3 on slide 13 stays as the docs' warning.
2. **The search index reads a copy.** In this workspace an index accepts neither the table of a `REPLACE USING` flow
   nor a materialized view as its source (the second needs a workspace setting that is off). The job task
   `sync_index` copies the articles in force to the plain table `regulamento_artigos` and then calls `sync()`.
3. **The event log says `COMPLETE_RECOMPUTE`**, not `FULL_RECOMPUTE`.
4. **`contribuicao` has 5.2 million rows**, not 13 million.
5. **The bad query is a join that forgets the month**, not `SELECT *`. The first pair cost the same, so it showed nothing.
6. **The Genie Agent of the day is new: Retenção · pipeline.** Tuesday's agent, Retenção · contexto, was not changed.

## Open, and what to do

- **The canvas of the visual data prep is not built.** The file format of `.designer.ipynb` is not documented and a
  visual data prep could not be created through the API. Whether Designer is on in the workspace was not checked.
  Before class: **+ New → Visual data prep**. If it is there, build the list live with the steps in the notebook,
  section 15. If it is not, show the SQL task: it has the same steps and the job already runs it.
- **The file-arrival trigger was not fired.** It is created paused and the job was started with Run now.
- **`REFRESH POLICY INCREMENTAL STRICT` was not run.** It stays on the Policy slide as documentation.

## Workspace objects that cost money or are shared

- **Endpoint `docs_search`.** It did not exist any more on 15 Dec in the evening, so the setup created it again.
  It bills while it holds an index. Delete it after the course.
- **Schemas `retencao` in `_landing`, `_bronze`, `_silver`, `_gold`, and `_gold.apuracao`.** New schemas in the shared
  medallion catalogs. Nothing that already existed was touched. `account users` can read the four `retencao` schemas.
- **Tuesday's index `_lab_treinamento.contexto.regulamento_chunks_idx` is gone** with the old endpoint, and the app
  `agent-bricks-retencao` is stopped. Tuesday's notebook `00_context_end_to_end` would need its index step run again.

## If something breaks in class

| Problem | Do this |
|---|---|
| A pipeline update fails | Open the event log. Then run `00_setup` with `steps = pipeline,index,gold,job` (about 4 minutes) |
| The agent still says 25% after the sync | Run `tasks/sync_index` again and read its last line |
| The job fails on `benchmark` | The scoreboard keeps the three rows `Day 3 · rehearsal`: 84.6%, 84.6% and 92.3% on `_gold.retencao` |
| The Genie Agent is slow or fails | Run sections 15 and 20 of the notebook: the same answers, in code |
| Block 3.4 is out of time | Skip section 18 (the bad query). Sections 19 and 20 are the close |
