# Sai Thit Swan Thu — Demonstration Guide

**Student ID:** 6804860018  
**Role:** W1 — simulated devices, rules and gateway; F-01 lead  
**Your demonstrations:** assist with C20; lead C01, C09 and F-01; test the
level boundary.

The full team script is in [BROWSER-DEMONSTRATION-GUIDE.md](../BROWSER-DEMONSTRATION-GUIDE.md).

## Before your turn

1. Ask Phone to start the stack using the team guide and open
   <http://127.0.0.1:18080/s09.html>.
2. Ask the operator to enter the private token under **Operator access**.
   Never display or share the token, or use real tank data.
3. Before each fixed case, make sure Phone has saved the previous evidence.
   Click **Reset this run**, choose **OK**, and wait for the reset message.
   This removes the configured run's S09 data; do not reset a shared run.
4. After a case, open **Observed evidence**, click **Download evidence**, and
   rename the downloaded `s09-observed-evidence.txt` to the suggested name.
   Phone coordinates evidence collection.

## 1. Assist Aung: phone reading

**US-01 · AC-01 · S09-C20 · S09-R20 · S09-X20**

1. Aung resets the run and selects **US-01 · C20 · Phone reading and trace**
   under **User story or failure**.
2. Aung clicks **Run selected case** and waits for **Case completed**.
3. Aung opens **Observed evidence**. Point to `s09-trace-01` under
   `observations`, `raw`, and `sql`: `tank_level` is `900 L` and
   `inlet_closed` is true.
4. Aung clicks **Live tank** and shows the reading at a 390 px browser width.
   If a newer periodic reading replaces the card, show the event in the evidence
   panel instead.
5. Explain: “The simulator publishes a synthetic reading over MQTT, and the same
   event ID connects the observation, raw record, typed SQL and browser.”
6. Ask Phone to click **Download evidence** and save `C20-run1.txt`.

The reading's `inlet_closed` status is not, by itself, a confirmed command.

## 2. Lead: high tank level and inlet valve

**US-02 · AC-02 · S09-C01 · S09-R01 · S09-X01**

1. Click **Reset this run**, choose **OK**, and wait for reset.
2. Under **User story or failure**, select
   **US-02 · C01 · High tank level / inlet**.
3. Click **Run selected case** and wait for **Case completed**. The page
   publishes the fixture and sends the command automatically.
4. Open **Observed evidence** and show event `s09-event-01` at `900 L`.
5. Under `commands`, show `INLET-01` reporting `closed`. Under `clamped`, show
   that an attempted increase to 950 L leaves the actual level at **900 L**.
6. Ask Phone to click **Download evidence** and save `C01-run1.txt`.

Say: “Closing the simulated inlet prevents the tank level from increasing.”

### Level boundary

1. Click **Reset this run**, choose **OK**, then expand
   **Test an adjacent boundary**.
2. Select **Tank level (L)** under **Reading**. Enter `899` in **Value** and
   click **Publish boundary reading**.
3. Open **Observed evidence** and show the SQL status `normal`. Download and
   rename the evidence `level-899.txt`.
4. Reset the run again. Select **Tank level (L)**, enter `900`, and click
   **Publish boundary reading**.
5. Show SQL status `inlet_closed`. Download and rename the evidence
   `level-900.txt`.

The boundary form publishes a reading; it does not automatically command the
valve. If demonstrating a manual command, click **Controls**, then **Close
inlet**, and wait for a separate confirmation.

## 3. Lead with Aung: combined safety interlock

**US-02 · AC-06 · S09-C09 · S09-R09 · S09-X09**

1. Click **Reset this run**, choose **OK**, and wait for reset.
2. Select **US-02 · C09 · Combined safety interlock**.
3. Click **Run selected case** and wait for completion.
4. Open **Observed evidence** and show `s09-rule-09` with
   `tank_level_l: 900` and `pressure_kpa: 310`, plus both typed SQL readings.
5. Ask Aung to show the two `commands`: `INLET-01` and `SAFETY-01` both report
   `closed`, and `updated_reading` shows flow at `0 L/min`.
6. Ask Phone to download and save `C09-run1.txt`.

Say: “Both unsafe conditions are present; the two simulated valves close and
transfer flow stops.”

## 4. Lead failure F-01: duplicate delivery

**US-06 · AC-13 · S09-C23 · S09-R23 · S09-X23**

1. Click **Reset this run**, choose **OK**, and wait for reset.
2. Select **F-01 · C23 · Duplicate delivery** and click **Run selected case**.
3. Open **Observed evidence**. Show two MQTT `observations` with the same ID
   `s09-failure-01`, one `raw` record, one `sql` row and a `duplicate` trace.
4. Explain: “The duplicate is recorded, but it does not create a second
   processing effect.”
5. Ask Phone to click **Download evidence** and save `F01-run1.txt`.
6. Reset the run, confirm **OK**, rerun **F-01 · C23 · Duplicate delivery**, and
   compare the observed results. Download and save `F01-run2.txt`.

## Before handing over

- Report any failure or timeout as observed; do not claim a pass.
- The default broker is local practice. Formal evidence requires the configured
  public broker; a failed connection is blocked, not passed.
- The browser evidence does not include every required service log or formal
  group record. Ask Phone to collect the missing evidence separately.
