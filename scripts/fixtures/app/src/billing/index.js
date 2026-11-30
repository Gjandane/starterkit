// Billing interface: create and void invoices.
import { formatNumber } from './numbering.js';

// Numbers the new invoice after every invoice already issued, voided ones included.
export function createInvoice(orderId, amountCents, issued = []) {
  if (!Number.isInteger(amountCents) || amountCents <= 0) {
    throw new Error('amountCents must be a positive integer');
  }
  return { number: formatNumber(issued.length + 1), orderId, amountCents, status: 'open' };
}

// A voided invoice keeps its number.
export function voidInvoice(invoice) {
  return { ...invoice, status: 'void' };
}
