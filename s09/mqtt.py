"""Paho MQTT transport for the S09 topic namespace."""
from __future__ import annotations
import json
import logging
import os
import threading
from datetime import datetime, timezone
from uuid import uuid4
import paho.mqtt.client as mqtt
import psycopg
from s09.contracts import BROKER_HOST, BROKER_PORT, RUN_ID, QOS, make_command_topic, make_state_topic

log = logging.getLogger(__name__)


class S09Mqtt:
    def __init__(self, run_id: str | None = None, host: str | None = None, port: int | None = None, on_state=None):
        self.run_id = run_id or RUN_ID
        self.host = host or BROKER_HOST
        self.port = int(port or BROKER_PORT)
        self.on_state = on_state or (lambda report: None)
        self.connected = threading.Event()
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                                  client_id=f"s09-{self.run_id}-api")
        self.client.on_connect = self._on_connect
        self.client.on_disconnect = self._on_disconnect
        self.client.on_message = self._on_message

    def start(self):
        self.client.connect_async(self.host, self.port, keepalive=60)
        self.client.loop_start()

    def stop(self):
        try:
            self.client.disconnect()
            self.client.loop_stop()
        finally:
            self.connected.clear()

    def _on_connect(self, client, userdata, flags, reason_code, properties):
        if reason_code.is_failure:
            log.error("S09 MQTT connection rejected (%s)", reason_code)
            return
        self.connected.set()
        client.subscribe(make_state_topic("+", self.run_id), qos=QOS)

    def _on_disconnect(self, client, userdata, disconnect_flags, reason_code, properties):
        self.connected.clear()

    def _on_message(self, client, userdata, message):
        if getattr(message, "retain", False):
            return
        try:
            report = json.loads(message.payload.decode("utf-8"))
            if type(report) is not dict:
                return
            if report.get("run_id") != self.run_id or not report.get("command_id") or not report.get("device_id"):
                return
            if message.topic != make_state_topic(report["device_id"], self.run_id):
                return
            self.on_state(report)
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError):
            log.warning("Discarded malformed S09 state report")
        except (KeyError, TypeError, psycopg.Error) as exc:
            log.error("S09 state callback failed (%s)", type(exc).__name__)

    def publish_command(self, *, device_id: str, command: str, command_id: str) -> bool:
        if not self.connected.is_set():
            return False
        payload = {
            "run_id": self.run_id,
            "command_id": command_id,
            "device_id": device_id,
            "command": command,
            "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        }
        try:
            result = self.client.publish(make_command_topic(device_id, self.run_id),
                                         json.dumps(payload), qos=QOS, retain=False)
            if result.rc != mqtt.MQTT_ERR_SUCCESS:
                return False
            result.wait_for_publish(timeout=3)
            return result.is_published()
        except (RuntimeError, ValueError, OSError):
            return False
