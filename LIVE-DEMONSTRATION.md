# Scenario 09 — Live Demonstration Script

## 1. What to say

> Scenario 09 is an Oil Registration prototype for a simulated depot. An operator can view tank readings, register receipts and dispatches, calculate a discrepancy between metered and registered volumes, and issue controlled commands to simulated equipment. MQTT carries the messages, ingestion stores raw events, PostgreSQL stores the processed records, FastAPI exposes the system, and a responsive browser dashboard presents the results.

The prototype uses only synthetic tanks, devices and transaction IDs. It does not represent real company, financial or pipeline data.

## 2. Recommended demo length

Use the 10-minute version for a classroom or panel demonstration:

| Time | Demonstration |
| ---: | --- |
| 0:00-1:00 | Open the architecture and start the stack |
| 1:00-3:00 | Show a live tank reading |
| 3:00-5:00 | Register a receipt and dispatch |
| 5:00-7:00 | Calculate a discrepancy |
| 7:00-9:00 | Confirm a remote actuator command |
| 9:00-10:00 | Explain evidence, reset and safety |

## 3. Before the presentation

Requirements:

- Docker Desktop or Docker Engine with Docker Compose v2
- A terminal
- A modern browser
- A 390-pixel browser viewport for the mobile view

From the repository root:

```sh
cp .env.s09.example .env.s09
```

Edit `.env.s09` using a unique run ID and private random tokens:

```dotenv
S09_RUN_ID=replace-with-a-unique-synthetic-id
S09_OPERATOR_TOKEN=replace-with-a-random-operator-token
S09_VIEWER_TOKEN=replace-with-a-different-random-viewer-token
S09_ENABLE_FAULT_INJECTION=false
```

Start the local-broker stack:

```sh
docker compose --env-file .env.s09 up --build --wait
docker compose ps
```

Keep the private operator token out of the terminal history, MQTT messages and screenshots. Use only the page to enter the token.

Open:

- S09 dashboard: http://127.0.0.1:18080/s09.html
- S09 API health: http://127.0.0.1:18080/api/health
- Baseline dashboard: http://127.0.0.1:18080/

In two terminals, load the environment:

```sh
set -a
. ./.env.s09
set +a
```

Terminal 1 starts an independent MQTT observer:

```sh
docker compose --env-file .env.s09 exec s09-api python -m s09.observer
```

Terminal 2 runs the fixture commands.

## 4. Demonstration: end-to-end reading

### Present

> The first check verifies one value across the broker, raw storage, processed storage and browser.

Reset the synthetic run first:

```sh
docker compose --env-file .env.s09 exec -T s09-api \
  python -m s09.reset_run --run-id "$S09_RUN_ID"
docker compose --env-file .env.s09 restart s09-simulator
```

Publish fixture `S09-C20`:

```sh
S09_MQTT_HOST=127.0.0.1 S09_MQTT_PORT=11883 \
S09_API_BASE=http://127.0.0.1:18080 \
python -m s09.run_case S09-C20
```

Expected fixture event:

- Event ID: `s09-trace-01`
- Device: `TANK-01`
- Metric: `tank_level`
- Value: `900`
- Unit: `L`

In the browser:

1. Enter the operator token.
2. Click **Refresh**.
3. Show the tank reading card.
4. Use browser device emulation at 390 CSS pixels.

Expected observation: one reading for event `s09-trace-01`, value `900 L`.

Show the independent observer line for the telemetry topic. The observer terminal and browser should contain the same event ID and value.

## 5. Demonstration: raw and SQL evidence

Run both read-only SQL queries.

Raw row:

```sh
docker compose --env-file .env.s09 exec -T postgres \
  psql -v ON_ERROR_STOP=1 -U telemetry -d telemetry \
  -v run_id="$S09_RUN_ID" -v event_id=s09-trace-01 <<'SQL'
SELECT event_id, device_id, observed_at, raw_payload
FROM s09_raw_events
WHERE run_id = :'run_id' AND event_id = :'event_id';
SQL
```

Processed SQL row:

```sh
docker compose --env-file .env.s09 exec -T postgres \
  psql -v ON_ERROR_STOP=1 -U telemetry -d telemetry \
  -v run_id="$S09_RUN_ID" -v event_id=s09-trace-01 <<'SQL'
SELECT event_id, metric, numeric_value, unit, status, observed_at
FROM s09_telemetry
WHERE run_id = :'run_id' AND event_id = :'event_id'
ORDER BY metric;
SQL
```

Say:

> The source event ID connects four views: MQTT, raw JSON storage, typed SQL and the 390-pixel browser interface.

## 6. Demonstration: receipt and dispatch

Reset the run before this stateful sequence.

```sh
docker compose --env-file .env.s09 exec -T s09-api \
  python -m s09.reset_run --run-id "$S09_RUN_ID"
docker compose --env-file .env.s09 restart s09-simulator
```

Reload `/s09.html` and enter the operator token again.

### Receipt

In **Register a receipt**:

- Transaction ID: `TX-RECEIPT-01`
- Volume: `100`
- Click **Register receipt**

Expected: receipt `100 L`, transaction status in the history table, and a source event ID.

For the repeatable fixture runner, also demonstrate:

```sh
S09_MQTT_HOST=127.0.0.1 S09_MQTT_PORT=11883 \
S09_API_BASE=http://127.0.0.1:18080 \
python -m s09.run_case S09-C05
```

### Dispatch and balance

In **Register a dispatch**:

- Transaction ID: `TX-DISPATCH-01`
- Volume: `50`
- Click **Register dispatch**

Then show **Tank balance**.

Expected calculation:

```text
500 L opening + 100 L receipt - 50 L dispatch = 550 L
```

The balance panel should show `550 L`, with `Opening: 500 L`, `Receipts: 100 L` and `Dispatches: 50 L`.

Repeatable fixture command:

```sh
S09_MQTT_HOST=127.0.0.1 S09_MQTT_PORT=11883 \
S09_API_BASE=http://127.0.0.1:18080 \
python -m s09.run_case S09-C06
```

## 7. Demonstration: discrepancy alert

In **Compare a transfer**:

- Transaction ID: `TX-01`
- Registered volume: `100`
- Metered volume: `90`
- Threshold: `5`
- Click **Calculate discrepancy**

Expected:

- Difference: `10 L`
- Alert: `ALERT`
- Because `10 L > 5 L`

Repeatable fixture command:

```sh
S09_MQTT_HOST=127.0.0.1 S09_MQTT_PORT=11883 \
S09_API_BASE=http://127.0.0.1:18080 \
python -m s09.run_case S09-C08
```

Say:

> The discrepancy is calculated without changing the registered or metered volumes. It is a reconciliation alert, not an automatic correction.

## 8. Demonstration: remote command confirmation

Before this part, select a suitable initial condition:

```sh
S09_MQTT_HOST=127.0.0.1 S09_MQTT_PORT=11883 \
S09_API_BASE=http://127.0.0.1:18080 \
python -m s09.run_case S09-C20
```

In the browser **Remote equipment controls**:

1. Enter the operator token.
2. Click **Close inlet**.
3. Wait for the confirmation message.

The page distinguishes command acceptance from actual confirmation:

- API accepted: command ID was published.
- Confirmed: the separate simulator state report matched the command.

Expected:

- Actuator: `INLET-01`
- Reported state: `closed`
- Effect: inlet closure prevents the tank level from increasing

Repeatable command:

```sh
S09_MQTT_HOST=127.0.0.1 S09_MQTT_PORT=11883 \
S09_API_BASE=http://127.0.0.1:18080 \
python -m s09.run_case S09-C01
```

Explain that the MQTT observer should show both the command topic and the separate state topic. The browser confirmation also polls `GET /api/commands/{command_id}`.

## 9. Optional 90-second duplicate recovery demonstration

Only use this if the audience has time and the system is in a clean state.

Reset and publish one event twice:

```sh
docker compose --env-file .env.s09 exec -T s09-api \
  python -m s09.reset_run --run-id "$S09_RUN_ID"

S09_MQTT_HOST=127.0.0.1 S09_MQTT_PORT=11883 \
S09_API_BASE=http://127.0.0.1:18080 \
python -m s09.run_case S09-C23
```

Expected:

- MQTT may receive two deliveries.
- Raw storage contains exactly one record.
- SQL storage contains exactly one record.
- A duplicate does not create an additional process effect.

This is the appropriate evidence boundary. The MQTT duplicate flag alone does not prove application-level deduplication.

## 10. Failure demonstration backup

Keep fault injection disabled for normal demonstrations.

For the SQL-write-failure case:

```sh
# Edit .env.s09: S09_ENABLE_FAULT_INJECTION=true
docker compose --env-file .env.s09 up -d --force-recreate s09-api

S09_MQTT_HOST=127.0.0.1 S09_MQTT_PORT=11883 \
S09_API_BASE=http://127.0.0.1:18080 \
python -m s09.run_case S09-C24
```

Expected distinction:

- Failed ID `s09-failure-02`: raw event present, SQL row absent.
- Fresh post-restore ID: one raw row and one SQL row.

Restore normal operation immediately:

```sh
# Edit .env.s09 back to S09_ENABLE_FAULT_INJECTION=false
docker compose --env-file .env.s09 up -d --force-recreate s09-api
```

Do not claim automatic retry or replay unless the guide records an explicit replay command. For invalid numeric data, `S09-C25` must show rejection with neither raw nor SQL evidence.

## 11. Architecture explanation

Use this short diagram:

```text
Browser / operator
        |
      HTTP
        v
FastAPI S09 API ────── MQTT commands ─────> Tank simulator
        |                                        |
        |                                  state report
        v                                        |
PostgreSQL <──── S09 ingestion <── MQTT telemetry
        ^
        |
     raw evidence
```

The key boundaries are:

- **MQTT**: independent transport observation
- **Ingestion**: accepts and stores raw event data
- **PostgreSQL**: stores typed readings and transactions
- **Simulator**: applies commands and reports separate state
- **FastAPI**: provides safe API results
- **Browser**: presents the operator workflow

## 12. Close

Recommended closing statement:

> The prototype demonstrates the complete route from synthetic operator action to device state and evidence. It also keeps failure boundaries visible: raw and SQL results can differ, commands require a separate state report, and recovery must be documented instead of assumed.

Finish by:

```sh
docker compose --env-file .env.s09 down
```

For a disposable database run:

```sh
docker compose -p s09-live-demo --env-file .env.s09 down --volumes
```

Only use the volume-removal form when you intend to erase that demo project's PostgreSQL data.

## 13. Evidence checklist

Capture these items for the final report:

- [ ] Docker service status
- [ ] Independent MQTT telemetry observation
- [ ] MQTT command and state reports
- [ ] Raw SQL row
- [ ] Processed SQL row
- [ ] Browser screenshot at 390 CSS pixels
- [ ] Receipt and transaction history
- [ ] Balance `550 L`
- [ ] Discrepancy alert `10 L > 5 L`
- [ ] Command ID and confirmed actuator state
- [ ] Reset procedure and rerun result
- [ ] Any public-broker limitation or external connection failure

Do not record operator or viewer tokens in screenshots, files or evidence logs.
