import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SQL=(ROOT/'database'/'s09.sql').read_text(encoding='utf-8')

class S09SchemaContractTests(unittest.TestCase):
    def test_required_tables_exist(self):
        for table in ('s09_tanks','s09_raw_events','s09_telemetry','s09_ingestion_trace','s09_transactions','s09_discrepancies','s09_commands','s09_fault_injections'):
            with self.subTest(table=table): self.assertIn(f'CREATE TABLE IF NOT EXISTS {table}',SQL)

    def test_event_ids_are_text_and_fixture_compatible(self):
        self.assertIn('event_id TEXT NOT NULL',SQL)
        self.assertNotIn('event_id UUID',SQL)

    def test_source_trace_and_inlet_status_are_persisted(self):
        self.assertIn('event_id TEXT',SQL)
        self.assertIn('inlet_closed BOOLEAN',SQL)
        self.assertIn('status TEXT',SQL)

    def test_run_scoping_and_duplicate_guards_exist(self):
        self.assertIn('PRIMARY KEY (run_id, event_id, metric)',SQL)
        self.assertIn('PRIMARY KEY (run_id, transaction_id)',SQL)

if __name__ == '__main__': unittest.main()
