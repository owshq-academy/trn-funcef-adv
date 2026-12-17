# Day 4 · Runbook

Thursday 17 Dec 2026, 09:00 to 12:00. Deck: `presentations/d4-declarative-automation-bundles.html`.

**How to use this file.** The deck stops for a demo four times. When you reach one of these slides, leave the
slide on screen, go to the section with the same number here, and follow it from top to bottom.

| When you reach | Go to | Terminal tab | Time |
|---|---|---|---|
| **Slide 19** · Live: the plan shows the click | [SLIDE 19](#slide-19--block-41--the-plan-shows-the-click) | YOU | 10 min |
| **Slide 28** · Live: who the pipeline is, then the check | [SLIDE 28](#slide-28--block-42--who-the-pipeline-is-then-the-check) | YOU, and one command in PIPELINE | 12 min |
| **Slide 39** · Live: break it twice, read the count | [SLIDE 39](#slide-39--block-43--break-it-twice-read-the-count) | YOU | 8 min |
| **Slide 48** · Live: a person, then no person | [SLIDE 48](#slide-48--block-44--a-person-then-no-person) | both | 8 min |

The step numbers are the numbers on the slide. Each step says where to do it, what to run, and what you must see.
When the demo is finished, click the slide: the first click shows the expected results, the second the cards below.

---

## Before class · open two terminal tabs

| Tab name | Who it is | Used for |
|---|---|---|
| **YOU** | your own account | everything in dev and ci, and the prod steps marked YOU |
| **PIPELINE** | the service principal `sp-bundle-cd`. It plays the part of Azure DevOps | only the prod steps marked PIPELINE |

**Tab YOU**

```bash
cd ~/GitHub/trn-funcef-adv/demo/day4/retencao
databricks current-user me -t prod        # your account
./scripts/preflight.sh                    # 14 lines "ok", then "Ready for class."
```

**Tab PIPELINE**

```bash
cd ~/GitHub/trn-funcef-adv/demo/day4/retencao
source ~/.funcef-day4/sp-bundle-cd.env
databricks current-user me -t prod        # sp-bundle-cd
```

If `preflight.sh` says "right tab", it means the tab PIPELINE.

Two rules for the day:

- Both tabs must be in the folder `retencao`. In another folder the CLI says `databricks.yml not found`.
- Save the file in the editor before you run a command. `git restore .` undoes all your live edits.

If a login fails: `databricks auth login --profile funcef` (dev) or `databricks auth login --profile development` (prod).

---

## SLIDE 19 · Block 4.1 · the plan shows the click

**The message:** someone changed the job by hand. The plan shows it, and the deploy removes it.

### Step 1 · Deploy the folder to dev

Tab **YOU**:

```bash
databricks bundle deploy -t dev
databricks bundle summary -t dev
```

**See:** `5 unchanged`, then a list of links. Open the link of the job `[dev p000867] retencao_diario`.

### Step 2 · Change the job by hand

**Browser**, on the job page:

1. Press **Enable edits** and confirm. Some workspaces call it **Disconnect from source**. A job deployed by a bundle is locked until you do this.
2. In **Job details**, add the tag `urgente` with the value `sim`.

**See:** the tag on the job. No file changed.

### Step 3 · Ask for the plan

Tab **YOU**:

```bash
databricks bundle plan -t dev
databricks bundle plan -t dev -o json > plan.json
grep -A3 "tags\['urgente'\]" plan.json
```

**See:** `Plan: 0 to add, 1 to change, 0 to delete, 4 unchanged`. Then the field:

```
"tags['urgente']": {
  "action": "update",
  "remote": "sim"
```

**Say:** the workspace has it (`remote`), and no file has it. The text plan names only the job. The field is in the JSON.

### Step 4 · Deploy that plan

Tab **YOU**:

```bash
databricks bundle deploy -t dev --plan plan.json
```

**See:** `Updated jobs.retencao_diario` and `1 changed`. Refresh the job page: the tag is gone.

**Optional, "how do you keep it?"** In `resources/job.yml`, above `max_concurrent_runs: 1`, add:

```yaml
      tags:
        urgente: sim
```

```bash
databricks bundle plan -t dev -o json | grep -A3 "tags\['urgente'\]"     # now "new": "sim"
git restore .                                                            # do not deploy it
```

**If it breaks:** open `demo/day4/rehearsal/plan-after-the-click.json` and show the same field.

---

## SLIDE 28 · Block 4.2 · who the pipeline is, then the check

**The message:** the same commands run for every pull request, and they stop a bad change before a person reads it.

### Step 1 · Ask who the pipeline is

Tab **YOU**, then tab **PIPELINE**, the same command:

```bash
databricks current-user me -t prod
```

**See:** your account in YOU, `sp-bundle-cd` in PIPELINE.

**Say:** here the login is a secret in a file. In Azure DevOps it is the token of the run, with no stored secret
(slides 22 to 27). We have no Azure DevOps project, so this terminal plays its part.

### Step 2 · Run the check

**Editor:** show `pipelines/bundle-ci.yml` and `scripts/check.sh` side by side. They have the same four commands.

Tab **YOU**:

```bash
./scripts/check.sh
```

**See:** after about 1 minute, `The check passed. A person can review the change now.`

### Step 3 · Break the rule, run it again

**Editor:** `src/pipelines/retencao_medalhao/retencao/regras.py`, line 7.

```python
    escolheu = desligamento.where(F.col("opcao").isNotNull())     # before
    escolheu = desligamento                                       # after
```

Tab **YOU**:

```bash
./scripts/check.sh
git restore .
```

**See:** it stops at step 1 of 4, after about 7 seconds: `assert 25.0 == 50.0`. Nothing was deployed.

### Step 4 · Make the change of the pull request

**Editor:** `resources/job.yml`, line 16. Add one line under `- task_key: pipeline`:

```yaml
        - task_key: pipeline
          max_retries: 2
```

Tab **YOU**:

```bash
git diff resources/job.yml
databricks bundle plan -t ci
git restore .
```

**See:** one green line in the diff, then `update jobs.retencao_diario` and `1 to change`.

**Do not forget the `git restore .`** If the line stays in the file, the demo of slide 48 shows `0 to change`.

**If it breaks:** open `demo/day4/rehearsal/check-with-the-rule-broken.txt`.

---

## SLIDE 39 · Block 4.3 · break it twice, read the count

**The message:** each test finds a different mistake. The unit test finds a wrong rule, the dry run finds a wrong
table name, and the expectation counts bad rows.

### Step 1 · Break the rule in the function

**Editor:** `regras.py`, line 7, the same change as on slide 28.

Tab **YOU**:

```bash
uv run pytest tests/unit -q         # 1 failed · assert 25.0 == 50.0
git restore .
uv run pytest tests/unit -q         # 1 passed
```

**Say:** about 6 seconds, on the laptop, with no workspace.

### Step 2 · Break one table name

**Editor:** `src/pipelines/retencao_medalhao/transformations/03_gold.sql`, line 52. Add an `s`:

```sql
FROM ${silver}.desligamento      -- before
FROM ${silver}.desligamentos     -- after
```

Tab **YOU**:

```bash
databricks bundle validate -t dev
databricks bundle deploy -t dev
databricks pipelines dry-run retencao_medalhao -t dev
```

**See:** `validate` says `Validation OK!`, because it runs no pipeline code. The dry run fails after about 1 minute:
`TABLE_OR_VIEW_NOT_FOUND`, and it names `desligamentos`. No table was written.

Put it back, in tab **YOU**:

```bash
git restore .
databricks bundle deploy -t dev
databricks pipelines dry-run retencao_medalhao -t dev     # COMPLETED, about 45 seconds
```

### Step 3 · Read what the rule dropped

**Browser:** open the pipeline `[dev p000867] retencao_medalhao` (the link is in `databricks bundle summary -t dev`),
then **Tables**, `contribuicao`, **View data quality**.

**See:** `valor_positivo`: 5,179,655 rows passed and **12 dropped**.

**If it breaks:** step 1 needs no network. For steps 2 and 3, show Wednesday's pipeline page.

---

## SLIDE 48 · Block 4.4 · a person, then no person

**The message:** when a person deploys, the person owns it and the next one is blocked. When the service principal
deploys, no person's name is on the job.

Change tabs with care here. Each step says which one.

### Step 1 · Deploy as a person

Tab **YOU**:

```bash
databricks bundle deploy -t prod
```

**See:** it creates three schemas, then fails: `Cannot bind the service principal provided in 'run_as' field`.

**Browser,** prod workspace, Catalog Explorer, `_silver.retencao`: the owner is you. The failed deploy left it behind.

### Step 2 · Deploy as the service principal

Tab **PIPELINE**:

```bash
databricks bundle deploy -t prod
```

**See:** it fails: `Principal 'sp-bundle-cd' does not have USE SCHEMA on Schema '_silver.retencao'`.
It does not say who the owner is.

### Step 3 · Clean up, then no person deploys

Tab **YOU**:

```bash
databricks bundle destroy -t prod --auto-approve     # Destroy: 3 deleted
```

Tab **PIPELINE**:

```bash
databricks bundle deploy -t prod                     # 7 created, about 15 seconds
databricks bundle summary -t prod                    # open the job link
```

**See,** on the job page: **Owner** and **Run as** are both `sp-bundle-cd`.

Open the job by its link. The job list shows other projects.

### Step 4 · Deploy one change as a plan, then Run now

**Editor:** `resources/job.yml`, line 16, add `max_retries: 2` again, as on slide 28.

Tab **PIPELINE**:

```bash
databricks bundle plan -t prod                       # 1 to change, 6 unchanged
databricks bundle plan -t prod -o json > plan.json
grep -A3 'max_retries.*{' plan.json                  # "new": 2
databricks bundle deploy -t prod --plan plan.json    # 1 changed
```

**Say:** between the plan and the deploy, the central team approves.

**Browser,** the job page: press **Run now**. It takes about 2 min 20 s. Show slide 49 while it runs, and come back.

**See:** both tasks succeed. You pressed the button, and it ran as `sp-bundle-cd`. Then in the SQL editor:

```sql
SELECT count(*) FROM _gold.retencao.lista_retencao     -- 665, the same list as in dev
```

**If it breaks:** open `demo/day4/rehearsal/block-4-4-full-run.txt`, the log of a full run.

---

## After class · put everything back

Tab **YOU**:

```bash
git restore .
databricks bundle deploy -t dev
```

Tab **PIPELINE**, only when you want prod empty again for a new rehearsal. It deletes the tables too:

```bash
databricks bundle destroy -t prod --auto-approve
```

If you stopped slide 48 after step 1, the three schemas are yours: run that `destroy` in tab **YOU**.

---

# Reference

Nothing from here on is needed during the class. Every number in this file was measured on 16 Dec 2026, and the
four demos were run in class order that evening. All data is synthetic.

## Questions the class may ask

- **Why does the unit test count with `F.when(…).otherwise(0)`?** With `(opcao == "resgate").cast("int")`, a person
  with no option gives null, and an average skips nulls. With the filter removed the answer is still 50.0, and the
  test stays green.
- **Slide 38 shows more tests than the check. Why?** Pipeline tests are in Beta and not enabled in this workspace,
  and the benchmark job is not in the bundle.
- **What if the prod target has no `root_path`?** A person gets `target with 'mode: production' must set
  'workspace.root_path' to make sure only one copy is deployed`. The service principal gets the same sentence as a
  recommendation and may deploy.
- **What about `/Workspace/Shared` and no `run_as`?** The person's deploy works, and the person is Owner and Run as.
  Every command warns that all workspace users can write to that folder. The service principal then gets the same
  `USE SCHEMA` error as in step 2 of slide 48.
- **What else is in the plan of slide 19?** The field `edit_mode`: `UI_LOCKED` in the files, `EDITABLE` in the
  workspace. The click unlocked the job, and the deploy locks it again.

## What exists

| What | Where | State at 09:00 |
|---|---|---|
| The bundle `retencao` | `demo/day4/retencao` | validates for `dev`, `ci` and `prod` |
| Target `dev` | training workspace · job `[dev p000867] retencao_diario`, pipeline `[dev p000867] retencao_medalhao`, schemas `dev_p000867_retencao` in `_bronze`, `_silver`, `_gold` | deployed, run once, plan is clean |
| Target `ci` | training workspace · job `[ci] retencao_diario`, pipeline `[ci] retencao_medalhao`, schemas `ci_retencao` | deployed, dry run passed |
| Target `prod` | second workspace · job `retencao_diario`, pipeline `retencao_medalhao`, schemas `retencao` | **empty on purpose**: block 4.4 creates it live |
| Catalogs `_landing`, `_bronze`, `_silver`, `_gold` | second workspace · on `abfss://unitycatalog@stgowshq.dfs.core.windows.net/` | storage works · `_landing.retencao` has the 482 landing files · the other three are empty until block 4.4 · `sp-bundle-cd` can create, you can read |
| Service principal `sp-bundle-cd` | second workspace · application ID `501f6101-0a8b-4fa9-afc9-d2de6e032bbe` | created · its secret expires on 19 Dec 2026 |
| Login file of the service principal | `~/.funcef-day4/sp-bundle-cd.env` (outside the repository, only you can read it) | written and tested |
| The pull-request check, for a laptop | `retencao/scripts/check.sh` | run: 54 s, passes · stops at step 1 when the rule is broken |
| The two Azure DevOps pipelines | `retencao/pipelines/bundle-ci.yml` and `bundle-cd.yml` | pass the Azure Pipelines schema · never run |
| Fallback files | `demo/day4/rehearsal/` | the plan after the click, the log of a failed check, the log of a full run of block 4.4 |

The bundle's tables in dev are the same as Wednesday's, and the tables in prod are the same as in dev (nine tables,
row counts and content hashes). Compared row by row (`EXCEPT ALL`, both ways):
`participante_360` 50,000 rows and 0 differences, `contribuicao` 5,179,655 and 0, `lista_retencao` 665 and 0.

Wednesday's own objects (pipeline `retencao_medalhao`, job `retencao_diario`, schema `retencao` in the
training workspace) are not touched by the bundle. The bundle makes copies with a prefix.

## What is not ready

1. **No Azure DevOps project.** `bundle-ci.yml` and `bundle-cd.yml` were not run. The federation login was
   not tested anywhere. The service principal logs in with a secret in a file.
2. **The benchmark and the search index are not in the bundle.** The bundle's job has two tasks (`pipeline`,
   `lista_retencao`). Wednesday's job has four. The other two need the search endpoint and the lab tables,
   which exist only in the training workspace.
3. **The click in the UI of block 4.1** was not rehearsed. The tag was added with the Jobs API.

## How prod was set up

Done once on 16 Dec 2026. Nothing here has to be repeated for the class.

1. Azure: the storage account `stgowshq` with the container `unitycatalog`. The access connector `one-way-solution`
   has the role **Storage Blob Data Contributor** on it. The roles **Contributor** and **Owner** do not give access to files.
2. Databricks: the external location `stgowshq`, and the catalogs `_landing`, `_bronze`, `_silver`, `_gold` on it.
3. Rights of `sp-bundle-cd`: `USE CATALOG` and `CREATE SCHEMA` on bronze, silver and gold. `USE CATALOG`,
   `USE SCHEMA` and `READ VOLUME` on landing.
4. Rights of the presenter: `USE SCHEMA` and `SELECT` on the catalogs bronze, silver and gold. Without them not even
   the owner of the catalog can read a table, because the service principal owns the schemas. The grant is on the
   catalog, so it stays after a `bundle destroy`.
5. The schema `_landing.retencao` with the volumes `oracle_extract` and `regulamento`, and a copy of the 482 landing
   files of the training workspace (`databricks fs cp -r`, 40 s).

## Remove it after the course

```bash
databricks bundle destroy -t ci  --auto-approve     # measured: Destroy: 5 deleted
databricks bundle destroy -t dev --auto-approve
databricks bundle destroy -t prod --auto-approve    # tab PIPELINE, when prod is not empty
```

`destroy` deletes the job, the pipeline with its tables, and the three schemas of that target. It does not
touch Wednesday's objects.

Created in the prod workspace for this day, to remove by hand:

- the service principal `sp-bundle-cd` (Settings > Identity and access > Service principals), with its secret
- the landing files in `_landing.retencao` (they go away with the catalog)
- its permission `CAN_USE` on the SQL warehouse `owshq-uber-eats`
- the catalogs `_landing`, `_bronze`, `_silver`, `_gold`, then the external location `stgowshq`, then the storage
  account `stgowshq` in Azure, if nothing else uses it
- the file `~/.funcef-day4/sp-bundle-cd.env` on this laptop
- the personal access token of the prod workspace that was used for the build: revoke it

In the training workspace, the endpoint `docs_search` from Wednesday still bills while it holds an index:
delete it after Friday.
