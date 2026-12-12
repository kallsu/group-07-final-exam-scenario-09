import unittest

from s09.contracts import ContractError, normalise_telemetry, normalise_telemetry_batch


def valid_payload(**updates):
    return {
        "event_id": "s09-trace-01",
        "run_id": "s09-run-01",
        "device_id": "TANK-01",
        "timestamp": "2026-12-10T03:00:00Z",
        "sensor_field": "tank_level",
        "value": 900,
        "unit": "L",
        **updates,
    }


class S09ContractTests(unittest.TestCase):
    def test_valid_fixture_preserves_text_event_id_and_utc_timestamp(self):
        event = normalise_telemetry(valid_payload(), expected_run_id="s09-run-01")
        self.assertEqual(event["event_id"], "s09-trace-01")
        self.assertEqual(event["numeric_value"], 900)
        self.assertEqual(event["observed_at"].isoformat(), "2026-12-10T03:00:00+00:00")

    def test_missing_invalid_and_non_finite_values_are_rejected(self):
        for value in ("bad", "not-a-number", None, True, float("nan"), float("inf"), 10**4000):
            with self.subTest(value=repr(value)[:20]):
                with self.assertRaises(ContractError):
                    normalise_telemetry(valid_payload(value=value))

    def test_invalid_units_and_run_scope_are_rejected(self):
        with self.assertRaises(ContractError):
            normalise_telemetry(valid_payload(unit="kPa"))
        with self.assertRaises(ContractError):
            normalise_telemetry(valid_payload(), expected_run_id="another-run")

    def test_compound_fixture_retains_one_source_id_for_both_metrics(self):
        rows = normalise_telemetry_batch(
            {
                "event_id": "s09-rule-09",
                "run_id": "s09-run-01",
                "device_id": "TANK-01",
                "timestamp": "2026-12-10T03:00:00Z",
                "pressure_kpa": 310,
                "tank_level_l": 900,
            },
            expected_run_id="s09-run-01",
        )
        self.assertEqual([row["metric"] for row in rows], ["pressure", "tank_level"])
        self.assertEqual({row["event_id"] for row in rows}, {"s09-rule-09"})
        self.assertEqual(rows[0]["raw_event"], rows[1]["raw_event"])


if __name__ == "__main__":
    unittest.main()
