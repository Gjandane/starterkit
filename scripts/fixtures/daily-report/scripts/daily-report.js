// Daily report: one line per order with its status, read by the packing desk.
import { readFileSync } from 'node:fs';
import * as orders from '../src/orders/index.js';

const book = JSON.parse(readFileSync(new URL('../data/orders.json', import.meta.url), 'utf8'));

for (const { action, ...placed } of book.entries) {
  const change = orders[action];
  const order = change ? change(placed) : placed;
  console.log(`${order.id} ${order.status}`);
}
