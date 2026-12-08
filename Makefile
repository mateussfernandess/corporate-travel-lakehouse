PYTHON ?= python

.PHONY: setup demo test lint healthcheck api bigquery

setup demo test lint healthcheck api bigquery:
	$(PYTHON) tasks.py $@
