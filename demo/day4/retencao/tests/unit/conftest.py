import pytest
from pyspark.sql import SparkSession


@pytest.fixture(scope="session")
def spark():
    """A Spark session on the laptop. No workspace and no network."""
    session = (SparkSession.builder.master("local[1]").appName("retencao-unit-tests")
               .config("spark.ui.enabled", "false").config("spark.sql.shuffle.partitions", "1").getOrCreate())
    yield session
    session.stop()
