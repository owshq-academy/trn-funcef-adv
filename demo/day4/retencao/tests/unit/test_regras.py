from retencao.regras import taxa_resgate

ROWS = [(1, "PDV", "resgate"), (2, "PDV", "bpd"),
        (3, "PDV", None), (4, "PDV", None)]   # two still pending


def test_pending_people_are_not_counted(spark):
    df = spark.createDataFrame(ROWS,
        "id_participante int, motivo string, opcao string")
    assert taxa_resgate(df).first()["taxa_resgate"] == 50.0
