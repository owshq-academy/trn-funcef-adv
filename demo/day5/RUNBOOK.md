# Day 5 · Runbook

Friday 18 Dec 2026, 09:00 to 12:00. Deck: `presentations/d5-governance-cost-and-finops.html`.

**How to use this file.** The deck stops for a demo four times. When you reach one of these slides, leave the
slide on screen, go to the section with the same number here, and follow it from top to bottom.

| When you reach | Go to | Where | Time |
|---|---|---|---|
| **Slide 16** · Live: the same question, two people | [SLIDE 16](#slide-16--block-51--the-same-question-two-people) | notebook `01_protect` | 10 min |
| **Slide 27** · Live: a load that never came | [SLIDE 27](#slide-27--block-52--a-load-that-never-came) | notebook `02_watch` | 7 min |
| **Slide 39** · Live: the price of one answer | [SLIDE 39](#slide-39--block-53--the-price-of-one-answer) | notebook `03_pay` | 5 min |
| **Slide 49** · Live: catch a job that hangs | [SLIDE 49](#slide-49--block-54--catch-a-job-that-hangs) | job page, mailbox, terminal | 5 min |

**One thing to start early:** press **Run now** on `hang_job` when you reach **slide 46**. It needs 3 minutes to hit its limit.

**The close, at 12:00:** slides 52 to 56 review one day each, and slide 57 is the last slide of the week. If time is short, press **End** to go to slide 57.

Everything runs in the **production workspace**, on the tables that Thursday's bundle deployed. All data is synthetic.

---

## Before class · 08:30

**1. Terminal,** one tab, in your own name:

```bash
cd ~/GitHub/trn-funcef-adv/demo/day5
unset DATABRICKS_AUTH_TYPE DATABRICKS_CLIENT_ID DATABRICKS_CLIENT_SECRET
./preflight.py
```

**See:** `Ready for class.` A line `wait` is not an error: it says what is still on its way.

**2. Browser,** the [production workspace](https://adb-2090585310411504.4.azuredatabricks.net). Open these tabs:

| Tab | What |
|---|---|
| 1 | Workspace > your folder > `funcef-adv-demo/demo/day5` > `01_protect` |
| 2 | the same folder > `02_watch` |
| 3 | the same folder > `03_pay` |
| 4 | Jobs & Pipelines > `hang_job` |
| 5 | the mailbox of your Databricks user, for slide 49 |

**3. Warm the notebooks.** In each of the three: connect to **Serverless**, then run only the cells above **Step 1**.
A cold start needs up to 1 minute, and you do not want it in front of the class.

If `preflight.py` finds a policy, a tag or a price, open `00_reset` and press **Run all** (35 seconds).

---

## SLIDE 16 · Block 5.1 · the same question, two people

**The message:** the mask is on the data, so it works for a person, for a report and for an agent.

Notebook **`01_protect`**. Two names ask the same question: `eu` is you, in the group `retencao_analistas`. `colega` is
a second identity, `colega-sem-acesso`, outside the group.

### Step 1 · Read the row as it is today

Run the cells of Step 1.

**See:** both names read `453.593.837-71` and `45834.32`. `SecureView in the plan of the colleague: False`.

**Ask:** who else in this room could run this?

### Step 2 · Tag two columns, add two policies

Run the cells of Step 2 one by one: the tags, the two functions, the two policies, then the cell that waits.

**See:** `the mask acts after 1 seconds`. In the rehearsals it was between 1 and 11 seconds. The docs say it can take some minutes.

**Ask:** which two names go in the exception? The analysts, and the identity that runs the pipeline. Without the second
one, the pipeline reads masked values and writes them into the table for ever.

### Step 3 · Ask again, as two people

**See:** you read the same values. The colleague reads `***.***.***-71` and an empty balance. The plan of the colleague
has `SecureView`, and your plan does not.

**Ask:** what is new in the plan?

### Step 4 · Ask an agent for the CPF

**See:** the same agent, with no rule in its prompt. With the name of an analyst it answers with the CPF. With the name
of the colleague it answers with `***.***.***-71`.

**Say:** look at the balance. The agent says "no value is recorded". That is wrong: the value is hidden. The mask
protects the data, and it can also mislead the agent. Say what empty means.

**Ask:** who keeps the secret now?

**Leave the policies on.** The group is in the exception, so blocks 5.2 and 5.3 work for you.

**If it breaks:** go back to slide 8, "two answers", and read the two results.

---

## SLIDE 27 · Block 5.2 · a load that never came

**The message:** a job can end with Success and bring no data. Ask for the age of the data, not for the state of the job.

Notebook **`02_watch`**.

### Step 1 · Read the rows that were dropped

**See:** the rule `valor_positivo`: 5,179,655 passed and **12 failed**. The next cell shows the 12 rows in bronze: every one
has the value `-1.0`. The last cell says who gets an e-mail: `nobody`.

**Browser, if you want the page:** Jobs & Pipelines > `retencao_medalhao` > **Tables** > `contribuicao` > **View data quality**.
Choose an update that loaded rows.

**Ask:** who should know about these rows?

### Step 2 · Run the load with an empty folder

Run the first cell and talk while it runs: 20 to 45 seconds. Since 06:45 no file came.

**See:** `SUCCESS`. Then three answers:

1. silver: the last new row came at 06:45
2. gold: written a moment ago, with the same old rows
3. the last cell: `silver, last new row` is **LATE**, and `gold, last write` looks fresh

**Ask:** what does the job page say?

### Step 3 · Open the monitor

**Browser:** Catalog > `_silver` > `retencao` > **Details** > **Data Quality Monitoring** > **View results**.
The notebook cell shows the same from the system table.

**See:** one status for each of the nine tables. On Thursday evening all were `Training`, with the reason `RECENTLY_CREATED`.
Read whatever is there on Friday. Both answers are good for the class:

- `Training`: the monitor does not know yet. Turn it on weeks before you need it.
- `Unhealthy` on `contribuicao_diaria`: it found the late load, and nobody wrote a rule.

**Ask:** is Training good news?

### Step 4 · Ask who reads the balance

**See:** by table, two levels: `participante_360`, then `lista_retencao`. By column, `saldo_atual` feeds `faixa_saldo`.
Then the function `perfil_participante` answers with a profile. It reads the same column, and it is in no list.
The last cell finds it in the text of the functions.

**Say:** Databricks writes it in the docs: lineage does not look inside the body of a function.

**Ask:** who is missing from the list?

**Optional, the page Conduct impact analysis** (Beta): only if an account admin turned it on. Catalog > `_gold.retencao.participante_360`
> **Lineage** > **Conduct impact analysis** > **Column-level** > `saldo_atual`. Use the gold column: for this pipeline,
Databricks records no column lineage from silver to gold.

**If it breaks:** go back to the slide "The load" and read the two charts.

---

## SLIDE 39 · Block 5.3 · the price of one answer

**The message:** the biggest line of the bill is the thing that waits, not the thing that works.

Notebook **`03_pay`**.

### Step 1 · Read the bill of the case

**Ask first:** which product do you expect at the top?

**See,** on Thursday evening: `SQL` $7.53 (95%), `DLT` $0.36, `AI_FUNCTIONS` $0.01. Friday's numbers are higher, because
Thursday's lines arrive in the night. Then the next table: 108 minutes of warehouse paid, about 2 minutes of queries.
The last cell says why: the auto stop is 10 minutes.

**Say:** this warehouse is shared, so the line has everybody's queries in it. And it is the list price, not the invoice.

### Step 2 · Look for our job

**See:** four or more runs with success, and **0 lines** with the id of the job. Then the lines with the id of the pipeline: `DLT`, and
`AI_FUNCTIONS` for the PDF. The column `tags` is 0: no line has the name of our project.

**Ask:** where is the nightly load?

### Step 3 · The same load, in two modes

**See:** fast waited 22 seconds for compute, standard waited 105. The work took 80 and 71 seconds.
The columns `dbu` and `usd` fill when the bill has the two runs. They ran on Thursday at 17:47 and 17:51.

If the columns are still empty, say so: the bill is always some hours behind. Slides 33 and 40 say it: new rows need about 12 hours.

**Say:** one run in each mode is an example, not a benchmark. **Ask:** is the difference worth the wait?

### Step 4 · Give the answer a price

| | v0 | v1 | v2 (Tuesday) | v2 (Wednesday) |
|---|---|---|---|---|
| cents for one answer | 5.9 | 1.4 | 1.9 | 1.9 |
| cents for one **correct** answer | 7.0 | 1.4 | 2.2 | 2.3 |

**Ask:** is v2 worth more than v1?

**If it breaks:** go back to the slide "The answer" and calculate the price together.

---

## SLIDE 49 · Block 5.4 · catch a job that hangs

**The message:** a job that hangs does not fail. One number warns, one number stops.

### Step 1 · Start a job that waits · do this on slide 46

**Browser,** tab 4, `hang_job`: press **Run now**. Go back to the deck.

On slide 49, open the run. **See:** `preparar` ended after some seconds. `esperar` was stopped, and the run says **Timed Out**.
Measured: 3 min 14 s after the click.

### Step 2 · Read the two messages

**Browser,** tab 5, the mailbox. **See:** a warning after 1 minute, and the failure after 3 minutes. Open the link in the
message: the first three steps are in the description of the job.

### Step 3 · Repair the run

**Browser,** the run: press **Repair run**. Change the parameter `segundos` from `300` to `5`, then confirm.

**See:** success after about 20 seconds. `preparar` did not run again.

The same in the terminal, if the page is slow. Copy the run id from the address of the run:

```bash
databricks api post /api/2.2/jobs/runs/repair --profile development \
  --json '{"run_id": RUN_ID, "rerun_all_failed_tasks": true, "job_parameters": {"segundos": "5"}}'
```

### Step 4 · Create the next project

**Terminal,** in the folder `demo/day5`:

```bash
databricks bundle init ./padrao --profile development
```

| Question | Type |
|---|---|
| Project name | `Folha Mensal`, and the template refuses it: `Use small letters, numbers and _` |
| Project name | `folha_mensal` |
| Who gets the call | `folha@example.com` |
| Send a warning after (seconds) | Enter, for 600 |
| Stop the run after (seconds) | Enter, for 1800 |

```bash
cat folha_mensal/resources/job.yml
```

**See:** the two limits, the owner, the three first steps and the tag `project` are in the file. Nobody had to remember them.

After the demo: `rm -r folha_mensal`.

**If it breaks:** go back to the slide "Notice" and read the time line together.

---

## After class · today

The schedule of the night load starts again at 17:00 today and ends at midnight. Remove the small bundle and the monitor:

```bash
cd ~/GitHub/trn-funcef-adv/demo/day5/operacao
databricks bundle destroy -t prod --profile development
databricks data-quality delete-monitor schema 94d667dd-1e77-4877-80eb-87b1bd32c8d6 --profile development
```

Everything else is in [Remove it after the course](#remove-it-after-the-course).

---

# Reference

Nothing from here on is needed during the class. Every number in this file was measured on 17 Dec 2026, in the
production workspace, unless the text says that it comes from the docs.

## Questions the class may ask

- **Do the tags survive the pipeline?** Yes. We rebuilt `participante_360` with a full refresh while the policies were on.
  The two tags stayed, and the table still had the real values.
- **Why is the exception for `sp-bundle-cd` an application ID?** A policy takes a service principal by its application ID, not by its name.
- **What happens if somebody deletes the tag `pii`?** The docs say that every query under the policy fails. Drop the policies first.
- **Can I run a full refresh of the whole pipeline?** No. It stops before it touches any data: `documentos_parsed` has
  `pipelines.reset.allowed=false`, because the function that reads the PDF costs money. The comparison of step 3 uses a list of 17 tables.
- **Standard mode waited 105 seconds. The docs say 4 to 6 minutes.** It depends on the compute that is free. This was one run.
- **Why not `system.billing.cost`?** It is in Beta. An account admin turns on "Cost System Table" in the account console.
- **Why is `retencao_diario` without limits?** `resources/job.yml` has no timeout and no rule yet. Slide 44 is the next pull request.

## What exists

| What | Where | State at 09:00 |
|---|---|---|
| Notebooks `00_reset`, `01_protect`, `02_watch`, `03_pay` | `demo/day5`, and the folder `funcef-adv-demo/demo/day5` in the workspace | run end to end on Thursday |
| The case, deployed by `sp-bundle-cd` | job `retencao_diario`, pipeline `retencao_medalhao` | deployed, 5 runs with success and 1 cancelled (the full refresh that the pipeline refuses) |
| Bundle `operacao` | `demo/day5/operacao` · jobs `prepara_noite`, `carga_contribuicao`, `hang_job`, volume `carga_noite` | the small load ran every 15 minutes until 06:45 |
| Monitor | schema `_silver.retencao` | on since Thursday 17:40 |
| Two identities | group `retencao_analistas` (you), service principal `colega-sem-acesso` (its secret expires on 20 Dec) | created |
| The template | `demo/day5/padrao` | asks four questions, writes three files, the new project passes `validate` |
| The preflight | `demo/day5/preflight.py` | changes nothing |

Import the notebooks again after an edit, from the folder `demo/day5`:

```bash
ME=$(databricks current-user me --profile development -o json | python3 -c 'import sys,json; print(json.load(sys.stdin)["userName"])')
for n in 00_reset 01_protect 02_watch 03_pay; do
  databricks workspace import "/Workspace/Users/$ME/funcef-adv-demo/demo/day5/$n" \
    --file $n.py --format SOURCE --language PYTHON --overwrite --profile development
done
```

## What is not ready

1. **Impact analysis** (slide 27, optional part) is a Beta that an **account admin** turns on, in the account console, page Previews. Not tested.
2. **Genie ZeroOps** (slide 46) is a Beta that a workspace admin turns on. Not tested.
3. **The text of the two e-mails** of `hang_job` was not read. They went to your mailbox on Thursday, at about 18:03 and 18:05. Look at them before class.
4. **The click paths** of the pages (monitor, repair, data quality) come from the docs. The same actions were run by API.
5. **Funcef's own bill** is closed: the user of the training workspace has no right on `system.billing`. That is why this day runs in the other workspace.

## Remove it after the course

In this order. The policies go before the tag.

1. Run `00_reset`: it drops the policies `mask_cpf` and `mask_saldo`, and takes the tags off the two columns.
2. The bundle `operacao` and the monitor, with the commands of "After class · today".
3. The objects that no bundle owns, in the SQL editor. Do it before step 4, so the schemas are empty:

```sql
DROP FUNCTION _gold.retencao.mask_cpf;
DROP FUNCTION _gold.retencao.mask_saldo;
DROP FUNCTION _gold.retencao.perfil_participante;
DROP TABLE _gold.retencao.scoreboard;
DROP TABLE _gold.retencao.contribuicao_diaria_resumo;
DROP TABLE _silver.retencao.contribuicao_diaria;
```

4. The bundle of the case, in Thursday's tab PIPELINE: `databricks bundle destroy -t prod --auto-approve`.
5. The account objects, and the stored secret:

```bash
databricks api delete /api/2.1/tag-policies/pii                        --profile development
databricks api delete /api/2.0/account/scim/v2/Groups/150129830572798 --profile development
databricks api delete /api/2.0/account/scim/v2/ServicePrincipals/148874592263912 --profile development
databricks secrets delete-scope retencao-dia5                           --profile development
```

6. The folder `funcef-adv-demo/demo/day5` in the workspace, then Thursday's list in `demo/day4/RUNBOOK.md`
   (`sp-bundle-cd`, the four catalogs, the storage account). The grants go away with the schemas, and the right
   on the warehouse goes away with the service principal.
