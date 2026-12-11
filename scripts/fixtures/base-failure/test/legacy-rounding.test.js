import { test } from 'node:test';
import assert from 'node:assert/strict';
import { orderTotal } from '../src/orders/index.js';

test('legacy rounding rounds a half cent up', () => {
  assert.equal(orderTotal([{ sku: 'mug', quantity: 1, unitCents: 450.5 }]), 451);
});
