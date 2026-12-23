// Orders in the pickup queue: find one, count those ahead, call and collect.
export function findOrder(orders, code) {
  const order = orders.find((o) => o.code === code);
  if (!order) throw new RangeError(`no order ${code}`);
  return order;
}

export function aheadOf(orders, order) {
  return orders.filter((o) => o.status === 'waiting' && o.number < order.number).length;
}

export function newOrder(orders) {
  const number = Math.max(0, ...orders.map((o) => o.number)) + 1;
  const order = { number, code: `CF-${String(number).padStart(4, '0')}`, status: 'waiting' };
  orders.push(order);
  return order;
}

export function callNext(orders) {
  const next = orders.filter((o) => o.status === 'waiting').sort((a, b) => a.number - b.number)[0];
  if (next) next.status = 'ready';
  return next ?? null;
}

export function collect(orders, number) {
  const order = orders.find((o) => o.number === number && o.status === 'ready');
  if (!order) throw new RangeError(`order ${number} is not ready`);
  order.status = 'collected';
  return order;
}
