"""The rules of the retention case, as plain functions: a DataFrame in, a DataFrame out. No pipeline code here."""
from pyspark.sql import DataFrame, functions as F


def taxa_resgate(desligamento: DataFrame) -> DataFrame:
    # people with no option yet are not counted
    escolheu = desligamento.where(F.col("opcao").isNotNull())
    resgate = F.when(F.col("opcao") == "resgate", 1).otherwise(0)
    return escolheu.groupBy("motivo").agg(
        F.round(100 * F.avg(resgate), 1).alias("taxa_resgate"))
