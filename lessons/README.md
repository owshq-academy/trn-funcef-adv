# Lessons: student notebooks

One Databricks notebook per day. Each one rebuilds that day's demo in small steps, and every step ends with **You should see** and the numbers measured on the training data.

| Day | Notebook | Lessons | Run time (all cells) |
|---|---|---|---|
| 1 | `day1/day1_lessons.py` | 1.0 to 1.8: from a bare model call to a measured agent | about 3 to 4 min |
| 2 | `day2/day2_lessons.py` | 2.0 to 2.8: session, memory, compaction, a governed tool, two colleagues, benchmark | about 4 to 5 min |

The run times are for the code alone. In class, with the reading and the questions, plan on about 90 minutes per notebook.

## Before class (instructor, once)

1. **Read access to the shared data.** Students copy tables from `_lab_treinamento.retencao` and read the regulation PDF from its volume:

   ```sql
   GRANT USE CATALOG ON CATALOG _lab_treinamento TO `GFUNCEF_CODAN_DATABRICKS`;
   GRANT USE SCHEMA, SELECT, READ VOLUME ON SCHEMA _lab_treinamento.retencao TO `GFUNCEF_CODAN_DATABRICKS`;
   GRANT CREATE SCHEMA ON CATALOG _lab_treinamento TO `GFUNCEF_CODAN_DATABRICKS`;
   ```

   Skip any grant the group already has. Each student creates their own schema, `_lab_treinamento.retencao_<nome>`, and owns it.
2. **Model endpoints.** The group needs *Can Query* on `databricks-claude-sonnet-5-5` and `databricks-claude-haiku-5-5` (Serving → endpoint → Permissions). Pay-per-token endpoints usually allow this by default.
3. **Serverless notebooks** must be enabled for the group.
4. **The regulation PDF** must be at `/Volumes/_lab_treinamento/retencao/arquivos/regulamento/regulamento_plano_exemplo.pdf`, and the table `_lab_treinamento.retencao.regulamento_secao` must exist. Both are created by `demo/setup`.

Nothing in the notebooks creates a serving endpoint, a vector index or any other always-on resource. Cost is pay-per-token model calls only: a few cents per student per notebook.

## Handing over to students

1. Share the `.py` files, or import them into a shared workspace folder: **Workspace → Import → File**. Databricks opens a `.py` that starts with `# Databricks notebook source` as a notebook.
2. Each student **clones** the notebook into their own folder (**⋮ → Clone**) and attaches **Serverless** compute.
3. Run the first cell. A **nome** box appears at the top: type your first name, in lowercase with no accents (for example `joao`). Use the **same name on every day**: Day 2 continues from the Day 1 schema.
4. Run the cells in order, top to bottom, and compare each result with the **You should see** text below it.

A student who missed Day 1 can start Day 2 directly: lesson 2.0 copies the tables and creates the metric view if they are missing.

## What students should expect

- **Model wording changes from run to run.** The numbers (665 pending, 65.3%, 625 for Novo Plano, 25%, 457) and the direction of every comparison stay the same.
- **Benchmark scores can move by one question** between runs (lessons 1.8 and 2.8). The better version stays better.
- **Lesson 2.5 is probabilistic by design.** A summary sometimes keeps the rule by chance. The notebook writes three summaries so the pattern shows; the text explains what to do if nothing leaks.
- Lessons 1.8 and 2.8 create MLflow experiments in the student's home folder (`day1-lessons`, `day2-lessons`). Open them from **Experiments** to see the traces.

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `AssertionError: Type your first name in the 'nome' box` | The box is empty or has accents or spaces | Type e.g. `maria` and run the cell again |
| `PERMISSION_DENIED` on `_lab_treinamento.retencao` | Grant from step 1 is missing | Run the grants |
| `PERMISSION_DENIED` / 403 calling the model | No *Can Query* on the endpoint | Step 2 |
| An answer comes back empty | The model used all its tokens on reasoning | Already handled (`max_tokens` 2000 to 4000); rerun the cell |
| `Table or view not found: regulamento_secao` (Day 2) | The shared table is missing | Step 4, then rerun lesson 2.0 |

## Cleaning up after the course

Each student schema is independent. To remove one:

```sql
DROP SCHEMA _lab_treinamento.retencao_<nome> CASCADE;
```

Then delete the experiments `day1-lessons` and `day2-lessons` from the student's home folder.

## Not in the notebooks

Deploying the agent as a serving endpoint (Day 2 deck, block 2.3) needs an always-on, billable endpoint, so it stays an instructor demo. The same goes for AI Search (vector) indexes, which are not set up in this workspace.

## How these notebooks were tested

On 2026-12-14 both notebooks ran end to end as serverless jobs with `nome=licoesteste`, Day 1 then Day 2, and every **You should see** was checked against the outputs. The test schema and experiments were dropped afterwards.
