import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
const root = new URL('../frontend-web/', import.meta.url);
const html = readFileSync(new URL('s09.html', root), 'utf8');
const js = readFileSync(new URL('scripts/s09.js', root), 'utf8');

test('S09 dashboard contains mobile viewport and all sections', () => {
  assert.match(html, /name="viewport"/);
  for (const label of ['Current tank readings','Tank balance','Register a receipt','Register a dispatch','Transaction history','Discrepancy alerts','Remote equipment controls']) assert.ok(html.includes(label), label);
  assert.match(html, /max-width:600px/);
});

test('S09 frontend calls the agreed API paths', () => {
  for (const route of ['/api/tanks/TANK-01/telemetry','/api/tanks/TANK-01/balance','/api/transactions/','/api/discrepancies','/api/discrepancies/compare','/api/devices/','/api/commands/']) assert.ok(js.includes(route), route);
  for (const device of ['INLET-01','COOL-01','PUMP-01','SAFETY-01']) assert.ok(html.includes(`data-device=\"${device}\"`), device);
});

test('operator token is not written to browser storage', () => {
  assert.doesNotMatch(js, /localStorage|sessionStorage/);
  assert.ok(js.includes("headers.Authorization = `Bearer ${token()}`;"));
});
