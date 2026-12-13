"""Publish one synthetic Scenario 09 fixture or exercise its API workflow."""
from __future__ import annotations

import argparse
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import paho.mqtt.client as mqtt
import yaml

from s09.contracts import (
    BROKER_HOST,
    BROKER_PORT,
    QOS,
    RUN_ID as DEFAULT_RUN_ID,
    make_telemetry_topic,
    validate_run_id,
)

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "fixtures" / "scenario-cases.yml"
API_BASE = os.getenv("S09_API_BASE", "http://127.0.0.1:18080").rstrip("/")
TOKEN = os.getenv("S09_OPERATOR_TOKEN", "")
RUN_ID = validate_run_id(os.getenv("S09_RUN_ID", DEFAULT_RUN_ID))


def api(method, path, body=None, operator=False):
    data = None if body is None else json.dumps(body).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if operator:
        if not TOKEN:
            raise RuntimeError("Set S09_OPERATOR_TOKEN before running an operator action")
        headers["Authorization"] = f"Bearer {TOKEN}"

    request = Request(API_BASE + path, data=data, method=method, headers=headers)
    try:
        with urlopen(request, timeout=5) as response:
            content = response.read()
            return response.status, json.loads(content) if content else None
    except HTTPError as exc:
        raise RuntimeError(f"API {method} {path} returned HTTP {exc.code}") from exc
    except URLError as exc:
        raise RuntimeError(f"API unavailable: {exc.reason}") from exc


def publish(payload, duplicate=False):
    host = os.getenv("S09_MQTT_HOST", BROKER_HOST)
    port = int(os.getenv("S09_MQTT_PORT", BROKER_PORT))
    client = mqtt.Client(
        mqtt.CallbackAPIVersion.VERSION2,
        client_id=f"s09-{RUN_ID}-fixture-injector",
    )
    client.connect(host, port, keepalive=30)
    client.loop_start()
    try:
        topic = make_telemetry_topic(payload["device_id"], RUN_ID)
        count = 2 if duplicate else 1
        for _ in range(count):
            result = client.publish(topic, json.dumps(payload), qos=QOS, retain=False)
            result.wait_for_publish(timeout=5)
            if result.rc != mqtt.MQTT_ERR_SUCCESS or not result.is_published():
                raise RuntimeError("MQTT publish was not acknowledged")
    finally:
        client.disconnect()
        client.loop_stop()
    print(f"Published {count} message(s) to {topic}: event_id={payload.get('event_id')}")


def get_fixture(fixture_id):
    data = yaml.safe_load(FIXTURES.read_text(encoding="utf-8"))
    for item in data.get("fixtures", []):
        if item.get("id") == fixture_id:
            return dict(item["payload"])
    raise KeyError(f"Fixture {fixture_id} not found in {FIXTURES}")


def stamp(payload):
    return {
        **payload,
        "run_id": RUN_ID,
        "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
    }


def wait_for_telemetry(event_id, timeout=15):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        _, response = api("GET", "/api/tanks/TANK-01/telemetry")
        if any(item.get("event_id") == event_id for item in response.get("items", [])):
            return
        time.sleep(0.25)
    raise RuntimeError(f"Telemetry event {event_id} was not visible within {timeout} seconds")


def command_and_wait(command, device_id):
    _, result = api(
        "POST",
        f"/api/devices/{device_id}/commands",
        {"command": command},
        operator=True,
    )
    command_id = result["command_id"]
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline:
        _, current = api("GET", f"/api/commands/{command_id}")
        if current and current.get("state") == "confirmed":
            print(
                f"Command {command_id} confirmed: {current.get('reported_state')} "
                f"({current.get('simulated_effect')})"
            )
            return current
        time.sleep(0.5)
    raise RuntimeError(f"Command {command_id} not confirmed within 20 seconds")


def telemetry_case(fixture_id, *, duplicate=False, missing_value=False, invalid_value=False):
    payload = stamp(get_fixture(fixture_id))
    if missing_value:
        payload.pop("value", None)
    if invalid_value:
        payload["value"] = "not-a-number"
    publish(payload, duplicate=duplicate)
    if not missing_value and not invalid_value:
        wait_for_telemetry(payload["event_id"])
    return payload


def execute(case_id):
    command_cases = {
        "S09-C01": ("S09-X01", "close inlet", "INLET-01"),
        "S09-C02": ("S09-X02", "cool", "COOL-01"),
        "S09-C03": ("S09-X03", "increase pump speed", "PUMP-01"),
        "S09-C04": ("S09-X04", "close safety valve", "SAFETY-01"),
    }
    if case_id in command_cases:
        fixture_id, command, actuator_id = command_cases[case_id]
        telemetry_case(fixture_id)
        command_and_wait(command, actuator_id)
        if case_id == "S09-C01":
            attempt = stamp(
                {
                    "event_id": "s09-inlet-closed-attempt",
                    "device_id": "TANK-01",
                    "tank_id": "TANK-01",
                    "sensor_field": "tank_level",
                    "value": 950,
                    "unit": "L",
                }
            )
            publish(attempt)
            wait_for_telemetry(f"{attempt['event_id']}-clamped")
        return

    if case_id in ("S09-C05", "S09-C06", "S09-C07", "S09-C08"):
        fixture_id = {
            "S09-C05": "S09-X05",
            "S09-C06": "S09-X06",
            "S09-C07": "S09-X07",
            "S09-C08": "S09-X08",
        }[case_id]
        payload = stamp(get_fixture(fixture_id))
        common = {
            "event_id": payload["event_id"],
            "source_payload": payload,
            "tank_id": "TANK-01",
        }
        if case_id == "S09-C05":
            print(api(
                "POST",
                "/api/transactions/receipts",
                {**common, "transaction_id": "TX-RECEIPT-01", "volume_l": 100},
                operator=True,
            )[1])
        elif case_id == "S09-C06":
            api(
                "POST",
                "/api/transactions/receipts",
                {**common, "transaction_id": "TX-C06-RECEIPT", "volume_l": 100},
                operator=True,
            )
            api(
                "POST",
                "/api/transactions/dispatches",
                {**common, "transaction_id": "TX-C06-DISPATCH", "volume_l": 50},
                operator=True,
            )
            print(api("GET", "/api/tanks/TANK-01/balance")[1])
        else:
            transaction_id = "TX-01" if case_id == "S09-C08" else "TX-DISPATCH-01"
            api(
                "POST",
                "/api/transactions/dispatches",
                {**common, "transaction_id": transaction_id, "volume_l": 100 if case_id == "S09-C08" else 50},
                operator=True,
            )
            if case_id == "S09-C08":
                api(
                    "POST",
                    "/api/discrepancies/compare",
                    {
                        **common,
                        "transaction_id": transaction_id,
                        "registered_volume_l": 100,
                        "metered_volume_l": 90,
                        "threshold_l": 5,
                    },
                    operator=True,
                )
                print(api("GET", "/api/discrepancies")[1])
        return

    if case_id == "S09-C09":
        payload = stamp(get_fixture("S09-X09"))
        payload.setdefault("tank_id", "TANK-01")
        publish(payload)
        wait_for_telemetry(payload["event_id"])
        command_and_wait("close inlet", "INLET-01")
        command_and_wait("close safety valve", "SAFETY-01")
    elif case_id == "S09-C20":
        telemetry_case("S09-X20")
    elif case_id == "S09-C21":
        telemetry_case("S09-X21", missing_value=True)
    elif case_id == "S09-C22":
        command_and_wait("close inlet", "INLET-01")
    elif case_id == "S09-C23":
        telemetry_case("S09-X23", duplicate=True)
    elif case_id == "S09-C24":
        event_id = "s09-failure-02"
        api("POST", "/api/testing/faults/sql-write", {"event_id": event_id}, operator=True)
        payload = stamp(get_fixture("S09-X24"))
        payload["event_id"] = event_id
        publish(payload)
        time.sleep(2)
        fresh = stamp({**payload, "event_id": f"{event_id}-fresh"})
        publish(fresh)
    elif case_id == "S09-C25":
        telemetry_case("S09-X25", invalid_value=True)
    elif case_id == "S09-C26":
        print(
            "Manual recovery case: seed a readable event, stop PostgreSQL, verify "
            "GET /api/tanks/TANK-01/telemetry returns safe HTTP 503, restart PostgreSQL, "
            "and verify the same event is readable."
        )
    elif case_id == "S09-C30":
        print(
            "Manual stopwatch case: follow AC-17 in SCENARIO.md. Record actual "
            "baseline/prototype seconds; do not invent timings."
        )
    else:
        raise ValueError(f"Unsupported case: {case_id}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case_id", help="Scenario case ID, for example S09-C20")
    args = parser.parse_args()
    print(f"S09 run_id={RUN_ID}")
    execute(args.case_id)


if __name__ == "__main__":
    main()
