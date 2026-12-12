import unittest
from s09.contracts import (ContractError, make_command_topic, make_state_topic,
                           make_telemetry_topic, normalise_telemetry, normalise_telemetry_batch, validate_command)

VALID = {
    "event_id": "s09-trace-01", "run_id": "run-test-01", "device_id": "TANK-01",
    "tank_id": "TANK-01", "timestamp": "2026-12-10T03:00:00Z",
    "sensor_field": "tank_level", "value": 900, "unit": "L",
}

class S09ContractTests(unittest.TestCase):
    def test_valid_fixture_style_message_keeps_text_event_id(self):
        event = normalise_telemetry(VALID, "run-test-01")
        self.assertEqual(event["event_id"], "s09-trace-01")
        self.assertEqual(event["metric"], "tank_level")
        self.assertEqual(event["numeric_value"], 900.0)
        self.assertEqual(event["unit"], "L")

    def test_missing_required_numeric_value_is_rejected(self):
        payload = dict(VALID)
        del payload["value"]
        with self.assertRaisesRegex(ContractError, "value"):
            normalise_telemetry(payload, "run-test-01")

    def test_invalid_numeric_string_is_rejected(self):
        payload = dict(VALID, value="bad")
        with self.assertRaisesRegex(ContractError, "finite JSON number"):
            normalise_telemetry(payload, "run-test-01")

    def test_wrong_unit_is_rejected(self):
        payload = dict(VALID, unit="gallons")
        with self.assertRaises(ContractError):
            normalise_telemetry(payload, "run-test-01")

    def test_naive_timestamp_is_rejected(self):
        payload = dict(VALID, timestamp="2026-12-10T03:00:00")
        with self.assertRaisesRegex(ContractError, "UTC offset"):
            normalise_telemetry(payload, "run-test-01")

    def test_wrong_run_id_is_rejected(self):
        with self.assertRaisesRegex(ContractError, "does not match"):
            normalise_telemetry(VALID, "another-run")

    def test_only_registered_synthetic_tank_is_accepted(self):
        with self.assertRaisesRegex(ContractError, "TANK-01"):
            normalise_telemetry(dict(VALID, tank_id="REAL-TANK"), "run-test-01")


    def test_compound_c09_fixture_keeps_one_source_event_id_for_two_metrics(self):
        payload = {"event_id": "s09-rule-09", "run_id": "run-test-01",
                   "device_id": "TANK-01", "tank_id": "TANK-01",
                   "timestamp": "2026-12-10T03:00:00Z",
                   "pressure_kpa": 310, "tank_level_l": 900}
        events = normalise_telemetry_batch(payload, "run-test-01")
        self.assertEqual(len(events), 2)
        self.assertEqual({event["metric"] for event in events}, {"pressure", "tank_level"})
        self.assertEqual({event["event_id"] for event in events}, {"s09-rule-09"})
        self.assertEqual(events[0]["raw_event"], payload)
        self.assertEqual(events[1]["raw_event"], payload)

    def test_topic_names_follow_s09_contract(self):
        self.assertEqual(make_telemetry_topic("TANK-01", "run-test-01"),
                         "128-354/s09/run-test-01/telemetry/TANK-01")
        self.assertEqual(make_command_topic("TANK-01", "run-test-01"),
                         "128-354/s09/run-test-01/command/TANK-01")
        self.assertEqual(make_state_topic("TANK-01", "run-test-01"),
                         "128-354/s09/run-test-01/state/TANK-01")

    def test_command_requires_command_id_and_valid_run(self):
        command = {"command_id":"cmd-1", "run_id":"run-test-01", "device_id":"TANK-01",
                   "command":"close inlet", "timestamp":"2026-12-10T03:00:00Z"}
        self.assertEqual(validate_command(command, "run-test-01")["actuator_id"], "INLET-01")
        with self.assertRaises(ContractError):
            validate_command(dict(command, command="unsupported"), "run-test-01")

if __name__ == "__main__":
    unittest.main()
