import pytest

from ingestion.client import MockOBTClient
from ingestion.loader import load
from qa.runner import run_checks
from scripts.demo import EXPECTED_WARNINGS, verify
from warehouse.engine import transform


def scalar(con, sql):
    return con.execute(sql).fetchone()[0]


@pytest.mark.parametrize("scenario", ["healthy", "stale"])
def test_qa_behaves_as_expected(scenarios, scenario):
    info = scenarios[scenario]
    assert verify(scenario, info["manifest"], info["reloaded"],
                  list(info["results"].values())) == []


@pytest.mark.parametrize(("check", "key"), EXPECTED_WARNINGS.items())
def test_injected_anomalies_are_counted_exactly(scenarios, check, key):
    info = scenarios["healthy"]
    assert info["manifest"][key] > 0
    assert info["results"][check].violations == info["manifest"][key]


def test_stale_load_fails_only_freshness(scenarios):
    failed = [n for n, r in scenarios["stale"]["results"].items() if r.status == "FAIL"]
    assert failed == ["freshness_booking_items"]


def test_incremental_load_picks_only_new_rows(healthy):
    con, info = healthy
    client = MockOBTClient(info["raw"])
    cutoff = scalar(con, "SELECT MAX(ingested_at) FROM bronze_travel.raw_booking_items")
    con.execute("DELETE FROM bronze_travel.raw_booking_items WHERE ingested_at = ?", [cutoff])
    missing = sum(r["ingested_at"] == cutoff for r in client.fetch("booking_items", None))
    assert load(con, client)["booking_items"] == missing > 0


def test_transform_is_idempotent(healthy):
    con, _ = healthy
    sql = "SELECT COUNT(*), SUM(paid_amount) FROM silver_travel.fact_booking_items"
    before = con.execute(sql).fetchone()
    transform(con)
    assert con.execute(sql).fetchone() == before


def test_latest_version_wins_on_dedup(healthy):
    con, _ = healthy
    item = scalar(con, "SELECT MIN(booking_item_id) FROM silver_travel.fact_booking_items")
    con.execute("""
        INSERT INTO bronze_travel.raw_booking_items
        SELECT * REPLACE ('CANCELLED' AS status, '2099-01-01T00:00:00Z' AS source_updated_at)
        FROM bronze_travel.raw_booking_items WHERE booking_item_id = ? LIMIT 1""", [item])
    transform(con)
    rows = con.execute(
        "SELECT status FROM silver_travel.fact_booking_items WHERE booking_item_id = ?",
        [item]).fetchall()
    assert rows == [("CANCELLED",)]


@pytest.mark.parametrize(("column", "value", "reason"), [
    ("paid_amount", "abc", "unparseable_amount"),
    ("travel_date", "31/12/2025", "unparseable_date"),
    ("service_type", "BOAT", "unknown_service_type"),
    ("status", None, "unknown_status"),
    ("traveler_id", "TRV-9999", "unknown_traveler"),
    ("is_out_of_policy", "talvez", "invalid_policy_flag"),
])
def test_bad_values_go_to_quarantine(healthy, column, value, reason):
    con, _ = healthy
    item = scalar(con, "SELECT MIN(booking_item_id) FROM silver_travel.fact_booking_items")
    con.execute(
        f"UPDATE bronze_travel.raw_booking_items SET {column} = ? WHERE booking_item_id = ?",
        [value, item])
    transform(con)
    assert scalar(con, "SELECT rejection_reason FROM silver_travel.booking_items_rejected "
                       f"WHERE booking_item_id = '{item}'") == reason


@pytest.mark.parametrize(("text", "category"), [
    ("Compra fora da antecedência mínima", "advance_booking"),
    ("LATE BOOKING", "advance_booking"),
    ("Diária acima do teto da política", "rate_cap_exceeded"),
    ("Fornecedor não preferencial", "non_preferred_supplier"),
    ("Business class not allowed", "cabin_class"),
    ("autorizado pelo gestor", "unclassified"),
    (None, "unclassified"),
])
def test_policy_text_normalization(healthy, text, category):
    con, _ = healthy
    item = scalar(con, "SELECT MIN(booking_item_id) FROM silver_travel.fact_booking_items")
    con.execute("UPDATE bronze_travel.raw_booking_items SET is_out_of_policy = 'true', "
                "policy_violation_reason = ? WHERE booking_item_id = ?", [text, item])
    transform(con)
    assert scalar(con, "SELECT policy_violation_category FROM silver_travel.fact_booking_items "
                       f"WHERE booking_item_id = '{item}'") == category


def test_naive_join_causes_fanout_and_mart_does_not(healthy):
    """Estudo de caso: juntar respostas direto aos itens multiplica o NPS."""
    con, _ = healthy
    naive = scalar(con, """
        SELECT COUNT(*) FROM silver_travel.fact_nps n
        JOIN silver_travel.fact_booking_items f USING (booking_id)""")
    answered = scalar(con, """
        SELECT COUNT(*) FROM silver_travel.fact_nps
        WHERE booking_id IN (SELECT booking_id FROM silver_travel.fact_booking_items)""")
    mart = scalar(con, "SELECT SUM(responses) FROM gold_analytics.mart_traveler_nps")
    assert naive > answered == mart


@pytest.mark.parametrize(("table", "expected_failures"), [
    ("silver_travel.fact_booking_items", {
        "silver_unique_items", "reconciliation_bronze_silver",
        "reconciliation_savings_amount", "reconciliation_compliance_items"}),
    ("silver_travel.fact_nps", {"silver_unique_nps", "reconciliation_nps_responses"}),
    ("gold_analytics.mart_savings_overview", {
        "gold_grain_unique", "reconciliation_savings_amount"}),
])
def test_qa_catches_duplicated_rows(healthy, table, expected_failures):
    con, info = healthy
    con.execute(f"INSERT INTO {table} SELECT * FROM {table}")
    results = run_checks(con, info["as_of"], persist=False)
    assert {r.check_name for r in results if r.status == "FAIL"} == expected_failures


def test_history_is_appended(healthy):
    con, info = healthy
    count = "SELECT COUNT(DISTINCT run_id) FROM silver_travel.qa_check_history"
    before = scalar(con, count)
    run_checks(con, info["as_of"])
    assert scalar(con, count) == before + 1


@pytest.mark.parametrize(("table", "column"), [
    ("mart_savings_overview", "travel_month"),
    ("mart_policy_compliance", "travel_month"),
    ("mart_traveler_nps", "response_month"),
])
def test_gold_month_columns_are_dates(healthy, table, column):
    con, _ = healthy
    assert scalar(con, f"SELECT typeof({column}) FROM gold_analytics.{table} LIMIT 1") == "DATE"
