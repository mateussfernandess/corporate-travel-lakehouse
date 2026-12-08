import re

import sqlglot

from data_generator.generate import generate
from scripts.bigquery_sandbox import build_script, expected_values

DATASET = generate(bookings=60)


def test_script_has_no_dml_and_parses_as_bigquery():
    script = build_script(DATASET)
    without_literals = re.sub(r"'(?:\\.|[^'\\])*'", "''", script)
    code = re.sub(r"--[^\n]*", "", without_literals)
    assert not re.search(r"\b(INSERT|UPDATE|DELETE|MERGE|TRUNCATE)\b", code, re.IGNORECASE)
    assert sqlglot.parse(script, read="bigquery")


def test_expected_values_match_manifest():
    values = expected_values(DATASET)
    manifest = DATASET["manifest"]
    assert values["bronze_items"] == manifest["bronze_item_rows"]
    assert values["silver_items"] + values["silver_rejected"] == manifest["distinct_items"]
