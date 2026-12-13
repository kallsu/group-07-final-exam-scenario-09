"""Synthetic TANK-01 simulator and command responder for Scenario 09."""
from __future__ import annotations
import argparse
import json
import logging
import os
import threading
import time
from datetime import datetime, timezone
from uuid import uuid4
import paho.mqtt.client as mqtt
from s09.contracts import BROKER_HOST, BROKER_PORT, RUN_ID, QOS, make_command_topic, make_state_topic, make_telemetry_topic, validate_command
from s09.rules import apply_command

logging.basicConfig(level=logging.INFO, format="%(message)s")
log = logging.getLogger("s09.simulator")


class TankSimulator:
    def __init__(self, run_id=None, host=None, port=None, client=None):
        self.run_id = run_id or RUN_ID
        self.host = host or BROKER_HOST
        self.port = int(port or BROKER_PORT)
        self.client = client or mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                                            client_id=f"s09-{self.run_id}-simulator")
        self.client.on_connect = self.on_connect
        self.client.on_message = self.on_message
        self.lock = threading.RLock()
        self.readings = self.initial_readings()
        self.last_reports = []

    @staticmethod
    def initial_readings():
        return {"tank_level": 850.0, "oil_temperature": 35.0,
                "flow_rate": 15.0, "pressure": 250.0,
                "inlet_closed": False, "safety_valve_closed": False}

    def on_connect(self, client, userdata, flags, reason_code, properties):
        if reason_code.is_failure:
            log.error("S09 simulator MQTT connection failed")
            return
        client.subscribe(make_command_topic("+", self.run_id), qos=QOS)
        client.subscribe(make_telemetry_topic("+", self.run_id), qos=QOS)

    def publish_telemetry(self, metric, value, event_id=None):
        unit = {"tank_level": "L", "oil_temperature": "deg C", "flow_rate": "L/min", "pressure": "kPa"}[metric]
        with self.lock:
            numeric_value = float(value)
            if metric == "tank_level" and self.readings.get("inlet_closed"):
                numeric_value = min(numeric_value, float(self.readings["tank_level"]))
                self.readings["tank_level"] = numeric_value
        payload = {
            "event_id": event_id or str(uuid4()), "run_id": self.run_id,
            "device_id": "TANK-01", "tank_id": "TANK-01",
            "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "sensor_field": metric, "value": numeric_value, "unit": unit,
        }
        self.client.publish(make_telemetry_topic("TANK-01", self.run_id),
                            json.dumps(payload), qos=QOS, retain=False)
        return payload

    def publish_current_readings(self):
        with self.lock:
            for metric in ("tank_level", "oil_temperature", "flow_rate", "pressure"):
                self.publish_telemetry(metric, float(self.readings[metric]))

    def on_message(self, client, userdata, message):
        try:
            payload = json.loads(message.payload.decode("utf-8"))
            if (os.getenv("S09_ENABLE_BROWSER_DEMO", "false").lower() == "true"
                    and message.topic == make_command_topic("TANK-01", self.run_id)
                    and payload.get("run_id") == self.run_id
                    and payload.get("device_id") == "TANK-01"
                    and payload.get("demo_action") == "reset"
                    and isinstance(payload.get("command_id"), str)):
                with self.lock:
                    self.readings = self.initial_readings()
                    self.last_reports.clear()
                    self.client.publish(make_state_topic("TANK-01", self.run_id),
                                        json.dumps({**payload, "demo_action": "reset_complete"}),
                                        qos=QOS, retain=False)
                return
            if message.topic.startswith(f"128-354/s09/{self.run_id}/telemetry/"):
                # The simulator mirrors injected fixture values so a later
                # command changes the exact process value under test.
                metric = payload.get("sensor_field")
                value = payload.get("value")
                with self.lock:
                    if "tank_level_l" in payload and "pressure_kpa" in payload:
                        incoming_level = payload["tank_level_l"]
                        incoming_pressure = payload["pressure_kpa"]
                        if type(incoming_level) in (int, float) and type(incoming_pressure) in (int, float):
                            if self.readings.get("inlet_closed") and float(incoming_level) > self.readings["tank_level"]:
                                incoming_level = self.readings["tank_level"]
                            self.readings["tank_level"] = float(incoming_level)
                            self.readings["pressure"] = float(incoming_pressure)
                    elif metric in ("tank_level", "oil_temperature", "flow_rate", "pressure") and type(value) in (int, float):
                        incoming = float(value)
                        if metric == "tank_level" and self.readings.get("inlet_closed") and incoming > self.readings["tank_level"]:
                            # The attempted incoming value is retained as source
                            # evidence by ingestion; publish a fresh actual-state
                            # reading showing that the tank remained clamped.
                            clamped_level = float(self.readings["tank_level"])
                            self.readings[metric] = clamped_level
                            self.publish_telemetry("tank_level", clamped_level,
                                event_id=f"{payload.get('event_id', 's09')}-clamped")
                            return
                        self.readings[metric] = incoming
                return
            command = validate_command(payload, self.run_id)
            if message.topic != make_command_topic(command["device_id"], self.run_id):
                return
            with self.lock:
                result = apply_command(command["command"], self.readings)
                self.readings.update(result["readings"])
                reported = {
                    "run_id": self.run_id,
                    "command_id": command["command_id"],
                    "device_id": command["device_id"],
                    "actuator_id": result["actuator_id"],
                    "reported_state": result["reported_state"],
                    "simulated_effect": result["simulated_effect"],
                    "process_values": {k: str(v) for k, v in self.readings.items()
                                       if k in ("tank_level", "oil_temperature", "flow_rate", "pressure")},
                    "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
                }
                self.client.publish(make_state_topic(command["device_id"], self.run_id),
                                    json.dumps(reported), qos=QOS, retain=False)
                self.last_reports.append(reported)
                # Publish the changed process value as a fresh telemetry event.
                changed = {"cool": "oil_temperature", "increase_pump_speed": "flow_rate",
                           "increase pump speed": "flow_rate", "close_safety_valve": "flow_rate",
                           "close safety valve": "flow_rate"}.get(command["command"])
                if changed:
                    self.publish_telemetry(changed, self.readings[changed])
            log.info("S09 device command reported command_id=%s actuator=%s state=%s",
                     command["command_id"], result["actuator_id"], result["reported_state"])
        except Exception as exc:
            log.warning("S09 simulator ignored invalid message (%s)", type(exc).__name__)

    def run(self, interval=15):
        self.client.connect(self.host, self.port, keepalive=60)
        self.client.loop_start()
        try:
            while True:
                self.publish_current_readings()
                time.sleep(interval)
        except KeyboardInterrupt:
            pass
        finally:
            self.client.disconnect()
            self.client.loop_stop()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--interval", type=int, default=15)
    args = parser.parse_args()
    TankSimulator().run(max(5, args.interval))


if __name__ == "__main__":
    main()
