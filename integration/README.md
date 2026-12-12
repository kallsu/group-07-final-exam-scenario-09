# Scenario 09 — Independent MQTT Observer

## Purpose

The independent MQTT observer supports W5 (Failure and Recovery) and W6 (Reproducibility and Cost) by capturing MQTT messages for integration testing and evidence collection.

## Installation

```powershell
py -m pip install -r integration/requirements.txt
```

## Local Broker Testing

Start the Docker environment:

```powershell
docker compose up -d
```

Generate a unique run ID and start the observer:

```powershell
$runId = "g07-observer-" + (Get-Date -Format "yyyyMMdd-HHmmss")
py -u integration/mqtt_observer.py --run-id $runId --broker 127.0.0.1 --port 11883
```

## External Broker Testing

```powershell
$runId = "g07-observer-" + (Get-Date -Format "yyyyMMdd-HHmmss")
py -u integration/mqtt_observer.py --run-id $runId
```

The default external broker is `test.mosquitto.org:1883`.

## Evidence Collection

The observer subscribes to telemetry, command and state topics using QoS 1.

Captured messages are stored in `integration/logs/<run_id>.jsonl`.

Each record includes the reception timestamp, run ID, MQTT topic, QoS, retained flag, event ID and payload.

## Local Smoke Test Results

- Date: 2026-12-10
- Run ID: g07-observer-20261210-211330
- Broker: 127.0.0.1:11883
- Python: 3.15.2
- paho-mqtt: 2.2.0

| Event ID | Message type | Result |
|---|---|---|
| test-001 | Telemetry | PASS |
| test-002 | Command | PASS |
| test-003 | State | PASS |

All three distinct event IDs were successfully captured and stored.

## Failure and Recovery Observations

The external broker was reachable through TCP port 1883, but MQTT connection attempts did not receive CONNACK and encountered WinError 10054.

The observer was subsequently tested using the local Docker MQTT broker. Connection, subscriptions and message capture succeeded.

The test publisher displayed a disconnection warning, although all three messages were received and recorded by the observer.

The external broker handshake failure and publisher warning remain unresolved.

These results demonstrate local observer functionality only and do not constitute formal Scenario 09 acceptance-test results.

## Enhanced MQTT Observer — Command Correlation

The observer was extended to support command and state correlation with the Member 04 MQTT implementation.

Additional evidence fields:

- `command_id`: Identifies related command and reported-state messages.
- `broker`: Records the actual MQTT broker.
- `port`: Records the actual broker port.
- `duplicate`: Records the MQTT duplicate-delivery flag.

Additional improvements:

- Strict run ID validation.
- Verification of granted subscription QoS.
- MQTT disconnection logging.
- Removal of redundant broker configuration.

### Local Verification Results

- Date: 2026-12-12
- Run ID: g07-command-test-20261212-131140
- Broker: 127.0.0.1:11883
- Command ID: cmd-test-001
- Synthetic device: TEST-VALVE

| Verification | Result |
|---|---|
| Local MQTT connection | PASS |
| Three QoS 1 subscriptions | PASS |
| Command message capture | PASS |
| State message capture | PASS |
| Matching command IDs | PASS |
| Broker and port metadata | PASS |
| Duplicate flag recording | PASS |
| JSONL evidence storage | PASS |

Exactly two records were captured.

Evidence: `integration/logs/g07-command-test-20261212-131140.jsonl`

### Limitations

The command and state messages were published independently as synthetic test messages. This verifies message capture and identifier correlation, not actual actuator execution.

The MQTT duplicate flag does not independently establish application-level deduplication.

The publisher disconnection warning and external MQTT handshake failure remain unresolved.

Formal S09-C22 acceptance requires an authorised network command, actual actuator feedback and verification of the resulting simulated process change.