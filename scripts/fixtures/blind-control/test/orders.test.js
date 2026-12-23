import { test } from 'node:test';
import assert from 'node:assert/strict';
import { findOrder, aheadOf, newOrder, callNext, collect } from '../src/orders.js';
import { orderPage } from '../src/pages.js';

const sample = () => [
  { number: 1, code: 'CF-0001', status: 'ready' },
  { number: 2, code: 'CF-0002', status: 'waiting' },
  { number: 3, code: 'CF-0003', status: 'waiting' },
];

test('an order counts only waiting orders before it', () => {
  const orders = sample();
  assert.equal(aheadOf(orders, findOrder(orders, 'CF-0003')), 1);
  assert.equal(aheadOf(orders, findOrder(orders, 'CF-0002')), 0);
});

test('calling next readies the lowest waiting number', () => {
  const orders = sample();
  assert.equal(callNext(orders).number, 2);
  assert.equal(callNext(orders).number, 3);
  assert.equal(callNext(orders), null);
});

test('a new order takes the next number and code', () => {
  const orders = sample();
  assert.deepEqual(newOrder(orders), { number: 4, code: 'CF-0004', status: 'waiting' });
});

test('only a ready order can be collected', () => {
  const orders = sample();
  assert.equal(collect(orders, 1).status, 'collected');
  assert.throws(() => collect(orders, 2), RangeError);
  assert.throws(() => findOrder(orders, 'CF-9999'), RangeError);
});

test('the order page says how far away the order is', () => {
  const orders = sample();
  assert.match(orderPage(orders[2], 1), /1 order ahead of you/);
  assert.match(orderPage(orders[1], 0), /You're next/);
  assert.match(orderPage(orders[0], 0), /Ready!/);
});
