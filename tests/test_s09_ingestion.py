import json
import unittest

from s09.contracts import make_telemetry_topic
from s09.ingestion import S09Ingestion


class FakeRepository:
    def __init__(self):
        self.saved = []
        self.traces = []
        self.result = "inserted"

    def save_telemetry_batch(self, events):
        self.saved.append(events)
        return self.result

    def record_trace(
        self, run_id, event_id, device_id, stage, outcome, error=None, safe_message=None
    ):
        self.traces.append(
            {
                "run_id": run_id,
                "event_id": event_id,
                "device_id": device_id,
                "stage": stage,
                "outcome": outcome,
                "error": error,
                "safe_message": safe_message,
            }
        )


def valid_payload(**updates):
    return {
        "event_id": "s09-ingestion-01",
        "run_id": "s09-test-01",
        "device_id": "TANK-01",
        "timestamp": "2026-12-10T03:00:00Z",
        "sensor_field": "tank_level",
        "value": 900,
        "unit": "L",
        **updates,
    }


class S09IngestionTests(unittest.TestCase):
    def setUp(self):
        self.repository = FakeRepository()
        self.ingestion = S09Ingestion(repository=self.repository, run_id="s09-test-01")
        self.topic = make_telemetry_topic("TANK-01", "s09-test-01")

    def test_valid_event_is_persisted_and_traced(self):
        result = self.ingestion.handle_message(
            self.topic, json.dumps(valid_payload()).encode("utf-8")
        )

        self.assertEqual(result, "succeeded")
        self.assertEqual(len(self.repository.saved), 1)
        self.assertEqual(self.repository.saved[0][0]["numeric_value"], 900)
        self.assertEqual(self.repository.traces[0]["outcome"], "succeeded")

    def test_invalid_numeric_event_is_rejected_before_persistence_with_safe_reason(self):
        result = self.ingestion.handle_message(
            self.topic, json.dumps(valid_payload(value="900 L")).encode("utf-8")
        )

        self.assertEqual(result, "rejected")
        self.assertEqual(self.repository.saved, [])
        trace = self.repository.traces[0]
        self.assertEqual(trace["outcome"], "rejected")
        self.assertEqual(trace["safe_message"], "value must be a finite JSON number")

    def test_mismatched_topic_is_rejected_before_persistence(self):
        result = self.ingestion.handle_message(
            make_telemetry_topic("OTHER-01", "s09-test-01"),
            json.dumps(valid_payload()).encode("utf-8"),
        )

        self.assertEqual(result, "rejected")
        self.assertEqual(self.repository.saved, [])
        self.assertEqual(
            self.repository.traces[0]["safe_message"],
            "telemetry topic does not match the payload device",
        )

    def test_duplicate_delivery_is_traced_without_rewriting(self):
        self.repository.result = "duplicate"
        result = self.ingestion.handle_message(
            self.topic, json.dumps(valid_payload()).encode("utf-8")
        )

        self.assertEqual(result, "duplicate")
        self.assertEqual(self.repository.traces[0]["outcome"], "duplicate")


if __name__ == "__main__":
    unittest.main()
