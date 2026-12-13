"""API-level tests; require the dependencies in s09/requirements.txt."""
import os
import unittest
from unittest.mock import patch

try:
    from fastapi.testclient import TestClient
    import psycopg
    from s09.api import create_app
    API_IMPORT_ERROR = None
except Exception as exc:  # allow the local contract-only suite before app deps are installed
    TestClient = None
    create_app = None
    psycopg = None
    API_IMPORT_ERROR = exc


class FakeRepo:
    def __init__(self):
        self.rows = []
        self.discrepancy_rows = []
        self.commands = {}
        self.read_failure = False

    def ensure_schema(self): pass
    def list_tanks(self):
        if self.read_failure:
            raise psycopg.OperationalError("private database connection detail")
        return [{"tank_id": "TANK-01", "opening_volume_l": 500, "capacity_l": 1000}]
    def latest_telemetry(self, run_id, tank_id):
        return [{"run_id": run_id, "event_id": "s09-trace-01", "tank_id": tank_id,
                 "metric": "tank_level", "numeric_value": 900, "unit": "L",
                 "status": "inlet_closed", "inlet_closed": True}]
    def balance(self, run_id, tank_id):
        return {"current_balance_l": 550, "opening_volume_l": 500,
                "receipts_l": 100, "dispatches_l": 50}
    def transactions(self, run_id, tank_id=None):
        return [r for r in self.rows if tank_id is None or r["tank_id"] == tank_id]
    def add_transaction(self, run_id, transaction_id, event_id, tank_id, kind, volume_l, raw_payload=None):
        if any(r["transaction_id"] == transaction_id for r in self.rows):
            return None
        row = {"run_id": run_id, "transaction_id": transaction_id, "event_id": event_id,
               "tank_id": tank_id, "kind": kind, "volume_l": volume_l, "status": "registered"}
        self.rows.append(row)
        return row
    def add_discrepancy(self, run_id, transaction_id, event_id, registered, metered, threshold, raw_payload=None):
        diff = abs(registered - metered)
        row = {"run_id": run_id, "transaction_id": transaction_id, "event_id": event_id,
               "registered_volume_l": registered, "metered_volume_l": metered,
               "threshold_l": threshold, "difference_l": diff, "alert": diff > threshold}
        self.discrepancy_rows.append(row)
        return row
    def discrepancies(self, run_id): return self.discrepancy_rows
    def create_command(self, run_id, command_id, device_id, actuator_id, command):
        row = {"run_id": run_id, "command_id": command_id, "device_id": device_id,
               "actuator_id": actuator_id, "command": command, "state": "accepted"}
        self.commands[command_id] = row
        return row
    def mark_command_failed(self, run_id, command_id):
        self.commands[command_id]["state"] = "publication_failed"
    def get_command(self, run_id, command_id): return self.commands.get(command_id)
    def inject_typed_write_failure(self, run_id, event_id): return None
    def raw_event(self, run_id, event_id): return None
    def event_telemetry(self, run_id, event_id): return []
    def event_trace(self, run_id, event_id): return []
    def event_movements(self, run_id, event_id): return {"transactions": [], "discrepancies": []}
    def reset_run(self, run_id): self.reset_id = run_id


class FakeMqtt:
    def __init__(self): self.sent = []
    def publish_command(self, **kwargs): self.sent.append(kwargs); return True


@unittest.skipIf(create_app is None, f"Install s09/requirements.txt to run API tests: {API_IMPORT_ERROR}")
class S09ApiTests(unittest.TestCase):
    def setUp(self):
        self.repo = FakeRepo()
        self.mqtt = FakeMqtt()
        self.env = patch.dict(os.environ, {
            "S09_OPERATOR_TOKEN": "test-operator-token",
            "S09_VIEWER_TOKEN": "test-viewer-token",
            "S09_ENABLE_FAULT_INJECTION": "false",
        })
        self.env.start()
        self.client_context = TestClient(create_app(repository=self.repo, mqtt_transport=self.mqtt))
        self.client = self.client_context.__enter__()

    def tearDown(self):
        self.client_context.__exit__(None, None, None)
        self.env.stop()

    def test_health_and_read_routes(self):
        self.assertEqual(self.client.get("/api/health").status_code, 200)
        self.assertEqual(self.client.get("/api/tanks").json()["items"][0]["tank_id"], "TANK-01")
        self.assertEqual(self.client.get("/api/tanks/TANK-01/telemetry").json()["items"][0]["event_id"], "s09-trace-01")
        self.assertEqual(self.client.get("/api/tanks/TANK-01/balance").json()["current_balance_l"], 550)

    def test_operator_authorisation_for_receipt(self):
        body = {"transaction_id": "TX-RECEIPT-01", "tank_id": "TANK-01", "volume_l": 100}
        self.assertEqual(self.client.post("/api/transactions/receipts", json=body).status_code, 401)
        viewer = self.client.post("/api/transactions/receipts", json=body,
                                  headers={"Authorization": "Bearer test-viewer-token"})
        self.assertEqual(viewer.status_code, 403)
        self.assertEqual(self.repo.rows, [])
        operator = self.client.post("/api/transactions/receipts", json=body,
                                    headers={"Authorization": "Bearer test-operator-token"})
        self.assertEqual(operator.status_code, 201)
        self.assertEqual(operator.json()["kind"], "receipt")

    def test_operator_only_discrepancy_and_command_writes(self):
        headers = {"Authorization": "Bearer test-operator-token"}
        dispatch = self.client.post("/api/transactions/dispatches", json={
            "transaction_id": "TX-01", "tank_id": "TANK-01", "volume_l": 100,
        }, headers=headers)
        self.assertEqual(dispatch.status_code, 201)
        compare_body = {
            "transaction_id": "TX-01", "registered_volume_l": 100,
            "metered_volume_l": 90, "threshold_l": 5,
        }
        viewer_headers = {"Authorization": "Bearer test-viewer-token"}
        denied_compare = self.client.post("/api/discrepancies/compare", json=compare_body,
                                          headers=viewer_headers)
        denied_command = self.client.post("/api/devices/INLET-01/commands",
                                          json={"command": "close inlet"},
                                          headers=viewer_headers)
        self.assertEqual(denied_compare.status_code, 403)
        self.assertEqual(denied_command.status_code, 403)
        self.assertEqual(self.repo.discrepancy_rows, [])
        self.assertEqual(self.mqtt.sent, [])
        self.assertEqual(self.repo.commands, {})

        alert = self.client.post("/api/discrepancies/compare", json=compare_body,
                                 headers=headers)
        boundary = self.client.post("/api/discrepancies/compare", json={
            **compare_body, "metered_volume_l": 95,
        }, headers=headers)
        self.assertEqual(alert.status_code, 201)
        self.assertEqual(alert.json()["difference_l"], 10)
        self.assertTrue(alert.json()["alert"])
        self.assertEqual(boundary.status_code, 201)
        self.assertEqual(boundary.json()["difference_l"], 5)
        self.assertFalse(boundary.json()["alert"])

    def test_dispatch_rejects_invalid_volume_without_persisting(self):
        response = self.client.post("/api/transactions/dispatches",
            json={"transaction_id": "TX-BAD", "tank_id": "TANK-01", "volume_l": 0},
            headers={"Authorization": "Bearer test-operator-token"})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.repo.rows, [])

    def test_command_returns_accepted_and_is_not_yet_confirmed(self):
        response = self.client.post("/api/devices/INLET-01/commands", json={"command": "close inlet"},
                                    headers={"Authorization": "Bearer test-operator-token"})
        self.assertEqual(response.status_code, 202)
        command_id = response.json()["command_id"]
        self.assertEqual(self.repo.commands[command_id]["state"], "accepted")
        self.assertEqual(len(self.mqtt.sent), 1)

    def test_sql_read_error_is_safe_503(self):
        self.repo.read_failure = True
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 503)
        self.assertNotIn("private database", response.text)
        self.assertIn('"database_unavailable"', response.text)

    def test_browser_demo_is_operator_only_and_opt_in(self):
        headers = {"Authorization": "Bearer test-operator-token"}
        self.assertEqual(self.client.get("/api/testing/demo", headers=headers).status_code, 404)
        with patch.dict(os.environ, {"S09_ENABLE_BROWSER_DEMO": "true"}):
            self.assertEqual(self.client.get("/api/testing/demo").status_code, 401)
            self.assertEqual(self.client.get("/api/testing/demo", headers={
                "Authorization": "Bearer test-viewer-token"}).status_code, 403)
            self.assertEqual(self.client.get("/api/testing/demo", headers=headers).status_code, 200)

    def test_read_failure_is_safe_and_does_not_prevent_recovery(self):
        headers = {"Authorization": "Bearer test-operator-token"}
        with patch.dict(os.environ, {"S09_ENABLE_BROWSER_DEMO": "true"}):
            failed = self.client.get("/api/testing/read-probe/event-1?fail=true", headers=headers)
            recovered = self.client.get("/api/testing/read-probe/event-1", headers=headers)
        self.assertEqual(failed.status_code, 503)
        self.assertNotIn("Injected", failed.text)
        self.assertEqual(recovered.status_code, 200)
        self.assertEqual(recovered.json()["event_id"], "event-1")

    def test_reset_waits_for_simulator_and_scopes_database(self):
        headers = {"Authorization": "Bearer test-operator-token"}
        with patch.dict(os.environ, {"S09_ENABLE_BROWSER_DEMO": "true"}):
            with patch("s09.demo.DemoObserver.reset_simulator", side_effect=ConnectionError("offline")):
                self.assertEqual(self.client.post("/api/testing/reset", headers=headers).status_code, 503)
                self.assertFalse(hasattr(self.repo, "reset_id"))
            with patch("s09.demo.DemoObserver.reset_simulator"):
                result = self.client.post("/api/testing/reset", headers=headers)
        self.assertEqual(result.status_code, 200)
        self.assertEqual(self.repo.reset_id, result.json()["run_id"])

    def test_boundary_injection_validates_values_and_publishes_fixture(self):
        headers = {"Authorization": "Bearer test-operator-token"}
        with patch.dict(os.environ, {"S09_ENABLE_BROWSER_DEMO": "true"}):
            with patch("s09.demo.DemoObserver.publish", return_value="topic") as publish:
                good = self.client.post("/api/testing/fixtures/S09-X01", headers=headers,
                                        json={"value": 899, "event_id": "boundary-1"})
                bad = self.client.post("/api/testing/fixtures/S09-X01", headers=headers,
                                       json={"value": -1})
        self.assertEqual(good.status_code, 200)
        self.assertEqual(publish.call_count, 1)
        self.assertEqual(publish.call_args.args[0]["value"], 899)
        self.assertEqual(good.json()["event_id"], "boundary-1")
        self.assertEqual(bad.status_code, 400)


if __name__ == "__main__":
    unittest.main()
