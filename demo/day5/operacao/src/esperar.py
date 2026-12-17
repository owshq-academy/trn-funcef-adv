# Databricks notebook source
import time

dbutils.widgets.text("segundos", "300")
segundos = int(dbutils.widgets.get("segundos"))

print(f"Waiting for {segundos} seconds. Nothing fails here, it is only slow.")
time.sleep(segundos)
print("Done.")
