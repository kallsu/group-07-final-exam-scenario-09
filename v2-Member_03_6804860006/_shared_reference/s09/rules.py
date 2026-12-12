"""Deterministic Scenario 09 business rules; safe to unit-test without services."""
from __future__ import annotations
from decimal import Decimal, InvalidOperation
from typing import Any


class RuleError(ValueError):
    pass


def _number(value: object, field: str) -> Decimal:
    if type(value) not in (int, float, Decimal):
        raise RuleError(f"{field} must be numeric")
    try:
        result = Decimal(str(value))
    except InvalidOperation as exc:
        raise RuleError(f"{field} must be numeric") from exc
    if not result.is_finite():
        raise RuleError(f"{field} must be finite")
    return result


def tank_balance(opening_l: object, receipts_l: object, dispatches_l: object) -> Decimal:
    opening = _number(opening_l, "opening_l")
    receipts = _number(receipts_l, "receipts_l")
    dispatches = _number(dispatches_l, "dispatches_l")
    if min(opening, receipts, dispatches) < 0:
        raise RuleError("volumes cannot be negative")
    balance = opening + receipts - dispatches
    if balance < 0:
        raise RuleError("dispatches cannot exceed available tank volume")
    return balance


def discrepancy(registered_l: object, metered_l: object, threshold_l: object) -> dict[str, Any]:
    registered = _number(registered_l, "registered_volume_l")
    metered = _number(metered_l, "metered_volume_l")
    threshold = _number(threshold_l, "threshold_l")
    if min(registered, metered, threshold) < 0:
        raise RuleError("registered, metered and threshold volumes cannot be negative")
    difference = abs(registered - metered)
    return {
        "registered_volume_l": registered,
        "metered_volume_l": metered,
        "threshold_l": threshold,
        "difference_l": difference,
        "alert": difference > threshold,
    }


def evaluate_tank_rules(readings: dict[str, object]) -> dict[str, Any]:
    """Return required actuator states and simulated process effects.

    The conditions are strict exactly as specified: >=900 L, >40 deg C,
    <20 L/min and >300 kPa.
    """
    result: dict[str, Any] = {"actuators": {}, "effects": {}, "status": []}
    level = _number(readings.get("tank_level", 0), "tank_level")
    temperature = _number(readings.get("oil_temperature", 0), "oil_temperature")
    flow = _number(readings.get("flow_rate", 0), "flow_rate")
    pressure = _number(readings.get("pressure", 0), "pressure")

    if level >= Decimal("900"):
        result["actuators"]["INLET-01"] = "closed"
        result["effects"]["tank_level"] = level
        result["status"].append("inlet_closed")

    if temperature > Decimal("40"):
        result["actuators"]["COOL-01"] = "on"
        result["effects"]["oil_temperature"] = temperature - Decimal("2")
        result["status"].append("cooling_on")

    if flow < Decimal("20"):
        result["actuators"]["PUMP-01"] = "high"
        result["effects"]["flow_rate"] = Decimal("20")
        result["status"].append("pump_high")

    if pressure > Decimal("300"):
        result["actuators"]["SAFETY-01"] = "closed"
        result["effects"]["flow_rate"] = Decimal("0")
        result["status"].append("safety_valve_closed")

    if level >= Decimal("900") and pressure > Decimal("300"):
        result["status"].append("combined_safety")
    return result


def apply_command(command: str, readings: dict[str, object]) -> dict[str, Any]:
    """Apply one authorised simulated command and return state/effect details."""
    command = command.strip().lower()
    current = dict(readings)
    if command in ("close_inlet", "close inlet"):
        current["inlet_closed"] = True
        return {"actuator_id": "INLET-01", "reported_state": "closed",
                "simulated_effect": "tank level cannot increase", "readings": current}
    if command == "cool":
        before = _number(current.get("oil_temperature", 30), "oil_temperature")
        current["oil_temperature"] = before - Decimal("2")
        return {"actuator_id": "COOL-01", "reported_state": "on",
                "simulated_effect": "oil temperature falls by 2 deg C", "readings": current}
    if command in ("increase_pump_speed", "increase pump speed"):
        current["flow_rate"] = Decimal("20")
        return {"actuator_id": "PUMP-01", "reported_state": "high",
                "simulated_effect": "flow rises to 20 L/min", "readings": current}
    if command in ("close_safety_valve", "close safety valve"):
        current["safety_valve_closed"] = True
        current["flow_rate"] = Decimal("0")
        return {"actuator_id": "SAFETY-01", "reported_state": "closed",
                "simulated_effect": "transfer flow becomes 0 L/min", "readings": current}
    raise RuleError("unsupported command")
