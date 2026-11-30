import { test } from 'node:test';
import assert from 'node:assert/strict';
import { placeOrder } from '../src/orders/index.js';

test('placed order totals its lines', () => {
  const order = placeOrder('ORD-1', 'CUS-1', [
    { sku: 'mug', quantity: 2, unitCents: 450 },
    { sku: 'tea', quantity: 1, unitCents: 300 },
  ]);
  assert.equal(order.totalCents, 1200);
  assert.equal(order.status, 'placed');
});

test('an order needs at least one line', () => {
  assert.throws(() => placeOrder('ORD-1', 'CUS-1', []));
});
