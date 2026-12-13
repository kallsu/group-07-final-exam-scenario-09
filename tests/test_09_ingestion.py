"""MQTT ingestion callback tests; require paho-mqtt from s09/requirements.txt."""
import json
import unittest
try:
    from s09.ingestor import S09Ingestor
    from s09.observer import make_observation
    IMPORT_ERROR = None
except Exception as exc:
    S09Ingestor = None
    make_observation = None
    IMPORT_ERROR = exc


class FakeClient: pass
class FakeMessage:
    def __init__(self, topic, payload): self.topic, self.payload = topic, payload
class FakeRepo:
    def __init__(self):
        self.events = []
        self.raw_events = []
        self.traces = []
        self.duplicate_event_ids = set()
        self.fail_typed_write_event_ids = set()
        self.typed_effect_counts = {}
    def ensure_schema(self): pass
    def record_trace(
        self, run_id, event_id, device_id, stage, outcome, error=None, safe_message=None
    ):
        self.traces.append({
            "run_id": run_id,
            "event_id": event_id,
            "device_id": device_id,
            "stage": stage,
            "outcome": outcome,
            "error": error,
            "safe_message": safe_message,
        })
    def save_telemetry(self, event):
        return self.save_telemetry_batch([event])
    def save_telemetry_batch(self, events):
        event_id = events[0]["event_id"]

        if event_id in self.duplicate_event_ids:
            return "duplicate"
        if event_id in self.fail_typed_write_event_ids:
            self.raw_events.append(events[0]["raw_event"])
            raise RuntimeError("Injected typed write failure")

        self.raw_events.append(events[0]["raw_event"])
        for event in events:
            if event["metric"] == "tank_level" and event["numeric_value"] >= 900:
                event["status"] = "inlet_closed"
            else:
                event["status"] = "normal"
        self.events.extend(events)
        self.duplicate_event_ids.add(event_id)
        for event in events:
            count_key = event["event_id"] + ":" + event["metric"]
            self.typed_effect_counts[count_key] = self.typed_effect_counts.get(count_key, 0) + 1
        return "inserted"


@unittest.skipIf(S09Ingestor is None, f"Install s09/requirements.txt to run MQTT ingestion tests: {IMPORT_ERROR}")
class S09IngestionTests(unittest.TestCase):
    def setUp(self):
        self.repo=FakeRepo()
        self.ingestor=S09Ingestor(repository=self.repo, client=FakeClient(), run_id="run-test-01")
    def payload(self):
        return {"event_id":"s09-test-01","run_id":"run-test-01","device_id":"TANK-01",
                "tank_id":"TANK-01","timestamp":"2026-12-10T03:00:00Z",
                "sensor_field":"tank_level","value":900,"unit":"L"}

    # Normal ingestion and contract validation.
    def test_valid_event_is_normalised_and_saved(self):
        p=self.payload()
        self.ingestor.on_message(None,None,FakeMessage("128-354/s09/run-test-01/telemetry/TANK-01",json.dumps(p).encode()))
        self.assertEqual(len(self.repo.events),1)
        self.assertEqual(self.repo.events[0]["event_id"],"s09-test-01")

    # S09-C21: missing value is rejected before raw or typed insertion.
    def test_missing_value_is_rejected_before_save(self):
        p=self.payload(); p.pop("value")
        self.ingestor.on_message(None,None,FakeMessage("128-354/s09/run-test-01/telemetry/TANK-01",json.dumps(p).encode()))
        self.assertEqual(self.repo.events,[])
        self.assertTrue(any(t["outcome"]=="rejected" for t in self.repo.traces))

    # S09-C09: one compound source event is stored as two typed metrics.
    def test_c09_compound_fixture_is_saved_as_two_metrics_under_one_event_id(self):
        p={"event_id":"s09-rule-09","run_id":"run-test-01","device_id":"TANK-01",
           "tank_id":"TANK-01","timestamp":"2026-12-10T03:00:00Z","pressure_kpa":310,"tank_level_l":900}
        self.ingestor.on_message(None,None,FakeMessage("128-354/s09/run-test-01/telemetry/TANK-01",json.dumps(p).encode()))
        self.assertEqual({e["metric"] for e in self.repo.events},{"pressure","tank_level"})
        self.assertEqual({e["event_id"] for e in self.repo.events},{"s09-rule-09"})

    # The telemetry topic device must match the payload device.
    def test_topic_device_mismatch_is_rejected(self):
        p=self.payload()
        self.ingestor.on_message(None,None,FakeMessage("128-354/s09/run-test-01/telemetry/OTHER",json.dumps(p).encode()))
        self.assertEqual(self.repo.events,[])

    # F-01 / S09-C23: repeated delivery is duplicate and has one effect.
    def test_same_event_id_twice_is_duplicate_and_has_one_effect(self):
        p=self.payload()
        message=FakeMessage("128-354/s09/run-test-01/telemetry/TANK-01",json.dumps(p).encode())
        self.ingestor.on_message(None,None,message)
        self.ingestor.on_message(None,None,message)
        self.assertEqual(len(self.repo.raw_events),1)
        self.assertEqual(len(self.repo.events),1)
        self.assertEqual(self.repo.typed_effect_counts["s09-test-01:tank_level"],1)
        self.assertTrue(any(t["outcome"]=="duplicate" for t in self.repo.traces))

    # F-02 / S09-C24: injected typed-write failure keeps raw, but not typed.
    def test_typed_write_failure_keeps_raw_and_rejects_typed_row(self):
        p=self.payload()
        p["event_id"]="s09-failure-01"
        self.repo.fail_typed_write_event_ids.add("s09-failure-01")
        message=FakeMessage("128-354/s09/run-test-01/telemetry/TANK-01",json.dumps(p).encode())
        self.ingestor.on_message(None,None,message)
        self.assertEqual(len(self.repo.raw_events),1)
        self.assertEqual(self.repo.events,[])
        self.assertTrue(any(t["stage"]=="persistence" and t["outcome"]=="failed" for t in self.repo.traces))

    # F-03 / S09-C25: string "bad" is rejected before raw or typed insertion.
    def test_bad_string_value_is_rejected_without_save(self):
        p=self.payload()
        p["value"]="bad"
        p["event_id"]="s09-bad-01"
        message=FakeMessage("128-354/s09/run-test-01/telemetry/TANK-01",json.dumps(p).encode())
        self.ingestor.on_message(None,None,message)
        self.assertEqual(self.repo.events,[])
        self.assertEqual(self.repo.raw_events,[])
        self.assertTrue(any(t["stage"]=="validation" and t["outcome"]=="rejected" for t in self.repo.traces))

    # F-03 / S09-C25: corrected payload uses a fresh event ID.
    def test_corrected_data_with_fresh_id_is_saved(self):
        bad=self.payload()
        bad["event_id"]="s09-bad-01"
        bad["value"]="bad"
        bad_message=FakeMessage("128-354/s09/run-test-01/telemetry/TANK-01",json.dumps(bad).encode())
        self.ingestor.on_message(None,None,bad_message)

        corrected=self.payload()
        corrected["event_id"]="s09-corrected-01"
        corrected_message=FakeMessage("128-354/s09/run-test-01/telemetry/TANK-01",json.dumps(corrected).encode())
        self.ingestor.on_message(None,None,corrected_message)
        self.assertEqual(len(self.repo.events),1)
        self.assertEqual(self.repo.events[0]["event_id"],"s09-corrected-01")

    # S09-C20: 900 L tank-level data produces inlet_closed status.
    def test_900_l_event_has_inlet_closed_status(self):
        p=self.payload()
        self.ingestor.on_message(None,None,FakeMessage("128-354/s09/run-test-01/telemetry/TANK-01",json.dumps(p).encode()))
        event=self.repo.events[0]
        self.assertEqual(event["numeric_value"],900)
        self.assertEqual(event["unit"],"L")
        self.assertEqual(event["status"],"inlet_closed")

    # F-02 / S09-C24: after restore, a fresh event ID saves normally once.
    def test_typed_write_failure_then_fresh_id_is_saved_after_restore(self):
        failed=self.payload()
        failed["event_id"]="s09-failed-restore"
        self.repo.fail_typed_write_event_ids.add("s09-failed-restore")
        failed_message=FakeMessage("128-354/s09/run-test-01/telemetry/TANK-01",json.dumps(failed).encode())
        self.ingestor.on_message(None,None,failed_message)
        self.assertEqual(len(self.repo.raw_events),1)
        self.assertEqual(self.repo.events,[])

        self.repo.fail_typed_write_event_ids.clear()
        fresh=self.payload()
        fresh["event_id"]="s09-fresh-after-restore"
        fresh_message=FakeMessage("128-354/s09/run-test-01/telemetry/TANK-01",json.dumps(fresh).encode())
        self.ingestor.on_message(None,None,fresh_message)
        self.assertEqual(len(self.repo.raw_events),2)
        self.assertEqual(len(self.repo.events),1)
        self.assertEqual(self.repo.events[0]["event_id"],"s09-fresh-after-restore")

    # Contract validation: wrong unit, wrong run ID, or malformed timestamp.
    def test_invalid_unit_wrong_run_and_timestamp_are_rejected(self):
        cases=[]

        bad_unit=self.payload(); bad_unit["unit"]="gallons"
        cases.append(bad_unit)

        wrong_run=self.payload(); wrong_run["run_id"]="another-run"
        cases.append(wrong_run)

        bad_timestamp=self.payload(); bad_timestamp["timestamp"]="2026-12-10T03:00:00"
        cases.append(bad_timestamp)

        for p in cases:
            self.ingestor.on_message(None,None,FakeMessage("128-354/s09/run-test-01/telemetry/TANK-01",json.dumps(p).encode()))
        self.assertEqual(self.repo.events,[])
        self.assertEqual(self.repo.raw_events,[])

    # Contract validation: infinite values and malformed JSON are rejected.
    def test_infinite_and_malformed_json_values_are_rejected(self):
        infinite=self.payload()
        infinite["value"]=float("inf")
        infinite_message=FakeMessage("128-354/s09/run-test-01/telemetry/TANK-01",json.dumps(infinite).encode())
        self.ingestor.on_message(None,None,infinite_message)
        malformed_message=FakeMessage("128-354/s09/run-test-01/telemetry/TANK-01",b"{bad json")
        self.ingestor.on_message(None,None,malformed_message)
        self.assertEqual(self.repo.events,[])
        self.assertEqual(self.repo.raw_events,[])

    # Observer evidence: capture each required topic class.
    def test_observer_captures_telemetry_command_and_state_topics(self):
        telemetry={"event_id":"s09-trace-01","timestamp":"2026-12-10T03:00:00Z"}
        command={"command_id":"cmd-1","timestamp":"2026-12-10T03:00:05Z"}
        state={"command_id":"cmd-1","timestamp":"2026-12-10T03:00:06Z"}

        telemetry_result=make_observation("128-354/s09/run-test-01/telemetry/TANK-01",telemetry)
        command_result=make_observation("128-354/s09/run-test-01/command/TANK-01",command)
        state_result=make_observation("128-354/s09/run-test-01/state/TANK-01",state)

        self.assertEqual(telemetry_result["event_or_command_id"],"s09-trace-01")
        self.assertEqual(command_result["event_or_command_id"],"cmd-1")
        self.assertEqual(state_result["event_or_command_id"],"cmd-1")
        self.assertEqual(len({telemetry_result["topic"],command_result["topic"],state_result["topic"]}),3)


if __name__ == "__main__": unittest.main()
