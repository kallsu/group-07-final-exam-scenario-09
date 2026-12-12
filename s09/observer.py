"""Independent observer for telemetry, command and state topics."""
from __future__ import annotations
import json
import logging
import os
import paho.mqtt.client as mqtt
from s09.contracts import BROKER_HOST, BROKER_PORT, RUN_ID

logging.basicConfig(level=logging.INFO, format="%(message)s")


def make_observation(topic, payload):
    if not isinstance(payload, dict):
        payload = {}
    event_id = payload.get("event_id") or payload.get("command_id")
    return {
        "topic": topic,
        "event_or_command_id": event_id,
        "timestamp": payload.get("timestamp"),
        "payload": payload,
    }


def main():
    run_id = os.getenv("S09_RUN_ID", RUN_ID)
    host, port = os.getenv("S09_MQTT_HOST", BROKER_HOST), int(os.getenv("S09_MQTT_PORT", BROKER_PORT))
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"s09-{run_id}-observer")

    def connected(c, userdata, flags, reason_code, properties):
        if not reason_code.is_failure:
            root = f"128-354/s09/{run_id}"
            c.subscribe([(f"{root}/telemetry/+", 1), (f"{root}/command/+", 1), (f"{root}/state/+", 1)])
            logging.info("S09 observer subscribed to telemetry, command and state topics")
        else:
            logging.error("S09 observer MQTT connection failed")

    def message(c, userdata, msg):
        try:
            payload = json.loads(msg.payload.decode("utf-8"))
            observation = make_observation(msg.topic, payload)
            logging.info(json.dumps(observation, ensure_ascii=False))
        except (UnicodeDecodeError, json.JSONDecodeError):
            logging.warning(json.dumps({"topic": msg.topic, "event_or_command_id": None,
                                        "timestamp": None, "payload": None,
                                        "error": "non-UTF8 or non-JSON payload"}, ensure_ascii=False))

    client.on_connect, client.on_message = connected, message
    client.connect(host, port, keepalive=60)
    try:
        client.loop_forever()
    except KeyboardInterrupt:
        client.disconnect()


if __name__ == "__main__":
    main()
