"""Device simulator callback tests; require paho-mqtt from s09/requirements.txt."""
import json
import unittest
try:
    from s09.simulator import TankSimulator
    IMPORT_ERROR = None
except Exception as exc:
    TankSimulator = None
    IMPORT_ERROR = exc

class FakeClient:
    def __init__(self): self.published=[]; self.subscriptions=[]
    def subscribe(self, topic, qos=0): self.subscriptions.append((topic,qos))
    def publish(self, topic, payload, qos=0, retain=False): self.published.append((topic,json.loads(payload),qos,retain))
class FakeMessage:
    def __init__(self, topic, payload): self.topic=topic; self.payload=json.dumps(payload).encode()

@unittest.skipIf(TankSimulator is None, f"Install s09/requirements.txt to run simulator tests: {IMPORT_ERROR}")
class S09SimulatorTests(unittest.TestCase):
    def setUp(self):
        self.client=FakeClient()
        self.sim=TankSimulator(run_id="run-test-01",client=self.client)
    def test_close_inlet_reports_correlated_state_and_clamps_later_level(self):
        command={"run_id":"run-test-01","command_id":"cmd-01","device_id":"INLET-01",
                 "command":"close inlet","timestamp":"2026-12-10T03:00:00Z"}
        self.sim.on_message(None,None,FakeMessage("128-354/s09/run-test-01/command/INLET-01",command))
        topic, report, qos, retained=self.client.published[-1]
        self.assertTrue(topic.endswith("/state/INLET-01"))
        self.assertEqual(report["command_id"],"cmd-01")
        self.assertEqual(report["reported_state"],"closed")
        later={"event_id":"s09-level-attempt","run_id":"run-test-01","device_id":"TANK-01",
               "sensor_field":"tank_level","value":950,"unit":"L"}
        self.sim.on_message(None,None,FakeMessage("128-354/s09/run-test-01/telemetry/TANK-01",later))
        self.assertEqual(self.sim.readings["tank_level"],850.0)
        corrected=[item for item in self.client.published if item[1].get("event_id")=="s09-level-attempt-clamped"]
        self.assertTrue(corrected)
        self.assertEqual(corrected[0][1]["value"],850.0)
    def test_c09_compound_input_updates_both_process_values(self):
        payload={"event_id":"s09-rule-09","run_id":"run-test-01","device_id":"TANK-01",
                 "tank_level_l":900,"pressure_kpa":310}
        self.sim.on_message(None,None,FakeMessage("128-354/s09/run-test-01/telemetry/TANK-01",payload))
        self.assertEqual(self.sim.readings["tank_level"],900.0)
        self.assertEqual(self.sim.readings["pressure"],310.0)

if __name__ == "__main__": unittest.main()
