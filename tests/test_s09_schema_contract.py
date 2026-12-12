import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SQL = (ROOT / "database" / "s09.sql").read_text(encoding="utf-8")


class S09SchemaContractTests(unittest.TestCase):
    def test_s09_tables_are_additive(self):
        for table in (
            "s09_tanks",
            "s09_raw_events",
            "s09_telemetry",
            "s09_ingestion_trace",
            "s09_transactions",
            "s09_discrepancies",
            "s09_commands",
            "s09_fault_injections",
        ):
            with self.subTest(table=table):
                self.assertIn(f"CREATE TABLE IF NOT EXISTS {table}", SQL)

    def test_event_ids_are_text_and_source_ids_are_preserved(self):
        self.assertIn("event_id TEXT NOT NULL", SQL)
        self.assertNotIn("event_id UUID", SQL)
        self.assertIn("PRIMARY KEY (run_id, event_id, metric)", SQL)
        self.assertIn("FOREIGN KEY (run_id, event_id)", SQL)

    def test_metric_units_and_transaction_idempotency_are_constrained(self):
        self.assertIn("metric = 'tank_level' AND unit = 'L'", SQL)
        self.assertIn("metric = 'oil_temperature' AND unit = 'deg C'", SQL)
        self.assertIn("numeric_value NUMERIC(14,3) NOT NULL", SQL)
        self.assertIn("PRIMARY KEY (run_id, transaction_id)", SQL)
        self.assertIn("FOREIGN KEY (run_id, transaction_id)", SQL)

    def test_initial_tank_is_synthetic_and_seeded_once(self):
        self.assertIn("VALUES ('TANK-01', 500, 1000)", SQL)
        self.assertIn("ON CONFLICT (tank_id) DO NOTHING", SQL)


if __name__ == "__main__":
    unittest.main()
