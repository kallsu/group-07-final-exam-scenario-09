const $ = (id) => document.getElementById(id);
const token = () => $('operator-token').value.trim();
const number = (v) => Number(v);

async function request(path, options = {}) {
  const headers = { 'Content-Type': 'application/json', ...(options.headers || {}) };
  if (options.operator) {
    if (!token()) throw new Error('Enter the local operator token first.');
    headers.Authorization = `Bearer ${token()}`;
  }
  const response = await fetch(path, { ...options, headers });
  const body = response.status === 204 ? null : await response.json().catch(() => null);
  if (!response.ok) {
    const message = body?.error?.message || `Request failed (${response.status})`;
    throw new Error(`${response.status}: ${message}`);
  }
  return body;
}

function showError(id, error) {
  $(id).textContent = error.message;
  $(id).classList.add('error');
}
function showMessage(id, message) {
  $(id).textContent = message;
  $(id).classList.remove('error');
}

async function refresh() {
  $('readings').innerHTML = '<div class="card">Loading…</div>';
  try {
    const [readings, balance, transactions, discrepancies] = await Promise.all([
      request('/api/tanks/TANK-01/telemetry'),
      request('/api/tanks/TANK-01/balance'),
      request('/api/transactions?tank_id=TANK-01'),
      request('/api/discrepancies')
    ]);
    const items = readings.items || [];
    $('readings').innerHTML = items.length ? items.map(x => `
      <div class="card"><div class="muted">${escapeHtml(x.metric)}</div>
      <div class="value">${escapeHtml(x.numeric_value)} ${escapeHtml(x.unit)}</div>
      <div>Status: <span class="pill">${escapeHtml(x.status)}</span></div>
      <small>Event: ${escapeHtml(x.event_id)}</small><br><small>${escapeHtml(x.observed_at)}</small></div>`).join('') : '<div class="card">No readings for this run yet.</div>';
    $('balance').innerHTML = `<div class="value">${escapeHtml(balance.current_balance_l)} L</div><div>Opening: ${escapeHtml(balance.opening_volume_l)} L · Receipts: ${escapeHtml(balance.receipts_l)} L · Dispatches: ${escapeHtml(balance.dispatches_l)} L</div>`;
    $('transactions').innerHTML = (transactions.items || []).map(x => `<tr><td>${escapeHtml(x.transaction_id)}</td><td>${escapeHtml(x.kind)}</td><td>${escapeHtml(x.volume_l)} L</td><td>${escapeHtml(x.event_id || '—')}</td><td>${escapeHtml(x.status)}</td></tr>`).join('') || '<tr><td colspan="5">No transactions yet.</td></tr>';
    $('discrepancies').innerHTML = (discrepancies.items || []).map(x => `<tr><td>${escapeHtml(x.transaction_id)}</td><td>${escapeHtml(x.registered_volume_l)} L</td><td>${escapeHtml(x.metered_volume_l)} L</td><td>${escapeHtml(x.difference_l)} L</td><td>${x.alert ? '<strong>ALERT</strong>' : 'Within threshold'}</td><td>${escapeHtml(x.event_id || '—')}</td></tr>`).join('') || '<tr><td colspan="6">No discrepancy checks yet.</td></tr>';
    showMessage('readings-status', 'Data refreshed from the S09 API.');
  } catch (error) {
    $('readings').innerHTML = '<div class="card">Read failed. Check that the S09 API and database are running.</div>';
    showError('readings-status', error);
  }
}

function escapeHtml(value) {
  return String(value ?? '').replace(/[&<>"']/g, (c) => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
}

async function registerTransaction(event, kind) {
  event.preventDefault();
  const isReceipt = kind === 'receipt';
  const id = isReceipt ? 'receipt' : 'dispatch';
  try {
    const result = await request(`/api/transactions/${kind === 'receipt' ? 'receipts' : 'dispatches'}`, {
      method: 'POST', operator: true,
      body: JSON.stringify({ transaction_id: $(`${id}-id`).value.trim(), tank_id: 'TANK-01', volume_l: number($(`${id}-volume`).value) })
    });
    showMessage(`${id}-status`, `Registered ${result.transaction_id}. Source event: ${result.event_id}`);
    await refresh();
  } catch (error) { showError(`${id}-status`, error); }
}

$('receipt-form').addEventListener('submit', e => registerTransaction(e, 'receipt'));
$('dispatch-form').addEventListener('submit', e => registerTransaction(e, 'dispatch'));
$('discrepancy-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  try {
    const result = await request('/api/discrepancies/compare', { method: 'POST', operator: true,
      body: JSON.stringify({ transaction_id: $('compare-id').value.trim(), registered_volume_l: number($('registered').value), metered_volume_l: number($('metered').value), threshold_l: number($('threshold').value) }) });
    showMessage('discrepancy-status', `${result.alert ? 'Alert' : 'Within threshold'}: ${result.difference_l} L difference (event ${result.event_id}).`);
    await refresh();
  } catch (error) { showError('discrepancy-status', error); }
});

async function sendCommand(command, deviceId) {
    const accepted = await request(`/api/devices/${encodeURIComponent(deviceId)}/commands`, { method: 'POST', operator: true, body: JSON.stringify({ command }) });
    showMessage('command-status', `Command ${accepted.command_id} accepted by API. Waiting for device confirmation…`);
    const end = Date.now() + 15000;
    while (Date.now() < end) {
      const status = await request(`/api/commands/${encodeURIComponent(accepted.command_id)}`);
      if (status.state === 'confirmed') {
        showMessage('command-status', `Confirmed: ${status.actuator_id} reports ${status.reported_state}. Effect: ${status.simulated_effect}.`);
        $('command-history').textContent = `Command ID: ${status.command_id}`;
        await refresh();
        return status;
      }
      if (status.state === 'publication_failed') throw new Error('Command could not be published.');
      await new Promise(resolve => setTimeout(resolve, 500));
    }
    throw new Error(`No matching device state report received for ${accepted.command_id}.`);
}

async function command(command, deviceId) {
  try {
    await sendCommand(command, deviceId);
  } catch (error) { showError('command-status', error); }
}

document.querySelectorAll('[data-command]').forEach(button => button.addEventListener('click', () => command(button.dataset.command, button.dataset.device)));
$('refresh').addEventListener('click', refresh);
$('operator-token').addEventListener('input', () => showMessage('auth-message', token() ? 'Token entered in page memory only.' : 'No token entered.'));
refresh();

const demoCases = {
  'S09-C01': ['S09-X01', 's09-event-01'],
  'S09-C02': ['S09-X02', 's09-event-02'],
  'S09-C03': ['S09-X03', 's09-event-03'],
  'S09-C04': ['S09-X04', 's09-event-04'],
  'S09-C09': ['S09-X09', 's09-rule-09'],
  'S09-C20': ['S09-X20', 's09-trace-01'],
  'S09-C21': ['S09-X21', 's09-bad-01'],
  'S09-C23': ['S09-X23', 's09-failure-01'],
  'S09-C24': ['S09-X24', 's09-failure-02'],
  'S09-C25': ['S09-X25', 's09-failure-03'],
  'S09-C26': ['S09-X26', 's09-failure-04']
};
const demoCommands = {
  'S09-C01': [['close inlet', 'INLET-01']],
  'S09-C02': [['cool', 'COOL-01']],
  'S09-C03': [['increase pump speed', 'PUMP-01']],
  'S09-C04': [['close safety valve', 'SAFETY-01']],
  'S09-C09': [['close inlet', 'INLET-01'], ['close safety valve', 'SAFETY-01']],
  'S09-C22': [['close inlet', 'INLET-01']]
};
const delay = ms => new Promise(resolve => setTimeout(resolve, ms));
const demoRequest = (path, options = {}) => request(path, { ...options, operator: true });
const evidence = eventId => demoRequest(`/api/testing/events/${encodeURIComponent(eventId)}`);

async function waitForEvidence(eventId, predicate) {
  for (let i = 0; i < 50; i++) {
    const result = await evidence(eventId);
    if (predicate(result)) return result;
    await delay(200);
  }
  throw new Error(`Timed out waiting for evidence for ${eventId}. Check the observer, ingestion and simulator.`);
}

async function publishFixture(fixture, options = {}) {
  return demoRequest(`/api/testing/fixtures/${fixture}`, { method: 'POST', body: JSON.stringify(options) });
}

async function verifyClean(eventId) {
  const current = await evidence(eventId);
  if (current.raw || current.sql.length || current.trace.length) {
    throw new Error(`${eventId} already exists in this run. Reset the run before repeating this case.`);
  }
}

async function movementCase(caseId) {
  const suffix = caseId.slice(-2);
  const eventId = `s09-rule-${suffix}`;
  await verifyClean(eventId);
  const common = { event_id: eventId, tank_id: 'TANK-01' };
  const post = (path, body) => demoRequest(path, { method: 'POST', body: JSON.stringify(body) });
  const tx = (id, volume, kind) => post(`/api/transactions/${kind === 'receipt' ? 'receipts' : 'dispatches'}`,
    { ...common, transaction_id: id, volume_l: volume });
  let result;
  if (caseId === 'S09-C05') result = await tx('TX-RECEIPT-01', 100, 'receipt');
  if (caseId === 'S09-C06') {
    const before = await request('/api/tanks/TANK-01/balance');
    if (Number(before.current_balance_l) !== 500 || Number(before.receipts_l) !== 0 || Number(before.dispatches_l) !== 0) {
      throw new Error('C06 requires a clean 500 L opening balance. Reset this run first.');
    }
    await tx('TX-C06-RECEIPT', 100, 'receipt');
    await tx('TX-C06-DISPATCH', 50, 'dispatch');
    result = await request('/api/tanks/TANK-01/balance');
    if (Number(result.current_balance_l) !== 550) throw new Error('Observed balance is not 550 L.');
  }
  if (caseId === 'S09-C07') result = await tx('TX-DISPATCH-01', 50, 'dispatch');
  if (caseId === 'S09-C08') {
    await tx('TX-01', 100, 'dispatch');
    result = await post('/api/discrepancies/compare', { ...common, transaction_id: 'TX-01',
      registered_volume_l: 100, metered_volume_l: 90, threshold_l: 5 });
    if (!result.alert || Number(result.difference_l) !== 10) throw new Error('Expected a 10 L discrepancy alert.');
  }
  return { case_id: caseId, result, evidence: await evidence(eventId),
    note: 'Movements are registered through the API, not MQTT telemetry. SQL transaction and discrepancy rows appear in the dashboard.' };
}

async function runDemo(caseId) {
  const info = await demoRequest('/api/testing/demo');
  $('run-id').textContent = info.run_id;
  if (!info.observer_connected) throw new Error('The independent MQTT observer is not connected.');
  if (['S09-C05', 'S09-C06', 'S09-C07', 'S09-C08'].includes(caseId)) return movementCase(caseId);
  if (caseId === 'S09-C22') {
    const initialId = 's09-command-01-initial';
    await verifyClean(initialId);
    await publishFixture('S09-X01', { event_id: initialId });
    const initial = await waitForEvidence(initialId, x => x.raw && x.sql.length && x.observations.length);
    const state = await sendCommand('close inlet', 'INLET-01');
    const report = await waitForEvidence(state.command_id, x => x.observations.some(item => item.topic.includes('/state/')));
    await publishFixture('S09-X01', { variant: 'attempt_increase', event_id: 's09-command-01-attempt' });
    const clamped = await waitForEvidence('s09-command-01-attempt-clamped', x => x.sql.length > 0);
    if (Number(clamped.sql[0].numeric_value) !== 900) throw new Error('The tank did not remain at 900 L. Reset the simulator and repeat.');
    return { case_id: caseId, initial, command: state, broker: report.observations, clamped };
  }
  const [fixture, eventId] = demoCases[caseId];
  await verifyClean(eventId);
  const options = {};
  if (caseId === 'S09-C21') options.variant = 'missing';
  if (caseId === 'S09-C25') options.variant = 'invalid';
  if (caseId === 'S09-C23') options.duplicate = true;
  if (caseId === 'S09-C24') {
    await verifyClean(`${eventId}-fresh`);
    await demoRequest('/api/testing/faults/sql-write', { method: 'POST', body: JSON.stringify({ event_id: eventId }) });
  }
  const sent = await publishFixture(fixture, options);
  const rejected = caseId === 'S09-C21' || caseId === 'S09-C25';
  const first = await waitForEvidence(eventId, x => x.observations.length >= (caseId === 'S09-C23' ? 2 : 1)
    && (rejected ? x.trace.some(t => t.outcome === 'rejected') :
      caseId === 'S09-C24' ? x.trace.some(t => t.outcome === 'failed') :
        caseId === 'S09-C23' ? x.raw && x.sql.length > 0 && x.trace.some(t => t.outcome === 'duplicate') : x.raw && x.sql.length > 0));
  if (rejected && (first.raw || first.sql.length)) throw new Error('Invalid event unexpectedly reached storage.');
  if (caseId === 'S09-C24' && (!first.raw || first.sql.length)) throw new Error('Write-failure evidence does not match the expected raw-only state.');
  if (caseId === 'S09-C20' && !first.sql.some(row => row.metric === 'tank_level' && Number(row.numeric_value) === 900 && row.unit === 'L' && row.inlet_closed)) {
    throw new Error('The processed 900 L inlet status did not match the fixture.');
  }
  const result = { case_id: caseId, broker: info.broker, sent, evidence: first };
  if (demoCommands[caseId]) {
    result.commands = [];
    for (const [action, device] of demoCommands[caseId]) {
      const state = await sendCommand(action, device);
      const observed = await waitForEvidence(state.command_id,
        x => x.observations.some(item => item.topic.includes('/state/')));
      result.commands.push({ state, broker: observed.observations });
    }
  }
  const expectedEffect = {
    'S09-C02': ['oil_temperature', 40],
    'S09-C03': ['flow_rate', 20],
    'S09-C04': ['flow_rate', 0],
    'S09-C09': ['flow_rate', 0]
  }[caseId];
  if (expectedEffect) {
    const [metric, expected] = expectedEffect;
    const report = result.commands.at(-1).broker.find(item => item.topic.includes('/state/'));
    if (Number(report?.payload?.process_values?.[metric]) !== expected) {
      throw new Error(`Reported ${metric} did not reach ${expected}.`);
    }
    let updated = null;
    for (let i = 0; i < 50; i++) {
      const readings = await request('/api/tanks/TANK-01/telemetry');
      updated = readings.items.find(item => item.metric === metric && Number(item.numeric_value) === expected);
      if (updated) break;
      await delay(200);
    }
    if (!updated) throw new Error(`Updated ${metric} was not visible in processed telemetry.`);
    result.updated_reading = updated;
  }
  if (caseId === 'S09-C01') {
    await publishFixture(fixture, { variant: 'attempt_increase', event_id: `${eventId}-attempt` });
    result.clamped = await waitForEvidence(`${eventId}-attempt-clamped`, x => x.sql.length > 0);
    if (Number(result.clamped.sql[0].numeric_value) !== 900) throw new Error('The tank did not remain at 900 L. Reset the simulator and repeat.');
  }
  if (caseId === 'S09-C24') {
    await publishFixture(fixture, { event_id: `${eventId}-fresh` });
    result.fresh = await waitForEvidence(`${eventId}-fresh`, x => x.raw && x.sql.length && x.observations.length);
    result.failed_after_recovery = await evidence(eventId);
    if (result.failed_after_recovery.sql.length) throw new Error('Failed event was unexpectedly replayed.');
    result.recovery = 'One-shot write fault consumed. Original event remains missed; no replay was performed.';
  }
  if (caseId === 'S09-C26') {
    try {
      await demoRequest(`/api/testing/read-probe/${eventId}?fail=true`);
      throw new Error('Injected read failure unexpectedly succeeded.');
    } catch (error) {
      if (!error.message.startsWith('503:')) throw error;
      result.read_failure = error.message;
    }
    result.read_after_recovery = await demoRequest(`/api/testing/read-probe/${eventId}`);
    if (!result.read_after_recovery.items.length) throw new Error('The original event was not readable after recovery.');
    result.recovery = 'The read boundary was injected for one request; PostgreSQL was not stopped.';
  }
  return result;
}

$('demo-run').addEventListener('click', async () => {
  const button = $('demo-run');
  button.disabled = true;
  $('demo-reset').disabled = true;
  $('demo-evidence').textContent = 'Collecting observations…';
  showMessage('demo-status', 'Running case against the configured services…');
  try {
    const result = await runDemo($('demo-case').value);
    $('demo-evidence').textContent = JSON.stringify(result, null, 2);
    showMessage('demo-status', 'Case completed. Inspect the observed evidence below; formal assessment also requires boundary and repeat runs.');
    await refresh();
  } catch (error) {
    $('demo-evidence').textContent = `Case did not complete: ${error.message}`;
    showError('demo-status', error);
  } finally { button.disabled = false; $('demo-reset').disabled = false; }
});

$('demo-reset').addEventListener('click', async () => {
  if (!window.confirm('Reset the configured synthetic run? This deletes its S09 records and resets its simulator.')) return;
  $('demo-run').disabled = true;
  $('demo-reset').disabled = true;
  try {
    const result = await demoRequest('/api/testing/reset', { method: 'POST' });
    $('demo-evidence').textContent = JSON.stringify(result, null, 2);
    $('run-id').textContent = result.run_id;
    showMessage('demo-status', `Reset ${result.run_id}. The simulator may immediately publish fresh readings.`);
    await refresh();
  } catch (error) { showError('demo-status', error); }
  finally { $('demo-run').disabled = false; $('demo-reset').disabled = false; }
});

$('demo-download').addEventListener('click', () => {
  const link = document.createElement('a');
  link.href = URL.createObjectURL(new Blob([$('demo-evidence').textContent], { type: 'text/plain' }));
  link.download = 's09-observed-evidence.txt';
  link.click();
  URL.revokeObjectURL(link.href);
});

$('boundary-form').addEventListener('submit', async event => {
  event.preventDefault();
  const button = $('boundary-form').querySelector('button');
  button.disabled = true;
  try {
    const info = await demoRequest('/api/testing/demo');
    $('run-id').textContent = info.run_id;
    const eventId = `s09-boundary-${crypto.randomUUID()}`;
    const sent = await publishFixture($('boundary-metric').value, { event_id: eventId, value: number($('boundary-value').value) });
    const observed = await waitForEvidence(eventId, x => x.raw && x.sql.length && x.observations.length);
    $('demo-evidence').textContent = JSON.stringify({ sent, evidence: observed }, null, 2);
    showMessage('demo-status', `Boundary reading ${eventId} observed. Use the controls below if a command is required.`);
    await refresh();
  } catch (error) { showError('demo-status', error); }
  finally { button.disabled = false; }
});

const timers = { baseline: null, prototype: null };
let activeTimer = null;
document.querySelectorAll('[data-timer]').forEach(button => button.addEventListener('click', () => {
  if (activeTimer) return showError('timing-status', new Error('Stop the active trial before starting another.'));
  activeTimer = { name: button.dataset.timer, started: performance.now() };
  timers[activeTimer.name] = null;
  $('timing-task').hidden = false;
  $(`${activeTimer.name}-time`).textContent = 'Running…';
  showMessage('timing-status', 'Stop only after the operator gives the correct answer.');
}));
document.querySelectorAll('[data-stop]').forEach(button => button.addEventListener('click', () => {
  const name = button.dataset.stop;
  if (!activeTimer || activeTimer.name !== name) return showError('timing-status', new Error('Start this trial first.'));
  const stoppedAt = performance.now();
  if (!window.confirm('Did the operator correctly identify TX-01 and the 10 L discrepancy alert?')) return;
  timers[name] = Math.round((stoppedAt - activeTimer.started) / 10) / 100;
  activeTimer = null;
  $('timing-task').hidden = true;
  $(`${name}-time`).textContent = `${timers[name]} s`;
  showMessage('timing-status', timers.baseline !== null && timers.prototype !== null
    ? `Prototype minus baseline: ${(timers.prototype - timers.baseline).toFixed(2)} s. No annual projection calculated.`
    : 'Record the other trial using the same operator and procedure.');
}));
$('timing-download').addEventListener('click', () => {
  const data = { case_id: 'S09-C30', baseline_s: timers.baseline, prototype_s: timers.prototype,
    prototype_minus_baseline_s: timers.baseline === null || timers.prototype === null ? null : Number((timers.prototype - timers.baseline).toFixed(2)),
    annual_net: null, payback: null, note: 'Confirm same operator, task and method; transfer measured values to the cost evidence record.' };
  const link = document.createElement('a');
  link.href = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' }));
  link.download = 's09-time-study.json';
  link.click();
  URL.revokeObjectURL(link.href);
});
