# GOLD, in Python: the withdrawal rate by exit reason.
# The rule lives in retencao/regras.py, a plain function with a unit test (tests/unit). This file only names the table.
from pyspark import pipelines as dp

from retencao.regras import taxa_resgate

SILVER = spark.conf.get("silver")
GOLD = spark.conf.get("gold")


@dp.materialized_view(
    name=f"{GOLD}.taxa_resgate_motivo",
    comment="Gold. Share of options that were resgate, by exit reason, in percent. Synthetic data.")
def taxa_resgate_motivo():
    return taxa_resgate(spark.read.table(f"{SILVER}.desligamento"))
