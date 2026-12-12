"""Scenario 09 MQTT and API payload contracts."""
from __future__ import annotations

from datetime import datetime, timezone
import math
import os
import re
from typing import Any


BROKER_HOST = os.getenv("S09_MQTT_HOST", "public-broker")
BROKER_PORT = int(os.getenv("S09_MQTT_PORT", "1883"))
RUN_ID = os.getenv("S09_RUN_ID", "s09-local-demo")
QOS = 1
TANK_ID = "TANK-01"
METRIC_UNITS = {
    "tank_level": "L",
    "oil_temperature": "deg C",
    "flow_rate": "L/min",
    "pressure": "kPa",
}
ACTUATOR_BY_COMMAND = {
    "close_inlet": ("INLET-01", "closed"),
    "close inlet": ("INLET-01", "closed"),
    "cool": ("COOL-01", "on"),
    "increase_pump_speed": ("PUMP-01", "high"),
    "increase pump speed": ("PUMP-01", "high"),
    "close_safety_valve": ("SAFETY-01", "closed"),
    "close safety valve": ("SAFETY-01", "closed"),
}
_RUN_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


class ContractError(ValueError):
    """Invalid Scenario 09 telemetry or command payload."""


def validate_run_id(value: str) -> str:
    if type(value) is not str or not _RUN_ID_RE.fullmatch(value):
        raise ContractError("run_id must contain only letters, numbers, underscore or hyphen")
    return value


def parse_timestamp(value: object) -> datetime:
    if type(value) is not str:
        raise ContractError("timestamp must be an ISO 8601 string")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ContractError("timestamp must be a valid ISO 8601 value") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ContractError("timestamp must include a UTC offset")
    return parsed.astimezone(timezone.utc)


def normalise_telemetry(payload: object, expected_run_id: str | None = None) -> dict[str, Any]:
    if type(payload) is not dict:
        raise ContractError("telemetry payload must be a JSON object")
    required = {"event_id", "run_id", "device_id", "timestamp", "value", "unit", "sensor_field"}
    missing = required - set(payload)
    if missing:
        raise ContractError("missing required telemetry field(s): " + ", ".join(sorted(missing)))
    event_id = payload["event_id"]
    if type(event_id) is not str or not event_id.strip() or len(event_id) > 128:
        raise ContractError("event_id must be a non-empty string no longer than 128 characters")
    run_id = validate_run_id(payload["run_id"])
    if expected_run_id is not None and run_id != expected_run_id:
        raise ContractError("run_id does not match this MQTT run namespace")
    device_id = payload["device_id"]
    if type(device_id) is not str or not device_id.strip() or len(device_id) > 64:
        raise ContractError("device_id must be a non-empty synthetic identifier")
    tank_id = payload.get("tank_id", TANK_ID)
    if tank_id != TANK_ID:
        raise ContractError("only synthetic TANK-01 is registered in this prototype")
    metric = payload["sensor_field"]
    if type(metric) is not str or metric not in METRIC_UNITS:
        raise ContractError("sensor_field must be one of: " + ", ".join(METRIC_UNITS))
    value = payload["value"]
    if type(value) not in (int, float):
        raise ContractError("value must be a finite JSON number")
    try:
        finite_value = math.isfinite(value)
    except OverflowError as exc:
        raise ContractError("value must be a finite JSON number") from exc
    if not finite_value:
        raise ContractError("value must be a finite JSON number")
    if payload["unit"] != METRIC_UNITS[metric]:
        raise ContractError(f"unit for {metric} must be {METRIC_UNITS[metric]}")
    observed_at = parse_timestamp(payload["timestamp"])
    return {
        "event_id": event_id,
        "run_id": run_id,
        "device_id": device_id,
        "tank_id": tank_id,
        "metric": metric,
        "numeric_value": float(value),
        "unit": payload["unit"],
        "observed_at": observed_at,
        "raw_event": dict(payload),
    }


def normalise_telemetry_batch(
    payload: object, expected_run_id: str | None = None
) -> list[dict[str, Any]]:
    if type(payload) is not dict:
        raise ContractError("telemetry payload must be a JSON object")
    if "sensor_field" in payload:
        return [normalise_telemetry(payload, expected_run_id)]
    compound_fields = {"pressure_kpa", "tank_level_l"}
    if compound_fields.issubset(payload):
        base = {key: payload[key] for key in ("event_id", "run_id", "device_id", "timestamp")}
        if "tank_id" in payload:
            base["tank_id"] = payload["tank_id"]
        rows = []
        for metric, field, unit in (
            ("pressure", "pressure_kpa", "kPa"),
            ("tank_level", "tank_level_l", "L"),
        ):
            event = normalise_telemetry(
                {**base, "sensor_field": metric, "value": payload[field], "unit": unit},
                expected_run_id,
            )
            event["raw_event"] = dict(payload)
            rows.append(event)
        return rows
    raise ContractError(
        "telemetry payload must contain sensor_field/value or both pressure_kpa and tank_level_l"
    )


def make_telemetry_topic(device_id: str, run_id: str | None = None) -> str:
    return f"128-354/s09/{validate_run_id(run_id or RUN_ID)}/telemetry/{device_id}"


def make_command_topic(device_id: str, run_id: str | None = None) -> str:
    return f"128-354/s09/{validate_run_id(run_id or RUN_ID)}/command/{device_id}"


def make_state_topic(device_id: str, run_id: str | None = None) -> str:
    return f"128-354/s09/{validate_run_id(run_id or RUN_ID)}/state/{device_id}"


def validate_command(payload: object, expected_run_id: str | None = None) -> dict[str, Any]:
    if type(payload) is not dict:
        raise ContractError("command payload must be a JSON object")
    required = {"command_id", "run_id", "device_id", "command", "timestamp"}
    if not required.issubset(payload):
        raise ContractError("command is missing required fields")
    command_id = payload["command_id"]
    if type(command_id) is not str or not command_id.strip() or len(command_id) > 128:
        raise ContractError("command_id must be a non-empty string")
    run_id = validate_run_id(payload["run_id"])
    if expected_run_id is not None and run_id != expected_run_id:
        raise ContractError("command run_id does not match this simulator")
    device_id = payload["device_id"]
    if type(device_id) is not str or not device_id.strip():
        raise ContractError("device_id must be a non-empty string")
    command = payload["command"]
    if type(command) is not str or command not in ACTUATOR_BY_COMMAND:
        raise ContractError("unsupported Scenario 09 command")
    parse_timestamp(payload["timestamp"])
    actuator_id, expected_state = ACTUATOR_BY_COMMAND[command]
    if device_id not in (TANK_ID, actuator_id):
        raise ContractError("command topic device_id is not the target tank or mapped actuator")
    return {
        **payload,
        "command_id": command_id,
        "run_id": run_id,
        "device_id": device_id,
        "command": command,
        "actuator_id": actuator_id,
        "expected_state": expected_state,
    }
