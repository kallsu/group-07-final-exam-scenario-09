# Zay Yan Linn Htet — Demonstration Guide

**Student ID:** 6804860016  
**Role:** W2 — MQTT ingestion and raw storage; F-02 lead  
**Your demonstrations:** C02, the temperature boundary and F-02.

The full team script is in [BROWSER-DEMONSTRATION-GUIDE.md](../BROWSER-DEMONSTRATION-GUIDE.md).

## Before your turn

1. Ask Phone to start the stack and open
   <http://127.0.0.1:18080/s09.html>.
2. Ask the operator to enter the private token under **Operator access**. Use
   only synthetic data and do not display the token.
3. Before resetting, ask Phone to save the previous presenter's evidence. Click
   **Reset this run**, choose **OK**, and wait for the reset message. Do not
   reset a shared run.
4. After each case, open **Observed evidence** and click **Download evidence**.
   Rename the downloaded `s09-observed-evidence.txt` to the suggested filename.

## 1. High temperature and cooling

**US-02 · AC-03 · S09-C02 · S09-R02 · S09-X02**

1. Click **Reset this run**, choose **OK**, and wait for reset.
2. Under **User story or failure**, select
   **US-02 · C02 · High temperature / cooling**.
3. Click **Run selected case** and wait for **Case completed**. The page
   publishes the fixture and issues the cooling command automatically.
4. Open **Observed evidence**. Under `sent` and `observations`, show event
   `s09-event-02` with the initial value `42 deg C`.
5. Show the matching `raw` event, the typed `sql` row and the separate command
   report: `COOL-01` is `on`.
6. Show `updated_reading` at `40 deg C`. Click **Live tank** to show
   **oil_temperature**, if the same reading is still visible.
7. Ask Phone to click **Download evidence** and save `C02-run1.txt`.

Say: “The independent observer sees the MQTT event, ingestion stores the raw
payload, and the simulator reports cooling with a 2 °C reduction.”

## 2. Temperature boundary

1. Click **Reset this run**, choose **OK**, and wait for reset.
2. Expand **Test an adjacent boundary**.
3. Under **Reading**, select **Oil temperature (deg C)**.
4. Enter `40` in **Value**, then click **Publish boundary reading**.
5. Open **Observed evidence** and show the typed SQL status `normal`. Download
   and rename the evidence `temperature-40.txt`.
6. Reset the run and repeat with **Oil temperature (deg C)** and **Value** `41`.
7. Show status `cooling_required`. Download and rename the evidence
   `temperature-41.txt`.

The boundary form only publishes a reading; it does not automatically command
the cooler. To demonstrate a separate manual command, click **Controls**, then
**Cool**, and wait for a confirmed device report.

## 3. Failure F-02: SQL write failure and recovery

**US-06 · AC-14 · S09-C24 · S09-R24 · S09-X24**

1. Click **Reset this run**, choose **OK**, and wait for reset.
2. Under **User story or failure**, select
   **F-02 · C24 · SQL write failure and recovery**.
3. Click **Run selected case**. The page arms and consumes the one-shot write
   fault, publishes the failed event and then publishes a fresh event.
4. Wait for completion and open **Observed evidence**.
5. Under `evidence`, show `s09-failure-02`: an MQTT observation and `raw`
   record exist, `sql` is empty, and `trace` records a failed persistence step.
6. Under `fresh`, show `s09-failure-02-fresh` with one raw and one SQL row.
7. Under `failed_after_recovery`, show the original failed event still has no
   SQL row.
8. Ask Phone to download and save `F02-run1.txt`.
9. Click **Reset this run**, choose **OK**, repeat steps 2–7, and ask Phone to
   download and save `F02-run2.txt`.

Say: “The raw event survived the injected typed-write failure. A fresh event
proves writes resumed; it does not prove that the original event was replayed.”
The original is **missed** unless explicit replay is performed and verified.

## Before handing over

- Report errors or timeouts rather than claiming success.
- A local broker run is practice; the assessed broker is `test.mosquitto.org`.
  If it cannot connect, record the public-broker case as blocked.
- Phone collects service status, logs and other assessment evidence not shown
  in the browser. Do not send tokens or real data over MQTT.
