# Aung Pyae Sone — Demonstration Guide

**Student ID:** 6704864036  
**Role:** W4 — dashboard, API and remote control; F-04 lead  
**Your demonstrations:** C20, C04, C22 and F-04; assist Sai with C09.

The full team script is in [BROWSER-DEMONSTRATION-GUIDE.md](../BROWSER-DEMONSTRATION-GUIDE.md).

## Before your turn

1. Ask Phone to start the stack and open
   <http://127.0.0.1:18080/s09.html>.
2. Enter the private operator token under **Operator access**, without showing
   it to the audience. Use synthetic data only.
3. Before each case, ask Phone to save the previous evidence, then click
   **Reset this run**, choose **OK**, and wait for reset. Do not reset a shared run.
4. After each case, open **Observed evidence** and click **Download evidence**.
   Rename the downloaded `s09-observed-evidence.txt` to the suggested filename.

## 1. Phone reading and source trace

**US-01 · AC-01 · S09-C20 · S09-R20 · S09-X20**

1. Click **Reset this run**, choose **OK**, and wait for reset.
2. Under **User story or failure**, select
   **US-01 · C20 · Phone reading and trace**.
3. Click **Run selected case** and wait for **Case completed**. The page
   publishes `s09-trace-01` automatically.
4. Open **Observed evidence**. Show `s09-trace-01` in the MQTT `observations`,
   `raw` record and `sql` row, with `numeric_value: 900`, `unit: L` and
   `inlet_closed: true`.
5. Click **Live tank**. In the browser's responsive/device mode, set the
   viewport to **390 CSS pixels** and show the `tank_level` card.
6. If a later periodic reading replaces the card, show `s09-trace-01` in
   **Observed evidence** rather than claiming the new card is the same event.
7. Ask Sai to explain the MQTT path. Ask Phone to download `C20-run1.txt`.

The reading's `inlet_closed` status is not itself a confirmed actuator command.
The default site is loopback-only; a physical phone needs a separately secured
network configuration.

## 2. High pressure and safety shut-off

**US-02 · AC-05 · S09-C04 · S09-R04 · S09-X04**

1. Click **Reset this run**, choose **OK**, and wait for reset.
2. Select **US-02 · C04 · High pressure / shut-off**.
3. Click **Run selected case** and wait for completion.
4. Open **Observed evidence**. Show `s09-event-04` at `310 kPa`,
   `SAFETY-01` reporting `closed`, and `updated_reading` at `0 L/min`.
5. Ask Phone to click **Download evidence** and save `C04-run1.txt`.

Say: “The separate device report confirms that the simulated safety valve
closed; the resulting transfer flow is zero.”

### Pressure boundary

1. Reset the run, confirm **OK**, and expand **Test an adjacent boundary**.
2. Under **Reading**, select **Pressure (kPa)**. Enter `300` in **Value** and
   click **Publish boundary reading**.
3. Open **Observed evidence** and show SQL status `normal`. Download and save
   `pressure-300.txt`.
4. Reset the run. Select **Pressure (kPa)**, enter `301`, and click **Publish
   boundary reading**.
5. Show SQL status `safety_valve_close_required`. Download
   `pressure-301.txt`.

The boundary form only publishes a reading. To show a separate manual command,
click **Controls**, then **Close safety valve**, and wait for confirmation.

## 3. Assist Sai: combined safety interlock

**US-02 · AC-06 · S09-C09 · S09-R09 · S09-X09**

1. Sai clicks **Reset this run**, chooses **OK**, and waits for reset.
2. Sai selects **US-02 · C09 · Combined safety interlock** and clicks
   **Run selected case**.
3. In **Observed evidence**, show `s09-rule-09` with level `900 L` and pressure
   `310 kPa`.
4. Show both entries under `commands`: `INLET-01` and `SAFETY-01` report
   `closed`. Show `updated_reading` with flow `0 L/min`.
5. Ask Phone to download `C09-run1.txt`.

## 4. Confirm a remote command

**US-05 · AC-11 · S09-C22 · S09-R22 · S09-X22**

1. Click **Reset this run**, choose **OK**, and wait for reset.
2. Select **US-05 · C22 · Command confirmation**.
3. Click **Run selected case** and wait for **Case completed**.
4. Open **Observed evidence**. Under `command`, show `INLET-01`,
   `state: confirmed` and `reported_state: closed`.
5. Under `broker`, show the MQTT command and separate state messages. Point to
   their matching `command_id`.
6. Under `initial` and `clamped`, show the initial 900 L and the attempted
   950 L increase held at 900 L. The page supplies the derived IDs
   `s09-command-01-initial` and `s09-command-01-attempt-clamped`.
7. Ask Phone to download `C22-run1.txt`.

Say: “An accepted request is not confirmation. The matching state report and
clamped reading show the simulated response.”

## 5. Failure F-04: SQL read failure and recovery

**US-06 · AC-16 · S09-C26 · S09-R26 · S09-X26**

1. Click **Reset this run**, choose **OK**, and wait for reset.
2. Select **F-04 · C26 · SQL read failure and recovery**.
3. Click **Run selected case** and wait for completion.
4. Open **Observed evidence**. Under `evidence`, show raw and SQL rows for
   `s09-failure-04`.
5. Show `read_failure` with the safe HTTP `503` message. Then show
   `read_after_recovery` with the same event ID.
6. Ask Phone to download `F04-run1.txt`.
7. Reset the run, confirm **OK**, repeat steps 2–5, and ask Phone to download
   `F04-run2.txt`.

Say: “We injected a one-request failure at the API's SQL read boundary; after
the injection, the same event can be read.” PostgreSQL was **not stopped** and
this does not prove a database restart.

## Before handing over

Do not describe a timeout or missing state report as success. Local-broker
practice does not prove public-broker assessment. Phone collects service logs
and formal evidence not fully provided by the browser.
