import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createInvoice, voidInvoice } from '../src/billing/index.js';

test('first invoice is INV-0001', () => {
  assert.equal(createInvoice('ORD-1', 1200).number, 'INV-0001');
});

test('a voided invoice keeps its number and the next one moves on', () => {
  const first = voidInvoice(createInvoice('ORD-1', 1200));
  assert.equal(first.number, 'INV-0001');
  assert.equal(first.status, 'void');
  assert.equal(createInvoice('ORD-2', 500, [first]).number, 'INV-0002');
});

test('amount must be a positive whole number of cents', () => {
  assert.throws(() => createInvoice('ORD-1', 0));
  assert.throws(() => createInvoice('ORD-1', 12.5));
});
