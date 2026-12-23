import { test } from 'node:test';
import assert from 'node:assert/strict';
import { findPlayer, addWin, deliver } from '../src/players.js';
import { ticketPage } from '../src/pages.js';

const sample = () => [
  { code: 'SD-1', name: 'Test Player', wins: [
    { id: 'w1', prize: 'Mug', wonAt: '2026-06-06T10:00:00Z', delivered: false },
    { id: 'w2', prize: 'Cap', wonAt: '2026-06-06T11:00:00Z', delivered: false },
  ] },
];

test('a spin adds a win to the ticket', () => {
  const players = sample();
  const win = addWin(players, 'SD-1', 'Keyring', '2026-06-06T12:00:00Z');
  assert.equal(win.id, 'w3');
  assert.equal(findPlayer(players, 'SD-1').wins.length, 3);
});

test('delivering marks only that win', () => {
  const players = sample();
  deliver(players, 'SD-1', 'w2');
  assert.deepEqual(findPlayer(players, 'SD-1').wins.map((w) => w.delivered), [false, true]);
});

test('an unknown ticket or win is refused', () => {
  assert.throws(() => findPlayer(sample(), 'SD-9'), RangeError);
  assert.throws(() => deliver(sample(), 'SD-1', 'w9'), RangeError);
});

test('the ticket lists every win with its state and the ticket code', () => {
  const players = sample();
  deliver(players, 'SD-1', 'w1');
  const html = ticketPage(findPlayer(players, 'SD-1'));
  assert.equal(html.match(/<li class="win/g).length, 2);
  assert.match(html, /Mug<small>Won Sat 10:00<\/small><\/span><span>Delivered/);
  assert.match(html, /Cap<small>Won Sat 11:00<\/small><\/span><span>Ready/);
  assert.match(html, /<strong>SD-1<\/strong>/);
});
