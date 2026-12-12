"""MQTT telemetry ingestion for the Scenario 09 topic namespace."""
from __future__ import annotations

import json
import logging

import paho.mqtt.client as mqtt
import psycopg

from s09.contracts import (
    BROKER_HOST,
    BROKER_PORT,
    QOS,
    RUN_ID,
    ContractError,
    make_telemetry_topic,
    normalise_telemetry_batch,
    validate_run_id,
)
from s09.repository import S09Repository

log = logging.getLogger("s09.ingestion")


class S09Ingestion:
    def __init__(
        self,
        repository=None,
        run_id: str | None = None,
        host: str | None = None,
        port: int | None = None,
        client=None,
    ):
        self.repository = repository or S09Repository()
        self.run_id = validate_run_id(run_id or RUN_ID)
        self.host = host or BROKER_HOST
        self.port = int(port or BROKER_PORT)
        self.client = client or mqtt.Client(
            mqtt.CallbackAPIVersion.VERSION2,
            client_id=f"s09-{self.run_id}-ingestion",
        )
        self.client.on_connect = self.on_connect
        self.client.on_message = self.on_message

    def on_connect(self, client, userdata, flags, reason_code, properties):
        if reason_code.is_failure:
            log.error("S09 ingestion MQTT connection failed")
            return
        client.subscribe(make_telemetry_topic("+", self.run_id), qos=QOS)

    @staticmethod
    def _identity(payload, key: str, limit: int) -> str | None:
        value = payload.get(key) if type(payload) is dict else None
        if type(value) is str and value.strip() and len(value) <= limit:
            return value
        return None

    def _trace(
        self,
        *,
        event_id: str | None,
        device_id: str | None,
        stage: str,
        outcome: str,
        error: Exception | None = None,
        safe_message: str | None = None,
    ) -> None:
        try:
            self.repository.record_trace(
                self.run_id,
                event_id,
                device_id,
                stage,
                outcome,
                error,
                safe_message=safe_message,
            )
        except psycopg.Error as exc:
            log.error("S09 ingestion trace write failed (%s)", type(exc).__name__)

    def handle_message(self, topic: str, payload: bytes) -> str:
        try:
            decoded = payload.decode("utf-8")
        except UnicodeDecodeError as exc:
            self._trace(
                event_id=None,
                device_id=None,
                stage="validation",
                outcome="rejected",
                error=exc,
                safe_message="telemetry payload must be UTF-8 JSON",
            )
            return "rejected"

        try:
            body = json.loads(decoded)
        except json.JSONDecodeError as exc:
            self._trace(
                event_id=None,
                device_id=None,
                stage="validation",
                outcome="rejected",
                error=exc,
                safe_message="telemetry payload is not valid JSON",
            )
            return "rejected"

        event_id = self._identity(body, "event_id", 128)
        device_id = self._identity(body, "device_id", 64)
        try:
            events = normalise_telemetry_batch(body, expected_run_id=self.run_id)
            if topic != make_telemetry_topic(events[0]["device_id"], self.run_id):
                raise ContractError("telemetry topic does not match the payload device")
        except ContractError as exc:
            self._trace(
                event_id=event_id,
                device_id=device_id,
                stage="validation",
                outcome="rejected",
                error=exc,
                safe_message=str(exc),
            )
            return "rejected"

        try:
            result = self.repository.save_telemetry_batch(events)
        except (psycopg.Error, RuntimeError) as exc:
            self._trace(
                event_id=events[0]["event_id"],
                device_id=events[0]["device_id"],
                stage="persistence",
                outcome="failed",
                error=exc,
                safe_message="telemetry persistence failed",
            )
            log.error("S09 telemetry persistence failed (%s)", type(exc).__name__)
            return "failed"

        outcome = "duplicate" if result == "duplicate" else "succeeded"
        self._trace(
            event_id=events[0]["event_id"],
            device_id=events[0]["device_id"],
            stage="persistence",
            outcome=outcome,
        )
        return outcome

    def on_message(self, client, userdata, message):
        self.handle_message(message.topic, message.payload)

    def run(self):
        self.client.connect(self.host, self.port, keepalive=60)
        self.client.loop_forever()


def main():
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    S09Ingestion().run()


if __name__ == "__main__":
    main()
