# Day 4 · Runbook

Thursday 17 Dec 2026, 09:00 to 12:00. Deck: `presentations/d4-declarative-automation-bundles.html`.

The bundle is in `demo/day4/retencao`. The four demos were built and run on 16 Dec 2026, in the afternoon:
blocks 4.1 and 4.3 in the training workspace (dev), block 4.2 on the laptop and in dev, block 4.4 in the
second workspace (prod). At 20:18 the four blocks were run again in class order, from the 09:00 state, with one
result in prod at the end: the job ran and its tables are the same as in dev. Every number below was measured on that day. All data is synthetic.

**Read these first:**

- **Prod works end to end.** Block 4.4 ends with **Run now** in prod and the list of 665 people.
- **The demo slides are 16, 25, 37 and 46.** Each one has the same steps as this file, in the same order.
- **There is no Azure DevOps project.** The two pipeline files were checked against the Azure Pipelines
  schema and never run. The login with no stored secret (federation) cannot be shown live.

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

## Before class

1. **CLI 1.31.0 or newer.** `databricks -v`. The bundle refuses an older one.
2. **One login for each workspace.** The bundle picks the login by the host in `databricks.yml`.

   ```bash
   databricks auth login --host https://adb-7405610927675520.0.azuredatabricks.net     # dev and ci
   databricks auth login --host https://adb-2090585310411504.4.azuredatabricks.net     # prod
   databricks auth profiles                                                            # both must say Valid: YES
   ```

   If two profiles have the same host, the CLI asks which one. Then add `-p <profile>` to each command.
3. **Two terminal tabs**, both in `demo/day4/retencao`. The left tab is you. In the right tab run:

   ```bash
   source ~/.funcef-day4/sp-bundle-cd.env
   databricks current-user me -t prod          # must print "displayName": "sp-bundle-cd"
   ```

   The right tab is now the service principal, for prod only. To go back:
   `unset DATABRICKS_AUTH_TYPE DATABRICKS_CLIENT_ID DATABRICKS_CLIENT_SECRET`.
4. **Java 11 or 17** for the unit test (`java -version`). Java 24 breaks PySpark 3.5 with a py4j error.
5. **One command checks all of it.** In the left tab:

   ```bash
   ./scripts/preflight.sh
   ```

   It changes nothing. It checks the CLI, Java, the branch, the three logins, that dev and ci are deployed and
   clean, that prod is empty and its landing files are there, the unit test, and that no file has a leftover of a
   rehearsal. Measured on 16 Dec: 14 lines `ok`, then "Ready for class", in about 40 s. A line marked `FAIL` says what to run.
6. **The folder is committed.** `git diff` shows each live change, and `git restore .` in `demo/day4/retencao`
   undoes all of them. The prod target also checks that the branch is `main`.

## Block 4.1 · the plan shows the click (slide 16, about 10 minutes)

Left tab, and the job page in the training workspace.

| Step | Do | Measured |
|---|---|---|
| 1 | `databricks bundle deploy -t dev` | about 6 s. First deploy: `Resources: 5 created`. Later: `0 created, 0 changed, 0 deleted, 5 unchanged` |
| 1 | Open the job: `databricks bundle summary -t dev` prints the links | name `[dev p000867] retencao_diario`, trigger paused, tag `dev: p000867`. The schemas are `dev_p000867_retencao` |
| 2 | In the job page press **Disconnect from source**, confirm with **Disconnect**, then in **Job details** add the tag `urgente` = `sim`. Change no file | not rehearsed with a click: the tag was added with the Jobs API. A job deployed by a bundle is locked in the UI until you disconnect it ([Databricks help center](https://kb.databricks.com/jobs/cant-edit-jobs-created-using-databricks-asset-bundles-dabs-using-the-ui)). The deploy of step 4 locks it again |
| 3 | `databricks bundle plan -t dev` | `update jobs.retencao_diario` and `Plan: 0 to add, 1 to change, 0 to delete, 4 unchanged` |
| 3 | `databricks bundle plan -t dev -o json > plan.json`, open it, search `urgente` | `"tags['urgente']": {"action": "update", "remote": "sim"}`. It has `remote`, and no `old` and no `new` |
| 4 | `databricks bundle deploy -t dev --plan plan.json` | `Updated jobs.retencao_diario` and `1 changed`. Refresh the job: the tag is gone |
| 5 | Keep the tag: in `resources/job.yml` add `tags:` / `urgente: sim` above `max_concurrent_runs`, then plan with `-o json` | `1 to change`, and the field is now `{"action": "update", "new": "sim"}`: `new`, and no `remote` |

After step 5, remove the two lines again (or `git restore resources/job.yml`). Do not deploy them.

Two things to say out loud (slide 13 shows them):

- The text plan of CLI 1.31 prints only the resource (`update jobs.retencao_diario`). It prints no `~` or `-`
  line for each field. The field detail is only in the JSON plan.
- The JSON plan also lists `edit_mode`: `old` and `new` are `UI_LOCKED`, `remote` is `EDITABLE`. The edit by
  hand unlocked the job, and the deploy locks it again.

If it breaks: open `demo/day4/rehearsal/plan-after-the-click.json` and read the same two fields.

## Block 4.2 · the check (slide 25, about 12 minutes)

The login with no stored secret (the federation policy) cannot be shown: there is no Azure DevOps project.
Slides 19 to 24 explain it. What is shown live is who the pipeline is, and the check itself.

| Step | Do | Measured |
|---|---|---|
| 1 | Both tabs: `databricks current-user me -t prod` | left: your own name. Right: `"displayName": "sp-bundle-cd"`. Here the login is a secret in a file. In Azure DevOps it would be the token of the run |
| 2 | Open `pipelines/bundle-ci.yml` and `scripts/check.sh` side by side: the same four commands. Left tab: `./scripts/check.sh` | 54 s: `1 passed`, the prod target validates, deploy to `ci`, dry run `COMPLETED`, then "The check passed" |
| 3 | Break the rule (block 4.3, step 1), run `./scripts/check.sh` again, then put the rule back | exit code 1 after about 7 s. Only step 1 ran: `assert 25.0 == 50.0`. Nothing was deployed |
| 4 | The pull-request change: in `resources/job.yml` add `max_retries: 2` to the task `pipeline`, then `databricks bundle plan -t ci` | `update jobs.retencao_diario`, `1 to change`. JSON: `tasks[task_key='pipeline'].max_retries` with `"new": 2` |

Then take the line out again: `git restore resources/job.yml`. The same change goes to prod in block 4.4, step 4.
If it stays in the file, the deploy of step 3 already carries it, and the plan of step 4 shows `0 to change`.

The check has three layers here, not the five of slide 35. Pipeline tests (Beta) are off in this workspace:
`databricks pipelines test` answers "Pipeline testing is not enabled for this pipeline. Contact your
Databricks account team to join the preview." The benchmark job is not in the bundle.

## Block 4.3 · break it twice, read the count (slide 37, about 8 minutes)

Left tab, and the pipeline page in the training workspace.

| Step | Do | Measured |
|---|---|---|
| 1 | In `src/pipelines/retencao_medalhao/retencao/regras.py` replace `desligamento.where(F.col("opcao").isNotNull())` with `desligamento`. Run `uv run pytest tests/unit -q` | `E  assert 25.0 == 50.0` and `1 failed in 5.90s` |
| 1 | Put the filter back, run again | `1 passed in 5.71s` |
| 2 | In `transformations/03_gold.sql`, in `taxa_resgate_mensal`, change `${silver}.desligamento` to `${silver}.desligamentos` | |
| 2 | `databricks bundle validate -t dev` | `Validation OK!` It reads the files and runs no pipeline code |
| 2 | `databricks bundle deploy -t dev`, then `databricks pipelines dry-run retencao_medalhao -t dev` | fails after 57 s: `Failed to resolve flow: '_gold.dev_p000867_retencao.taxa_resgate_mensal'` and `[TABLE_OR_VIEW_NOT_FOUND] The table or view _silver.dev_p000867_retencao.desligamentos cannot be found` |
| 2 | Catalog Explorer, `_gold.dev_p000867_retencao`: read "last altered" of any table | unchanged. No table was written |
| 2 | Put the name back, deploy, dry run again | `Update … is COMPLETED` in 42 s |
| 3 | Pipeline `[dev p000867] retencao_medalhao` · Tables · `contribuicao` · data quality | `valor_positivo`: 5,179,655 passed, **12 failed and dropped**. `tipo_conhecido`: 5,179,667 passed, 0 failed |

**The rule in the bundle is not the first version of slide 30.** That version counted with
`(opcao == "resgate").cast("int")`. For a person with no option that gives null, and an average skips nulls.
So with the filter removed it still answers 50.0 and the test stays green. The bundle, and now the slide, count
with `F.when(F.col("opcao") == "resgate", 1).otherwise(0)`. Then the filter matters, and the test fails with 25.0.

## Block 4.4 · a person, then no person (slide 46, about 8 minutes)

Both tabs, and the prod workspace. Open the job by its link, not through the job list: the list shows other
projects. `databricks bundle summary -t prod` prints the link after step 3. Run it in the right tab: in the left
tab it also prints a recommendation with your e-mail address.

The prod target in `databricks.yml` is the one of slide 41: mode production, a fixed `root_path` in the home
of the service principal, `run_as` the service principal, and one permission.

| Step | Tab | Do | Measured |
|---|---|---|---|
| 1 | left, you | `databricks bundle deploy -t prod` | exit code 1. First `Created schemas.bronze`, `gold`, `silver`. Then: `Cannot bind the service principal provided in 'run_as' field (sp-bundle-cd) to the pipeline. The user creating or updating the pipeline must have 'servicePrincipal.user' role on the service principal. (403 PERMISSION_DENIED)` |
| 1 | | Catalog Explorer: owner of `_silver.retencao` | you. The deploy failed, and three schemas stayed, owned by a person |
| 2 | right, service principal | `databricks bundle deploy -t prod` | exit code 1: `Principal 'sp-bundle-cd' does not have USE SCHEMA on Schema '_silver.retencao'. (403 PERMISSION_DENIED)`, the same for bronze and gold. It does not say who the owner is |
| 3 | left, you | `databricks bundle destroy -t prod --auto-approve` | `Destroy: 3 deleted` |
| 3 | right | `databricks bundle deploy -t prod` | 11 to 21 s, `Resources: 7 created` (three schemas, the pipeline, the job, two permission sets) |
| 3 | | Open the job: Owner, and Run as | both `sp-bundle-cd`. Permissions: the service principal is owner, `admins` can manage. No person's name |
| 4 | right | Add `max_retries: 2` to the task `pipeline` in `resources/job.yml`. Then `databricks bundle plan -t prod -o json > plan.json`, read it, then `databricks bundle deploy -t prod --plan plan.json` | plan: `0 to add, 1 to change, 0 to delete, 6 unchanged`, field `tasks[task_key='pipeline'].max_retries` with `"new": 2`. Deploy: `Updated jobs.retencao_diario`, `1 changed`. The job shows 2 retries on the task `pipeline` |
| 5 | left, you | Open the job by its link and press **Run now** | 2 min 17 s, both tasks succeed. You started it, and it runs as `sp-bundle-cd` |
| 5 | | Catalog Explorer, `_gold.retencao.lista_retencao`, sample data. Or in the SQL editor: `SELECT count(*) FROM _gold.retencao.lista_retencao` | 665. Every table has the owner `sp-bundle-cd`. The list has no CPF and no name |

**While the job runs, show slide 47 and come back.** The first run in prod builds every table, so it always takes
the full time: 2 min 20 s and 2 min 17 s in two runs. A `bundle destroy` deletes the tables, and the next run
builds them again.

Two more facts measured on the way, good for questions:

- With no `root_path` in the prod target, a person gets
  `Error: target with 'mode: production' must set 'workspace.root_path' to make sure only one copy is deployed`.
  The service principal gets the same sentence as a recommendation and may deploy.
- With `root_path` under `/Workspace/Shared` and no `run_as`, the person's deploy works. Owner and Run as are
  the person. Every command then prints a warning that all workspace users can write to that folder, and the
  service principal's deploy fails with the same `USE SCHEMA` error as in step 2.

After the block, leave prod empty again for the next rehearsal: right tab,
`databricks bundle destroy -t prod --auto-approve`.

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

## Put everything back

```bash
cd demo/day4/retencao
git restore .                                       # undoes every live edit in this folder
databricks bundle deploy -t dev                     # left tab: the workspace follows the files again
databricks bundle plan -t dev                       # 0 to add, 0 to change, 0 to delete
databricks bundle destroy -t prod --auto-approve    # right tab: prod is empty again
```

If step 1 of block 4.4 was run and step 3 was not, three schemas of yours stay in prod. Remove them from the
left tab with the same `destroy` command.

## Remove it after the course

```bash
databricks bundle destroy -t ci  --auto-approve     # measured: Destroy: 5 deleted
databricks bundle destroy -t dev --auto-approve
databricks bundle destroy -t prod --auto-approve    # right tab, when prod is not empty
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
