# Scenario 09 — Synthetic Fixture Runner

## Author

- Name: Phone Myat Htut
- Student ID: 6704864004
- Workstreams: W5 and W6

## Purpose

The fixture runner prepares repeatable synthetic test inputs from the original `fixtures/scenario-cases.yml` file.

It supports scoped run IDs, event IDs, dry-run previews, optional MQTT publishing and explicitly selected derived fixtures.

The original fixture file is not modified.

## Installation

```powershell
py -m pip install -r integration/requirements.txt
```

## List Available Fixtures

```powershell
py integration/fixture_runner.py --list
```

## Generate a Run ID

```powershell
$runId = "g07-s09-" + (Get-Date -Format "yyyyMMdd-HHmmss")
```

## Dry-Run Preview

```powershell
py integration/fixture_runner.py --fixture S09-X20 --run-id $runId
```

Dry-run mode displays the generated MQTT topic, payload and expected results without publishing a message.

## Local MQTT Publishing

Start the independent observer in Terminal 1:

```powershell
py -u integration/mqtt_observer.py --run-id $runId --broker 127.0.0.1 --port 11883
```

In Terminal 2, assign the same run ID and execute:

```powershell
py integration/fixture_runner.py --fixture S09-X20 --run-id $runId --publish
```

The local broker is the default publishing destination.

Verify the captured evidence:

```powershell
Get-Content "integration/logs/$runId.jsonl"
```

## External Broker Publishing

For approved formal integration runs:

```powershell
py integration/fixture_runner.py --fixture S09-X20 --run-id $runId --publish --broker test.mosquitto.org --port 1883
```

The external broker connection remains unverified.

## Derived Fixture Variants

C21 describes a missing numeric value, while X21 supplies an invalid string.

Preview the missing-value variant:

```powershell
py integration/fixture_runner.py --fixture S09-X21 --run-id $runId --variant missing-value
```

C25 requires an invalid numeric field, while X25 supplies the valid number 900.

Preview the invalid-value variant:

```powershell
py integration/fixture_runner.py --fixture S09-X25 --run-id $runId --variant invalid-value
```

Derived fixture publishing requires the explicit `--allow-derived` option and prior team agreement.

The option is a command-line safeguard, not proof of team approval.

## Safeguards

- Dry-run mode is enabled by default.
- Publishing requires the explicit `--publish` option.
- Run IDs accept only letters, numbers, hyphens and underscores.
- Derived fixture publishing requires explicit permission.
- Cost-comparison fixtures cannot be published.
- The local broker is the default destination.
- Original fixture data is preserved.

## Local Verification Results

Date: 2026-12-11

Run ID: g07-fixture-smoke-20261211-203859

Broker: 127.0.0.1:11883

| Verification | Result |
|---|---|
| Load 18 original fixtures | PASS |
| Python syntax validation | PASS |
| Valid telemetry generation | PASS |
| Missing-value variant | PASS |
| Invalid-value variant | PASS |
| X20 MQTT message delivery | PASS |
| JSONL evidence storage | PASS |
| Derived publishing safeguard | PASS |
| Invalid run ID rejection | PASS |
| Cost fixture publishing rejection | PASS |

Observed telemetry:

- Device: TANK-01
- Sensor field: tank_level
- Value: 900
- Unit: L
- QoS: 1
- Event ID: g07-fixture-smoke-20261211-203859-s09-trace-01

Evidence file:

`integration/logs/g07-fixture-smoke-20261211-203859.jsonl`

The evidence file contained exactly one record before and after the three safeguard tests.

## Known Limitations

The publisher displayed a disconnection warning, although the independent observer confirmed successful message delivery.

The exact cause of the warning remains unresolved.

External MQTT connectivity remains unverified.

Run ID and event ID scoping conventions require team confirmation.

The runner preserves original fixture timestamps. The integrated system's handling of those timestamps must be verified.

Direct MQTT publishing verifies transport functionality but does not replace the required simulator injection interface.

Failure injection, database verification, actuator effects and dashboard verification require the integrated team implementation.

Expected results displayed by the runner are fixture definitions, not observed acceptance-test results.

No formal Scenario 09 acceptance test is claimed as passed.

## References

- fixtures/scenario-cases.yml
- integration/TEST_PLAN.md
- integration/FAILURE_RUNBOOK.md
- integration/mqtt_observer.py