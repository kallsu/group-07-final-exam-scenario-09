"""Scenario 09 application service for transactions, telemetry and commands."""
from __future__ import annotations

from datetime import datetime, timezone
import math
from uuid import uuid4

from s09.contracts import ACTUATOR_BY_COMMAND, RUN_ID, validate_run_id
from s09.rules import discrepancy


class S09Service:
    def __init__(self, repository, mqtt_transport=None, run_id: str | None = None):
        self.repository = repository
        self.mqtt = mqtt_transport
        self.run_id = validate_run_id(run_id or RUN_ID)

    def tanks(self):
        return {"items": self.repository.list_tanks()}

    def telemetry(self, tank_id: str):
        return {"tank_id": tank_id, "items": self.repository.latest_telemetry(self.run_id, tank_id)}

    def balance(self, tank_id: str):
        result = self.repository.balance(self.run_id, tank_id)
        if result is None:
            raise KeyError("Tank not found")
        if float(result["current_balance_l"]) < 0:
            raise ValueError("Calculated tank balance cannot be negative")
        return result

    def transactions(self, tank_id: str | None = None):
        return {"items": self.repository.transactions(self.run_id, tank_id)}

    @staticmethod
    def _finite_positive_number(value: object, field: str) -> float:
        if type(value) not in (int, float):
            raise ValueError(f"{field} must be a finite positive number")
        try:
            number = float(value)
        except OverflowError as exc:
            raise ValueError(f"{field} must be a finite positive number") from exc
        if not math.isfinite(number) or number <= 0:
            raise ValueError(f"{field} must be a finite positive number")
        return number

    def add_transaction(self, body, kind: str):
        if type(body) is not dict:
            raise ValueError("transaction body must be a JSON object")
        required = {"transaction_id", "tank_id", "volume_l"}
        if not required.issubset(body):
            raise ValueError("transaction_id, tank_id and volume_l are required")
        transaction_id, tank_id = body["transaction_id"], body["tank_id"]
        if type(transaction_id) is not str or not transaction_id.strip():
            raise ValueError("transaction_id must be a non-empty string")
        if type(tank_id) is not str or not tank_id.strip():
            raise ValueError("tank_id must be a non-empty string")
        volume = self._finite_positive_number(body["volume_l"], "volume_l")
        if kind not in ("receipt", "dispatch"):
            raise ValueError("kind must be receipt or dispatch")
        event_id = body.get("event_id") or str(uuid4())
        if type(event_id) is not str or not event_id.strip() or len(event_id) > 128:
            raise ValueError("event_id must be a non-empty string no longer than 128 characters")
        source_payload = body.get("source_payload")
        if source_payload is not None:
            if type(source_payload) is not dict or source_payload.get("event_id") != event_id:
                raise ValueError("source_payload must be an object with the same event_id")
            raw = dict(source_payload)
        else:
            raw = {
                **body,
                "run_id": self.run_id,
                "event_id": event_id,
                "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
                "kind": kind,
                "status": "registered",
            }
        row = self.repository.add_transaction(
            self.run_id, transaction_id, event_id, tank_id, kind, volume, raw_payload=raw
        )
        if row is None:
            raise FileExistsError("transaction_id already exists in this run")
        return row

    def create_discrepancy(self, body):
        required = {
            "transaction_id",
            "registered_volume_l",
            "metered_volume_l",
            "threshold_l",
        }
        if type(body) is not dict or not required.issubset(body):
            raise ValueError(
                "transaction_id, registered_volume_l, metered_volume_l and threshold_l are required"
            )
        transaction_id = body["transaction_id"]
        if type(transaction_id) is not str or not transaction_id.strip():
            raise ValueError("transaction_id must be a non-empty string")
        matching = next(
            (
                item
                for item in self.repository.transactions(self.run_id)
                if item["transaction_id"] == transaction_id
            ),
            None,
        )
        if matching is None:
            raise KeyError("Transaction not found")
        if matching.get("kind") != "dispatch":
            raise ValueError("Discrepancy comparison requires a registered dispatch")
        values = discrepancy(
            body["registered_volume_l"], body["metered_volume_l"], body["threshold_l"]
        )
        if float(matching["volume_l"]) != float(values["registered_volume_l"]):
            raise ValueError("registered_volume_l must match the transaction volume")
        event_id = body.get("event_id") or str(uuid4())
        if type(event_id) is not str or not event_id.strip() or len(event_id) > 128:
            raise ValueError("event_id must be a non-empty string no longer than 128 characters")
        source_payload = body.get("source_payload")
        if source_payload is not None:
            if type(source_payload) is not dict or source_payload.get("event_id") != event_id:
                raise ValueError("source_payload must be an object with the same event_id")
            raw = dict(source_payload)
        else:
            raw = {
                **body,
                "run_id": self.run_id,
                "event_id": event_id,
                "device_id": "TANK-01",
                "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            }
        return self.repository.add_discrepancy(
            self.run_id,
            transaction_id,
            event_id,
            float(values["registered_volume_l"]),
            float(values["metered_volume_l"]),
            float(values["threshold_l"]),
            raw_payload=raw,
        )

    def discrepancies(self):
        return {"items": self.repository.discrepancies(self.run_id)}

    def command(self, device_id: str, body):
        if type(body) is not dict or set(body) != {"command"}:
            raise ValueError("Expected a JSON object containing command")
        command = body["command"]
        if type(command) is not str or command not in ACTUATOR_BY_COMMAND:
            raise ValueError("Unsupported command")
        actuator_id, _ = ACTUATOR_BY_COMMAND[command]
        if device_id not in ("TANK-01", actuator_id):
            raise ValueError("Command does not target this device")
        command_id = str(uuid4())
        self.repository.create_command(self.run_id, command_id, device_id, actuator_id, command)
        if self.mqtt is None or not self.mqtt.publish_command(
            device_id=device_id, command=command, command_id=command_id
        ):
            self.repository.mark_command_failed(self.run_id, command_id)
            raise ConnectionError("Command publication failed; device response is not confirmed")
        return {
            "command_id": command_id,
            "state": "accepted",
            "device_id": device_id,
            "actuator_id": actuator_id,
            "message": "Command published; waiting for a separate device state report.",
        }

    def get_command(self, command_id: str):
        return self.repository.get_command(self.run_id, command_id)

    def inject_typed_write_failure(self, event_id: str):
        if type(event_id) is not str or not event_id.strip() or len(event_id) > 128:
            raise ValueError("event_id must be a non-empty string no longer than 128 characters")
        self.repository.inject_typed_write_failure(self.run_id, event_id)
        return {"result": "fault_armed", "event_id": event_id}

    def receive_state(self, report):
        if type(report) is not dict:
            raise ValueError("state report must be a JSON object")
        required = {"run_id", "command_id", "device_id", "actuator_id", "reported_state"}
        if not required.issubset(report):
            raise ValueError("state report is missing required fields")
        return self.repository.confirm_command(report)
