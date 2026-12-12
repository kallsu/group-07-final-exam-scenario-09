import unittest
from decimal import Decimal

from s09.service import S09Service


class FakeRepo:
    def __init__(self):
        self.rows = []
        self.commands = {}
        self.discrepancies_found = []
        self.opening_volume = Decimal("500")
        self.capacity = Decimal("1000")

    def list_tanks(self):
        return [{"tank_id": "TANK-01"}]

    def latest_telemetry(self, run_id, tank_id):
        return [{"run_id": run_id, "tank_id": tank_id}]

    def balance(self, run_id, tank_id):
        receipts = sum(
            (row["volume_l"] for row in self.rows if row["kind"] == "receipt"),
            Decimal("0"),
        )
        dispatches = sum(
            (row["volume_l"] for row in self.rows if row["kind"] == "dispatch"),
            Decimal("0"),
        )
        return {
            "current_balance_l": self.opening_volume + receipts - dispatches,
            "opening_volume_l": self.opening_volume,
            "receipts_l": receipts,
            "dispatches_l": dispatches,
        }

    def transactions(self, run_id, tank_id=None):
        return [
            row
            for row in self.rows
            if tank_id is None or row["tank_id"] == tank_id
        ]

    def add_transaction(
        self, run_id, transaction_id, event_id, tank_id, kind, volume_l, raw_payload=None
    ):
        if any(row["transaction_id"] == transaction_id for row in self.rows):
            raise FileExistsError("transaction_id already exists in this run")
        current = self.balance(run_id, tank_id)["current_balance_l"]
        volume = Decimal(str(volume_l))
        if kind == "dispatch" and volume > current:
            raise ValueError("dispatch volume exceeds available tank balance")
        if kind == "receipt" and current + volume > self.capacity:
            raise ValueError("receipt volume exceeds tank capacity")
        row = {
            "run_id": run_id,
            "transaction_id": transaction_id,
            "event_id": event_id,
            "tank_id": tank_id,
            "kind": kind,
            "volume_l": volume,
            "status": "registered",
        }
        self.rows.append(row)
        return row

    def add_discrepancy(
        self, run_id, transaction_id, event_id, registered, metered, threshold, raw_payload=None
    ):
        difference = abs(Decimal(str(registered)) - Decimal(str(metered)))
        row = {
            "run_id": run_id,
            "transaction_id": transaction_id,
            "event_id": event_id,
            "registered_volume_l": Decimal(str(registered)),
            "metered_volume_l": Decimal(str(metered)),
            "threshold_l": Decimal(str(threshold)),
            "difference_l": difference,
            "alert": difference > Decimal(str(threshold)),
        }
        self.discrepancies_found.append(row)
        return row

    def discrepancies(self, run_id):
        return {"items": self.discrepancies_found}

    def create_command(self, run_id, command_id, device_id, actuator_id, command):
        self.commands[command_id] = {
            "run_id": run_id,
            "command_id": command_id,
            "device_id": device_id,
            "actuator_id": actuator_id,
            "command": command,
            "state": "accepted",
        }

    def mark_command_failed(self, run_id, command_id):
        self.commands[command_id]["state"] = "publication_failed"

    def get_command(self, run_id, command_id):
        return self.commands.get(command_id)

    def confirm_command(self, report):
        row = self.commands.get(report["command_id"])
        from s09.contracts import ACTUATOR_BY_COMMAND

        if row is None or row["device_id"] != report["device_id"] or row["run_id"] != report["run_id"]:
            return None
        actuator_id, expected_state = ACTUATOR_BY_COMMAND[row["command"]]
        if report.get("actuator_id") != actuator_id or report.get("reported_state") != expected_state:
            return None
        row.update(
            state="confirmed",
            reported_state=report["reported_state"],
            simulated_effect=report.get("simulated_effect"),
        )
        return row

    def inject_typed_write_failure(self, run_id, event_id):
        self.injected_failure = (run_id, event_id)


class FakeMqtt:
    def __init__(self, available=True):
        self.available = available
        self.published = []

    def publish_command(self, **kwargs):
        self.published.append(kwargs)
        return self.available


class S09ServiceTests(unittest.TestCase):
    def setUp(self):
        self.repo = FakeRepo()
        self.mqtt = FakeMqtt()
        self.service = S09Service(self.repo, self.mqtt, "s09-unit-01")

    def test_receipt_and_dispatch_balance_is_opening_plus_receipts_minus_dispatches(self):
        receipt = self.service.add_transaction(
            {
                "transaction_id": "TX-RECEIPT-01",
                "tank_id": "TANK-01",
                "volume_l": 100,
                "event_id": "s09-rule-05",
            },
            "receipt",
        )
        dispatch = self.service.add_transaction(
            {
                "transaction_id": "TX-DISPATCH-01",
                "tank_id": "TANK-01",
                "volume_l": 50,
                "event_id": "s09-rule-07",
            },
            "dispatch",
        )
        self.assertEqual(receipt["event_id"], "s09-rule-05")
        self.assertEqual(dispatch["status"], "registered")
        self.assertEqual(self.service.balance("TANK-01")["current_balance_l"], Decimal("550"))

    def test_duplicate_transaction_and_over_balance_dispatch_are_rejected(self):
        body = {"transaction_id": "TX-1", "tank_id": "TANK-01", "volume_l": 10}
        self.service.add_transaction(body, "receipt")
        with self.assertRaises(FileExistsError):
            self.service.add_transaction(body, "receipt")
        with self.assertRaisesRegex(ValueError, "exceeds available"):
            self.service.add_transaction(
                {"transaction_id": "TX-2", "tank_id": "TANK-01", "volume_l": 511},
                "dispatch",
            )

    def test_invalid_transaction_amounts_are_rejected(self):
        for volume in (0, -1, True, float("nan"), float("inf"), 10**4000):
            with self.subTest(volume=repr(volume)[:20]):
                with self.assertRaises(ValueError):
                    self.service.add_transaction(
                        {"transaction_id": "TX-INVALID", "tank_id": "TANK-01", "volume_l": volume},
                        "receipt",
                    )

    def test_receipt_cannot_exceed_tank_capacity(self):
        with self.assertRaisesRegex(ValueError, "capacity"):
            self.service.add_transaction(
                {"transaction_id": "TX-CAPACITY", "tank_id": "TANK-01", "volume_l": 501},
                "receipt",
            )

    def test_discrepancy_alerts_only_when_difference_exceeds_threshold(self):
        self.service.add_transaction(
            {"transaction_id": "TX-01", "tank_id": "TANK-01", "volume_l": 100},
            "dispatch",
        )
        alert = self.service.create_discrepancy(
            {
                "transaction_id": "TX-01",
                "registered_volume_l": 100,
                "metered_volume_l": 90,
                "threshold_l": 5,
                "event_id": "s09-rule-08",
            }
        )
        self.assertEqual(alert["difference_l"], Decimal("10"))
        self.assertTrue(alert["alert"])
        boundary = self.service.create_discrepancy(
            {
                "transaction_id": "TX-01",
                "registered_volume_l": 100,
                "metered_volume_l": 95,
                "threshold_l": 5,
            }
        )
        self.assertEqual(boundary["difference_l"], Decimal("5"))
        self.assertFalse(boundary["alert"])

    def test_discrepancy_rejects_non_numeric_and_negative_values(self):
        self.service.add_transaction(
            {"transaction_id": "TX-01", "tank_id": "TANK-01", "volume_l": 100},
            "dispatch",
        )
        base = {
            "transaction_id": "TX-01",
            "registered_volume_l": 100,
            "metered_volume_l": 90,
            "threshold_l": 5,
        }
        for field, value in (("metered_volume_l", -1), ("threshold_l", float("nan"))):
            with self.subTest(field=field):
                with self.assertRaises(ValueError):
                    self.service.create_discrepancy({**base, field: value})

    def test_discrepancy_requires_matching_dispatch(self):
        self.service.add_transaction(
            {"transaction_id": "TX-RECEIPT", "tank_id": "TANK-01", "volume_l": 100},
            "receipt",
        )
        with self.assertRaisesRegex(ValueError, "registered dispatch"):
            self.service.create_discrepancy(
                {
                    "transaction_id": "TX-RECEIPT",
                    "registered_volume_l": 100,
                    "metered_volume_l": 90,
                    "threshold_l": 5,
                }
            )

    def test_command_acceptance_and_state_confirmation_are_separate(self):
        accepted = self.service.command("INLET-01", {"command": "close inlet"})
        command_id = accepted["command_id"]
        self.assertEqual(accepted["state"], "accepted")
        self.assertEqual(self.repo.get_command("s09-unit-01", command_id)["state"], "accepted")
        confirmed = self.service.receive_state(
            {
                "run_id": "s09-unit-01",
                "command_id": command_id,
                "device_id": "INLET-01",
                "actuator_id": "INLET-01",
                "reported_state": "closed",
                "simulated_effect": "tank level cannot increase",
            }
        )
        self.assertEqual(confirmed["state"], "confirmed")

    def test_mismatched_state_cannot_confirm_command(self):
        accepted = self.service.command("INLET-01", {"command": "close inlet"})
        result = self.service.receive_state(
            {
                "run_id": "s09-unit-01",
                "command_id": accepted["command_id"],
                "device_id": "OTHER",
                "actuator_id": "INLET-01",
                "reported_state": "closed",
            }
        )
        self.assertIsNone(result)

    def test_publish_failure_is_not_reported_as_confirmed(self):
        self.mqtt.available = False
        with self.assertRaises(ConnectionError):
            self.service.command("INLET-01", {"command": "close inlet"})
        self.assertEqual(next(iter(self.repo.commands.values()))["state"], "publication_failed")


if __name__ == "__main__":
    unittest.main()
