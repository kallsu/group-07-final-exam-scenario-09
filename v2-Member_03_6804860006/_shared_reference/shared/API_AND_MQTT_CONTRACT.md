# Scenario 09 shared API and MQTT contract

## Fixed by Scenario 09

- MQTT broker `test.mosquitto.org`, port `1883`, QoS 1 and UTF-8 JSON.
- Unique synthetic run ID for a run.
- Topics:
  - `128-354/s09/{run_id}/telemetry/{device_id}`
  - `128-354/s09/{run_id}/command/{device_id}`
  - `128-354/s09/{run_id}/state/{device_id}`
- Each client ID is distinct and follows `s09-{run_id}-{role}`.
- An independent observer subscribes to all three topic classes and records topic, timestamp, payload and event ID or command ID.
- Command publication and device-reported state are separate messages.

## Agreed team naming convention

- Tank: `TANK-01`.
- Metrics: `tank_level` (`L`), `oil_temperature` (`deg C`), `flow_rate` (`L/min`), `pressure` (`kPa`).
- Actuators: `INLET-01`, `COOL-01`, `PUMP-01`, `SAFETY-01`.
- Device IDs/actuator IDs are synthetic. The course fixture may use `device_id: TANK-01`; the state report also carries a distinct `actuator_id`.
- Event IDs are strings, not UUID-only. Preserve the exact fixture ID.
- Timestamps are ISO 8601 with a timezone (UTC `Z` is preferred).

## Telemetry payload

The source fixture envelope uses `sensor_field` as the metric field name. Do not rename it in one service only.

```json
{
  "event_id": "s09-trace-01",
  "run_id": "s09-group07-run-01",
  "device_id": "TANK-01",
  "tank_id": "TANK-01",
  "timestamp": "2026-12-10T03:00:00Z",
  "sensor_field": "tank_level",
  "value": 900,
  "unit": "L"
}
```

Required keys: `event_id`, `run_id`, `device_id`, `timestamp`, `sensor_field`, `value`, `unit`. `tank_id` is optional in the envelope and defaults to `TANK-01` in the current prototype. Value must be a finite JSON number, and unit must match the sensor field.

The combined S09-C09 fixture is a special compound source envelope containing `pressure_kpa` and `tank_level_l` together. The ingestor stores one raw envelope and two typed `s09_telemetry` metric rows under the same original event ID; the typed table key is `(run_id, event_id, metric)`. Do not split this fixture into different source event IDs.

## Command payload

```json
{
  "run_id": "s09-group07-run-01",
  "command_id": "<generated-command-id>",
  "device_id": "TANK-01",
  "command": "close inlet",
  "timestamp": "2026-12-10T03:00:05Z"
}
```

## Separate device state payload

```json
{
  "run_id": "s09-group07-run-01",
  "command_id": "<same-generated-command-id>",
  "device_id": "TANK-01",
  "actuator_id": "INLET-01",
  "reported_state": "closed",
  "simulated_effect": "tank level cannot increase",
  "process_values": {"tank_level": "900.0"},
  "timestamp": "2026-12-10T03:00:06Z"
}
```

The `command_id`, `run_id` and command device ID must match the original command. Only then is the command row marked `confirmed`.

## Agreed team API base (team design choice, not route list printed in the scenario)

| Method | Route | Use | Auth |
|---|---|---|---|
| GET | `/api/health` | S09 API readiness | none |
| GET | `/api/tanks` | List synthetic tanks | none |
| GET | `/api/tanks/{tank_id}/telemetry` | Latest values by metric for current run | none |
| GET | `/api/tanks/{tank_id}/balance` | Current balance and calculation inputs | none |
| GET | `/api/transactions` | Transaction list; optional `tank_id` filter | none |
| POST | `/api/transactions/receipts` | Create receipt | operator token |
| POST | `/api/transactions/dispatches` | Create dispatch | operator token |
| GET | `/api/discrepancies` | List discrepancy checks/alerts | none |
| POST | `/api/discrepancies/compare` | Create/update discrepancy check | operator token |
| POST | `/api/devices/{device_id}/commands` | Publish command, return `202 accepted` and command ID | operator token |
| GET | `/api/commands/{command_id}` | Read accepted/confirmed/failed state | none |

### Receipt/dispatch request example

```json
{"transaction_id":"TX-RECEIPT-01","tank_id":"TANK-01","volume_l":100,"event_id":"s09-rule-05"}
```

The `event_id` is optional for normal UI use; it is supplied by the fixture runner so the source event is traceable. The server generates one when omitted.

### Discrepancy request example

```json
{"transaction_id":"TX-01","registered_volume_l":100,"metered_volume_l":90,"threshold_l":5,"event_id":"s09-rule-08"}
```

### Standard error envelope

```json
{"error":{"code":"invalid_input","message":"volume_l must be a finite positive number"}}
```

S09 uses HTTP 400 for invalid input, 401 for missing/unknown token, 403 for viewer attempting an operator operation, 404 for missing records/disabled test endpoint, 409 for duplicate transaction IDs and 503 for database/MQTT unavailability. The course specifically requires safe HTTP 503 on SQL history-read failure; internal SQL, credentials and stack traces are not returned.
