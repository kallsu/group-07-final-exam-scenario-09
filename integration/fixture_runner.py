
import argparse
import copy
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
FIXTURE_FILE = ROOT / "fixtures" / "scenario-cases.yml"


def load_fixtures():
    with FIXTURE_FILE.open("r", encoding="utf-8") as file:
        data = json.load(file)

    return data["fixtures"]


def find_fixture(fixtures, fixture_id):
    for fixture in fixtures:
        if fixture["id"] == fixture_id:
            return fixture

    raise ValueError(f"Unknown fixture: {fixture_id}")


def validate_run_id(run_id):
    if not isinstance(run_id, str) or not re.fullmatch(
        r"[A-Za-z0-9_-]{1,64}", run_id
    ):
        raise ValueError(
            "Run ID must contain 1-64 letters, numbers, "
            "hyphens or underscores."
        )


def prepare_fixture(fixture, run_id, variant):
    validate_run_id(run_id)

    payload = copy.deepcopy(fixture["payload"])

    original_event_id = payload.get("event_id")

    if (
        not isinstance(original_event_id, str)
        or not original_event_id.strip()
    ):
        raise ValueError(
            "event_id must be a non-empty string."
        )

    if "fresh_event_id" in payload:
        fresh_id = payload["fresh_event_id"]

        if not isinstance(fresh_id, str) or not fresh_id.strip():
            raise ValueError(
                "fresh_event_id must be a non-empty string."
            )

    payload["run_id"] = run_id
    payload["event_id"] = f"{run_id}-{original_event_id}"

    if "fresh_event_id" in payload:
        payload["fresh_event_id"] = (
            f"{run_id}-{payload['fresh_event_id']}"
        )

    if variant == "missing-value":
        if fixture["id"] != "S09-X21":
            raise ValueError(
                "missing-value is only supported for S09-X21"
            )

        payload.pop("value", None)
        payload["event_id"] += "-missing"

    elif variant == "invalid-value":
        if fixture["id"] != "S09-X25":
            raise ValueError(
                "invalid-value is only supported for S09-X25"
            )

        payload["value"] = "bad"
        payload["event_id"] += "-invalid"

    elif variant != "original":
        raise ValueError(f"Unknown variant: {variant}")

    for field in ["event_id", "fresh_event_id"]:
        if field in payload:
            value = payload[field]

            if len(value) > 128:
                raise ValueError(
                    f"{field} must be no longer "
                    "than 128 characters."
                )

    category = (
        "command"
        if fixture["kind"] == "command"
        else "telemetry"
    )

    device_id = payload["device_id"]

    topic = (
        f"128-354/s09/{run_id}/"
        f"{category}/{device_id}"
    )

    return {
        "fixture_id": fixture["id"],
        "original_event_id": original_event_id,
        "variant": variant,
        "run_id": run_id,
        "topic": topic,
        "qos": 1,
        "payload": payload,
        "expected": fixture["expected"],
        "execution_status": "NOT RUN"
    }


def publish_fixture(result, broker, port):
    import paho.mqtt.publish as publish

    publish.single(
        topic=result["topic"],
        payload=json.dumps(result["payload"]),
        qos=result["qos"],
        retain=False,
        hostname=broker,
        port=port,
        client_id=f"s09-{result['run_id']}-publisher"
    )

    print(f"Publish call completed: {broker}:{port}")
    print(f"Topic: {result['topic']}")
    print(f"Event ID: {result['payload']['event_id']}")
    print("Verify delivery using the independent observer.")


def main():
    parser = argparse.ArgumentParser(
        description="Scenario 09 synthetic fixture runner"
    )

    parser.add_argument("--list", action="store_true")
    parser.add_argument("--fixture")
    parser.add_argument("--run-id")

    parser.add_argument(
        "--variant",
        choices=[
            "original",
            "missing-value",
            "invalid-value"
        ],
        default="original"
    )

    parser.add_argument(
        "--publish",
        action="store_true"
    )

    parser.add_argument(
        "--broker",
        default="127.0.0.1"
    )

    parser.add_argument(
        "--port",
        type=int,
        default=11883
    )

    parser.add_argument(
        "--allow-derived",
        action="store_true"
    )

    args = parser.parse_args()

    fixtures = load_fixtures()

    if args.list:
        for fixture in fixtures:
            print(f"{fixture['id']}: {fixture['kind']}")
        return

    if not args.fixture or not args.run_id:
        parser.error("--fixture and --run-id are required")

    try:
        fixture = find_fixture(fixtures, args.fixture)

        if fixture["kind"] in ["baseline", "prototype"]:
            raise ValueError(
                "Cost fixtures require a timed experiment, "
                "not MQTT publishing."
            )

        result = prepare_fixture(
            fixture,
            args.run_id,
            args.variant
        )

        print(json.dumps(result, indent=2))

        if args.variant != "original":
            print(
                "Derived fixture: requires team approval "
                "before formal testing."
            )

        if args.publish:
            if args.variant != "original" and not args.allow_derived:
                raise ValueError(
                    "Derived fixture publishing requires "
                    "--allow-derived."
                )

            if fixture["kind"] == "command":
                raise ValueError(
                    "Use the authorised API for actuator commands."
                )

            publish_fixture(
                result,
                args.broker,
                args.port
            )
        else:
            print(
                "\nDRY RUN: No MQTT message was published."
            )

    except ValueError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
