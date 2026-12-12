
import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path

import paho.mqtt.client as mqtt


QOS = 1

parser = argparse.ArgumentParser()
parser.add_argument("--run-id", required=True)
parser.add_argument("--broker", default="test.mosquitto.org")
parser.add_argument("--port", type=int, default=1883)
args = parser.parse_args()

BROKER = args.broker
PORT = args.port
RUN_ID = args.run_id

if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", RUN_ID):
    parser.error(
        "Run ID must contain 1-64 letters, numbers, "
        "hyphens or underscores."
    )

TOPIC_PREFIX = f"128-354/s09/{RUN_ID}"

OUTPUT_DIR = Path("integration/logs")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE = OUTPUT_DIR / f"{RUN_ID}.jsonl"


def on_connect(client, userdata, flags, reason_code, properties):
    if reason_code == 0:
        print(f"Connected to {BROKER}:{PORT}")

        for category in ["telemetry", "command", "state"]:
            topic = f"{TOPIC_PREFIX}/{category}/+"
            client.subscribe(topic, qos=QOS)
            print(f"Subscribing to: {topic}")
    else:
        print(f"Connection failed: {reason_code}")


def on_subscribe(client, userdata, mid, reason_codes, properties):
    if reason_codes and all(
        code.value == QOS for code in reason_codes
    ):
        print(f"Subscription acknowledged: {reason_codes}")
    else:
        print(f"Subscription failed or unexpected QoS: {reason_codes}")


def on_message(client, userdata, message):
    raw_payload = message.payload.decode(
        "utf-8", errors="replace"
    )

    try:
        payload = json.loads(raw_payload)
    except json.JSONDecodeError:
        payload = raw_payload

    record = {
        "received_at": datetime.now(timezone.utc).isoformat(),
        "run_id": RUN_ID,
        "broker": BROKER,
        "port": PORT,
        "topic": message.topic,
        "qos": message.qos,
        "retained": message.retain,
        "duplicate": message.dup,
        "event_id": (
            payload.get("event_id")
            if isinstance(payload, dict)
            else None
        ),
        "command_id": (
            payload.get("command_id")
            if isinstance(payload, dict)
            else None
        ),
        "payload": payload
    }

    print(json.dumps(record, indent=2))

    with OUTPUT_FILE.open("a", encoding="utf-8") as file:
        file.write(json.dumps(record) + "\n")


def on_disconnect(
    client, userdata, disconnect_flags,
    reason_code, properties
):
    print(f"MQTT disconnected: {reason_code}")


def on_log(client, userdata, level, buf):
    print(f"[MQTT DEBUG] {buf}")


client = mqtt.Client(
    mqtt.CallbackAPIVersion.VERSION2,
    client_id=f"s09-{RUN_ID}-observer"
)

client.on_connect = on_connect
client.on_subscribe = on_subscribe
client.on_message = on_message
client.on_disconnect = on_disconnect
client.on_log = on_log

print(f"Starting MQTT observer for run: {RUN_ID}")
print(f"Broker: {BROKER}:{PORT}")
print(f"Evidence file: {OUTPUT_FILE}")

try:
    client.connect(BROKER, PORT, 60)
    client.loop_forever()

except KeyboardInterrupt:
    print("\nObserver stopped.")

finally:
    client.disconnect()
