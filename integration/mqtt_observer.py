
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import paho.mqtt.client as mqtt


BROKER = "127.0.0.1"
PORT = 11883
QOS = 1


parser = argparse.ArgumentParser()
parser.add_argument("--run-id", required=True)
parser.add_argument("--broker", default="test.mosquitto.org")
parser.add_argument("--port", type=int, default=1883)
args = parser.parse_args()

BROKER = args.broker
PORT = args.port

RUN_ID = args.run_id

if not RUN_ID or any(c in RUN_ID for c in "/+#"):
    parser.error("Invalid run ID")

TOPIC_PREFIX = f"128-354/s09/{RUN_ID}"

OUTPUT_DIR = Path("integration/logs")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE = OUTPUT_DIR / f"{RUN_ID}.jsonl"


def on_connect(client, userdata, flags, reason_code, properties):
    if reason_code == 0:
        print(f"Connected to {BROKER}")

        for category in ["telemetry", "command", "state"]:
            topic = f"{TOPIC_PREFIX}/{category}/+"
            client.subscribe(topic, qos=QOS)
            print(f"Subscribing to: {topic}")
    else:
        print(f"Connection failed: {reason_code}")


def on_subscribe(client, userdata, mid, reason_codes, properties):
    print(f"Subscription acknowledged: {reason_codes}")


def on_message(client, userdata, message):
    raw_payload = message.payload.decode("utf-8", errors="replace")

    try:
        payload = json.loads(raw_payload)
    except json.JSONDecodeError:
        payload = raw_payload

    record = {
        "received_at": datetime.now(timezone.utc).isoformat(),
        "run_id": RUN_ID,
        "topic": message.topic,
        "qos": message.qos,
        "retained": message.retain,
        "event_id": (
            payload.get("event_id")
            if isinstance(payload, dict)
            else None
        ),
        "payload": payload
    }

    print(json.dumps(record, indent=2))

    with OUTPUT_FILE.open("a", encoding="utf-8") as file:
        file.write(json.dumps(record) + "\n")


client = mqtt.Client(
    mqtt.CallbackAPIVersion.VERSION2,
    client_id=f"s09-{RUN_ID}-observer"
)

client.on_connect = on_connect
client.on_subscribe = on_subscribe
client.on_message = on_message

def on_log(client, userdata, level, buf):
    print(f"[MQTT DEBUG] {buf}")


client.on_log = on_log

print(f"Starting MQTT observer for run: {RUN_ID}")
print(f"Evidence file: {OUTPUT_FILE}")

try:
    client.connect(BROKER, PORT, 60)
    client.loop_forever()

except KeyboardInterrupt:
    print("\nObserver stopped.")

finally:
    client.disconnect()
