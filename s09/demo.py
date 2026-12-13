"""Operator-only tools for a controlled synthetic browser demonstration."""
from __future__ import annotations

from collections import deque
from datetime import datetime, timezone
import json
from pathlib import Path
import threading
import time
from uuid import uuid4

import paho.mqtt.client as mqtt

from s09.contracts import BROKER_HOST, BROKER_PORT, QOS, make_command_topic, make_telemetry_topic


class DemoObserver:
    def __init__(self, run_id):
        self.run_id = run_id
        self.messages = deque(maxlen=500)
        self.lock = threading.Lock()
        self.connected = threading.Event()
        self.client = mqtt.Client(
            mqtt.CallbackAPIVersion.VERSION2,
            client_id=f"s09-{run_id}-browser-observer-{uuid4().hex[:8]}",
        )
        self.client.on_connect = self._on_connect
        self.client.on_disconnect = self._on_disconnect
        self.client.on_message = self._on_message
        self.client.on_subscribe = self._on_subscribe
        self.publisher = mqtt.Client(
            mqtt.CallbackAPIVersion.VERSION2,
            client_id=f"s09-{run_id}-browser-publisher-{uuid4().hex[:8]}",
        )

    def start(self):
        self.client.connect_async(BROKER_HOST, BROKER_PORT, keepalive=60)
        self.client.loop_start()
        self.publisher.connect_async(BROKER_HOST, BROKER_PORT, keepalive=60)
        self.publisher.loop_start()

    def stop(self):
        self.client.disconnect()
        self.client.loop_stop()
        self.publisher.disconnect()
        self.publisher.loop_stop()
        self.connected.clear()

    def _on_connect(self, client, userdata, flags, reason_code, properties):
        if not reason_code.is_failure:
            client.subscribe(f"128-354/s09/{self.run_id}/#", qos=QOS)

    def _on_subscribe(self, client, userdata, mid, reason_code_list, properties):
        if all(not reason.is_failure for reason in reason_code_list):
            self.connected.set()

    def _on_disconnect(self, client, userdata, disconnect_flags, reason_code, properties):
        self.connected.clear()

    def _on_message(self, client, userdata, message):
        if message.retain:
            return
        try:
            payload = json.loads(message.payload.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return
        if not isinstance(payload, dict) or payload.get("run_id") != self.run_id:
            return
        observation = {
            "topic": message.topic,
            "observed_at": datetime.now(timezone.utc).isoformat(),
            "payload": payload,
        }
        with self.lock:
            self.messages.append(observation)

    def observations(self, event_id):
        with self.lock:
            return [item for item in self.messages if
                    item["payload"].get("event_id") == event_id or
                    item["payload"].get("command_id") == event_id]

    def clear(self):
        with self.lock:
            self.messages.clear()

    def publish(self, payload, count=1):
        if not self.connected.is_set():
            raise ConnectionError("The independent MQTT observer is not connected.")
        topic = make_telemetry_topic(payload["device_id"], self.run_id)
        for _ in range(count):
            result = self.publisher.publish(topic, json.dumps(payload), qos=QOS, retain=False)
            if result.rc != mqtt.MQTT_ERR_SUCCESS:
                raise ConnectionError("MQTT publication was not acknowledged.")
            result.wait_for_publish(timeout=5)
            if not result.is_published():
                raise ConnectionError("MQTT publication was not acknowledged.")
        return topic

    def reset_simulator(self):
        if not self.connected.is_set():
            raise ConnectionError("The independent MQTT observer is not connected.")
        command_id = f"demo-reset-{uuid4().hex}"
        payload = {"run_id": self.run_id, "device_id": "TANK-01",
                   "command_id": command_id, "demo_action": "reset"}
        result = self.publisher.publish(make_command_topic("TANK-01", self.run_id),
                                        json.dumps(payload), qos=QOS, retain=False)
        if result.rc != mqtt.MQTT_ERR_SUCCESS:
            raise ConnectionError("Simulator reset was not published.")
        result.wait_for_publish(timeout=5)
        if not result.is_published():
            raise ConnectionError("Simulator reset was not published.")
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            if any(item["payload"].get("demo_action") == "reset_complete"
                   for item in self.observations(command_id)):
                return
            time.sleep(0.1)
        raise ConnectionError("Simulator did not confirm reset; stored data was not cleared.")


def fixture_payload(fixture_id, run_id, variant=None):
    path = Path(__file__).resolve().parents[1] / "fixtures" / "scenario-cases.yml"
    fixtures = json.loads(path.read_text(encoding="utf-8"))["fixtures"]
    fixture = next((item for item in fixtures if item["id"] == fixture_id), None)
    if fixture is None:
        raise KeyError("Fixture not found")
    payload = dict(fixture["payload"])
    payload["run_id"] = run_id
    payload["timestamp"] = datetime.now(timezone.utc).isoformat()
    if variant == "missing":
        payload.pop("value", None)
    elif variant == "invalid":
        payload["value"] = "not-a-number"
    elif variant == "attempt_increase" and fixture_id == "S09-X01":
        payload["value"] = 950
    elif variant not in (None, "valid"):
        raise ValueError("Unsupported fixture variant")
    return payload
