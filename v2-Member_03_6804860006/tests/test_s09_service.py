import unittest
from s09.service import S09Service

class FakeRepo:
    def __init__(self):
        self.rows=[]; self.commands={}; self.disc=[]
    def list_tanks(self): return [{"tank_id":"TANK-01"}]
    def latest_telemetry(self, run_id, tank_id): return [{"run_id":run_id,"tank_id":tank_id}]
    def balance(self, run_id, tank_id): return {"current_balance_l":550,"opening_volume_l":500,"receipts_l":100,"dispatches_l":50}
    def transactions(self, run_id, tank_id=None): return [x for x in self.rows if tank_id is None or x["tank_id"]==tank_id]
    def add_transaction(self, run_id, transaction_id, event_id, tank_id, kind, volume_l, raw_payload=None):
        if any(x["transaction_id"]==transaction_id for x in self.rows): return None
        row={"run_id":run_id,"transaction_id":transaction_id,"event_id":event_id,"tank_id":tank_id,"kind":kind,"volume_l":volume_l,"status":"registered"}
        self.rows.append(row); return row
    def add_discrepancy(self, run_id, transaction_id, event_id, registered, metered, threshold, raw_payload=None):
        row={"run_id":run_id,"transaction_id":transaction_id,"event_id":event_id,"registered_volume_l":registered,"metered_volume_l":metered,"threshold_l":threshold,"difference_l":abs(registered-metered),"alert":abs(registered-metered)>threshold}
        self.disc.append(row); return row
    def create_command(self, run_id, command_id, device_id, actuator_id, command):
        self.commands[command_id]={"run_id":run_id,"command_id":command_id,"device_id":device_id,"actuator_id":actuator_id,"command":command,"state":"accepted"}
    def mark_command_failed(self, run_id, command_id): self.commands[command_id]["state"]="publication_failed"
    def get_command(self, run_id, command_id): return self.commands.get(command_id)
    def confirm_command(self, report):
        row=self.commands.get(report["command_id"])
        from s09.contracts import ACTUATOR_BY_COMMAND
        if row and row["device_id"]==report["device_id"] and row["run_id"]==report["run_id"]:
            actuator_id, expected_state = ACTUATOR_BY_COMMAND[row["command"]]
            if report.get("actuator_id") != actuator_id or report.get("reported_state") != expected_state:
                return None
            row.update(state="confirmed",reported_state=report["reported_state"],simulated_effect=report.get("simulated_effect")); return row
        return None

class FakeMqtt:
    def __init__(self, available=True): self.available=available; self.published=[]
    def publish_command(self, **kwargs): self.published.append(kwargs); return self.available

class S09ServiceTests(unittest.TestCase):
    def setUp(self):
        self.repo=FakeRepo(); self.mqtt=FakeMqtt(); self.service=S09Service(self.repo,self.mqtt,"run-unit-01")

    def test_receipt_keeps_source_event_id(self):
        row=self.service.add_transaction({"transaction_id":"TX-RECEIPT-01","tank_id":"TANK-01","volume_l":100,"event_id":"s09-rule-05"},"receipt")
        self.assertEqual(row["event_id"],"s09-rule-05"); self.assertEqual(row["volume_l"],100)

    def test_duplicate_transaction_id_is_conflict(self):
        body={"transaction_id":"TX-1","tank_id":"TANK-01","volume_l":10}
        self.service.add_transaction(body,"receipt")
        with self.assertRaises(FileExistsError): self.service.add_transaction(body,"receipt")

    def test_invalid_transaction_volume_is_rejected(self):
        with self.assertRaises(ValueError): self.service.add_transaction({"transaction_id":"TX-2","tank_id":"TANK-01","volume_l":0},"receipt")

    def test_discrepancy_calculation_creates_10_l_alert(self):
        self.service.add_transaction({"transaction_id":"TX-01","tank_id":"TANK-01","volume_l":100},"dispatch")
        row=self.service.create_discrepancy({"transaction_id":"TX-01","registered_volume_l":100,"metered_volume_l":90,"threshold_l":5,"event_id":"s09-rule-08"})
        self.assertEqual(row["difference_l"],10); self.assertTrue(row["alert"])

    def test_command_acceptance_and_state_confirmation_are_separate(self):
        accepted=self.service.command("INLET-01",{"command":"close inlet"})
        command_id=accepted["command_id"]
        self.assertEqual(accepted["state"],"accepted")
        self.assertEqual(self.repo.get_command("run-unit-01",command_id)["state"],"accepted")
        confirmed=self.service.receive_state({"run_id":"run-unit-01","command_id":command_id,"device_id":"INLET-01","actuator_id":"INLET-01","reported_state":"closed","simulated_effect":"tank level cannot increase"})
        self.assertEqual(confirmed["state"],"confirmed")

    def test_mismatched_state_device_does_not_confirm_command(self):
        accepted=self.service.command("INLET-01",{"command":"close inlet"})
        result=self.service.receive_state({"run_id":"run-unit-01","command_id":accepted["command_id"],"device_id":"OTHER","actuator_id":"INLET-01","reported_state":"closed"})
        self.assertIsNone(result)

    def test_wrong_actuator_or_reported_state_does_not_confirm_command(self):
        accepted=self.service.command("INLET-01",{"command":"close inlet"})
        report={"run_id":"run-unit-01","command_id":accepted["command_id"],"device_id":"INLET-01","actuator_id":"COOL-01","reported_state":"on"}
        self.assertIsNone(self.service.receive_state(report))
        self.assertEqual(self.repo.get_command("run-unit-01", accepted["command_id"])["state"], "accepted")

    def test_publish_failure_is_not_reported_as_confirmed(self):
        self.service.mqtt.available=False
        with self.assertRaises(ConnectionError): self.service.command("INLET-01",{"command":"close inlet"})
        self.assertEqual(next(iter(self.repo.commands.values()))["state"],"publication_failed")

if __name__ == "__main__":
    unittest.main()
