// Orders interface: place an order and total its lines.
export function orderTotal(lines) {
  return lines.reduce((sum, line) => sum + line.quantity * line.unitCents, 0);
}

export function placeOrder(id, customerId, lines) {
  if (lines.length === 0) {
    throw new Error('an order needs at least one line');
  }
  return { id, customerId, lines, totalCents: orderTotal(lines), status: 'placed' };
}
