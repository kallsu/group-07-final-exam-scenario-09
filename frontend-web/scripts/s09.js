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

async function command(command, deviceId) {
  try {
    const accepted = await request(`/api/devices/${encodeURIComponent(deviceId)}/commands`, { method: 'POST', operator: true, body: JSON.stringify({ command }) });
    showMessage('command-status', `Command ${accepted.command_id} accepted by API. Waiting for device confirmation…`);
    const end = Date.now() + 15000;
    while (Date.now() < end) {
      const status = await request(`/api/commands/${encodeURIComponent(accepted.command_id)}`);
      if (status.state === 'confirmed') {
        showMessage('command-status', `Confirmed: ${status.actuator_id} reports ${status.reported_state}. Effect: ${status.simulated_effect}.`);
        $('command-history').textContent = `Command ID: ${status.command_id}`;
        await refresh();
        return;
      }
      if (status.state === 'publication_failed') throw new Error('Command could not be published.');
      await new Promise(resolve => setTimeout(resolve, 500));
    }
    showError('command-status', new Error(`No matching device state report received for ${accepted.command_id}.`));
  } catch (error) { showError('command-status', error); }
}

document.querySelectorAll('[data-command]').forEach(button => button.addEventListener('click', () => command(button.dataset.command, button.dataset.device)));
$('refresh').addEventListener('click', refresh);
$('operator-token').addEventListener('input', () => showMessage('auth-message', token() ? 'Token entered in page memory only.' : 'No token entered.'));
refresh();
