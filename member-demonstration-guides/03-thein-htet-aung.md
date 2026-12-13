# Thein Htet Aung — Demonstration Guide

**Student ID:** 6804860006  
**Role:** W3 — processing and SQL; US-03 lead, US-04 storage support, F-03 lead  
**Your demonstrations:** C03, C05–C08, their boundaries and F-03.

The full team script is in [BROWSER-DEMONSTRATION-GUIDE.md](../BROWSER-DEMONSTRATION-GUIDE.md).

## Before your turn

1. Ask Phone to start the stack and open
   <http://127.0.0.1:18080/s09.html>. Enter the operator token privately under
   **Operator access**.
2. Use synthetic data only. Before each case, ask Phone to save the previous
   evidence, then click **Reset this run**, choose **OK**, and wait for reset.
   Never reset a shared run.
3. After each guided case, open **Observed evidence** and click **Download
   evidence**. Rename the downloaded `s09-observed-evidence.txt` before the next
   download. Phone coordinates evidence collection.

## 1. Low flow and pump speed

**US-02 · AC-04 · S09-C03 · S09-R03 · S09-X03**

1. Click **Reset this run**, then **OK**, and wait for reset.
2. Select **US-02 · C03 · Low flow / pump** under **User story or failure**.
3. Click **Run selected case** and wait for **Case completed**.
4. Open **Observed evidence**. Show event `s09-event-03` at `15 L/min`,
   `PUMP-01` reporting `high`, and `updated_reading` at `20 L/min`.
5. Ask Phone to download the evidence as `C03-run1.txt`.

Say: “The SQL reading and the separate pump state report show flow reaching its
20 L/min target.”

### Flow boundary

1. Reset the run, confirm **OK**, and expand **Test an adjacent boundary**.
2. Under **Reading**, select **Flow (L/min)**. Enter `19` in **Value** and
   click **Publish boundary reading**.
3. Show the SQL status `pump_increase_required` under **Observed evidence**.
   Download and save `flow-19.txt`.
4. Reset again, select **Flow (L/min)**, enter `20`, and click **Publish boundary
   reading**. Show status `normal`; download `flow-20.txt`.

The form publishes a reading only; it does not automatically issue a command.

## 2. Receipt

**US-03 · AC-07 · S09-C05 · S09-R05 · S09-X05**

1. Click **Reset this run**, then **OK**, and wait for reset.
2. Select **US-03 · C05 · Receipt** and click **Run selected case**.
3. Wait for completion. Open **Observed evidence** and show
   `s09-rule-05`, `TX-RECEIPT-01`, receipt, `100 L` and status `registered`.
4. Click **Movements** and scroll to **Transaction history**. Show the same
   transaction and event ID.
5. Ask Phone to download `C05-run1.txt`.

The guided case creates the ID automatically. Do not register it manually first.

## 3. Storage balance

**US-03 · AC-08 · S09-C06 · S09-R06 · S09-X06**

1. Reset the run and confirm **OK**. C06 requires a clean 500 L opening balance.
2. Select **US-03 · C06 · Storage balance** and click **Run selected case**.
3. In **Observed evidence**, show `s09-rule-06`, receipt
   `TX-C06-RECEIPT`, dispatch `TX-C06-DISPATCH` and the `550 L` result.
4. Click **Movements** and show **Tank balance**: `500 + 100 − 50 = 550 L`.
5. Ask Phone to download `C06-run1.txt`.

## 4. Authorised dispatch

**US-03 · AC-09 · S09-C07 · S09-R07 · S09-X07**

1. Reset the run and confirm **OK**.
2. Select **US-03 · C07 · Dispatch** and click **Run selected case**.
3. In **Observed evidence**, show `s09-rule-07` and `TX-DISPATCH-01`:
   dispatch, `50 L`, `registered`.
4. Scroll to **Transaction history** and show the same transaction. Ask Phone
   to download `C07-run1.txt`.

## 5. Discrepancy alert

**US-04 · AC-10 · S09-C08 · S09-R08 · S09-X08**

1. Reset the run and confirm **OK**.
2. Select **US-04 · C08 · Discrepancy alert** and click **Run selected case**.
3. In **Observed evidence**, show `s09-rule-08`, transaction `TX-01`,
   registered `100 L`, metered `90 L`, threshold `5 L`, difference `10 L` and
   `alert: true`.
4. Scroll to **Discrepancy alerts** and show **ALERT** for `TX-01`. Ask Phone
   to download `C08-run1.txt`.

### Discrepancy boundary: 5 L is not an alert

1. After C08, **do not reset**. Scroll to **Compare a transfer**.
2. Enter **Transaction ID** `TX-01`, **Registered volume (L)** `100`,
   **Metered volume (L)** `95`, and **Threshold (L)** `5`.
3. Click **Calculate discrepancy**. Show **Within threshold** and the `5 L`
   difference. Save a screenshot.
4. Explain: “The difference must be greater than 5 L, not equal to 5 L.”
   This updates the existing comparison; Phone must reset and rerun C08 to
   prepare the 10 L alert for the time study.

### Transaction limits

Reset and confirm **OK** before each numbered test. Save a screenshot of each
success or error before the next reset.

1. Under **Register a dispatch**, enter **Transaction ID**
   `TX-LIMIT-DISPATCH-500` and **Volume (L)** `500`. Click **Register dispatch**.
   Expect success at the available 500 L balance.
2. Reset. In the same form enter `TX-LIMIT-DISPATCH-501` and `501`, then click
   **Register dispatch**. Expect rejection above the available balance.
3. Reset. Under **Register a receipt**, enter **Transaction ID**
   `TX-LIMIT-RECEIPT-500` and **Volume (L)** `500`. Click **Register receipt**.
   Expect success and a 1,000 L balance.
4. Reset. In the receipt form enter `TX-LIMIT-RECEIPT-501` and `501`, then click
   **Register receipt**. Expect rejection above tank capacity.

## 6. Failure F-03: invalid numeric value

**US-06 · AC-15 · S09-C25 · S09-R25 · S09-X25**

1. Reset the run and confirm **OK**.
2. Select **F-03 · C25 · Invalid numeric value** and click **Run selected case**.
3. Open **Observed evidence**. Under `sent` or `observations`, show
   `s09-failure-03` and `value: "not-a-number"`.
4. Show the rejection reason in `trace`, `raw: null` and an empty `sql` list.
5. Ask Phone to download `F03-run1.txt`. Reset, confirm **OK**, repeat steps
   2–4, and download `F03-run2.txt`.

Say: “The invalid number is rejected before raw or typed storage.” This is a
derived invalid input; the original X25 fixture remains unchanged.

## Before handing over

Movement cases use the API, not MQTT telemetry. Report actual results and do
not claim success on an error. Phone collects missing service logs and formal
evidence; public-broker verification must not be inferred from local practice.
