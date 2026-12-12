"""Scenario 09 MQTT telemetry subscriber with separate raw and typed commits."""
from __future__ import annotations
import json
import logging
import os
from datetime import datetime, timezone
import paho.mqtt.client as mqtt
from s09.contracts import BROKER_HOST, BROKER_PORT, RUN_ID, normalise_telemetry, normalise_telemetry_batch
from s09.repository import S09Repository

logging.basicConfig(level=logging.INFO, format="%(message)s")
log = logging.getLogger("s09.ingestor")


class S09Ingestor:
    def __init__(self, repository=None, client=None, run_id=None, host=None, port=None):
        self.repo = repository or S09Repository()
        self.run_id = run_id or RUN_ID
        self.host = host or BROKER_HOST
        self.port = int(port or BROKER_PORT)
        self.client = client or mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                                            client_id=f"s09-{self.run_id}-ingestion")
        self.client.on_connect = self.on_connect
        self.client.on_message = self.on_message
        self.repo.ensure_schema()

    @property
    def topic(self):
        return f"128-354/s09/{self.run_id}/telemetry/+"

    def on_connect(self, client, userdata, flags, reason_code, properties):
        if reason_code.is_failure:
            log.error("S09 ingestion MQTT connection failed")
            return
        client.subscribe(self.topic, qos=1)
        log.info("S09 ingestion subscribed to %s", self.topic)

    def on_message(self, client, userdata, message):
        raw = None
        try:
            raw = json.loads(message.payload.decode("utf-8"))
            if isinstance(raw, dict) and "sensor_field" in raw:
                events = [normalise_telemetry(raw, self.run_id)]
            else:
                events = normalise_telemetry_batch(raw, self.run_id)
            event = events[0]
            if message.topic != f"128-354/s09/{self.run_id}/telemetry/{event['device_id']}":
                raise ValueError("device_id does not match telemetry topic")
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError, TypeError) as exc:
            event_id = raw.get("event_id") if isinstance(raw, dict) else None
            device_id = raw.get("device_id") if isinstance(raw, dict) else None
            try:
                self.repo.record_trace(self.run_id, event_id, device_id, "message_rejected", "rejected", exc)
            except Exception:
                log.error("Could not persist S09 rejection trace (%s)", type(exc).__name__)
            log.warning("S09 telemetry rejected (%s)", type(exc).__name__)
            return

        try:
            self.repo.record_trace(self.run_id, event["event_id"], event["device_id"], "mqtt_received", "succeeded")
            if len(events) == 1:
                outcome = self.repo.save_telemetry(events[0])
            else:
                outcome = self.repo.save_telemetry_batch(events)
            if outcome == "duplicate":
                self.repo.record_trace(self.run_id, event["event_id"], event["device_id"], "database_duplicate", "duplicate")
            else:
                self.repo.record_trace(self.run_id, event["event_id"], event["device_id"], "database_inserted", "succeeded")
        except Exception as exc:
            try:
                self.repo.record_trace(self.run_id, event["event_id"], event["device_id"], "database_write_failed", "failed", exc)
            except Exception:
                pass
            log.error("S09 telemetry processing failed (%s)", type(exc).__name__)

    def run(self):
        self.client.connect(self.host, self.port, keepalive=60)
        self.client.loop_forever()


def main():
    S09Ingestor().run()


if __name__ == "__main__":
    main()
