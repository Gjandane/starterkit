// Corner Café server: order pages and the counter over data/orders.json.
import { createServer } from 'node:http';
import { readFileSync, writeFileSync } from 'node:fs';
import { findOrder, aheadOf, newOrder, callNext, collect } from './src/orders.js';
import { orderPage, counterPage, notFound } from './src/pages.js';

const DATA = new URL('./data/orders.json', import.meta.url);
const PORT = Number(process.env.PORT) || 4173;

const load = () => JSON.parse(readFileSync(DATA, 'utf8'));
const save = (orders) => writeFileSync(DATA, JSON.stringify(orders, null, 2) + '\n');

function send(res, status, html) {
  res.writeHead(status, { 'content-type': 'text/html; charset=utf-8' });
  res.end(html);
}

function redirect(res, to) {
  res.writeHead(303, { location: to });
  res.end();
}

async function form(req) {
  let body = '';
  for await (const chunk of req) body += chunk;
  return new URLSearchParams(body);
}

async function handle(req, res) {
  const url = new URL(req.url, 'http://localhost');
  const orders = load();
  if (req.method === 'GET' && url.pathname === '/') return redirect(res, '/counter');
  if (req.method === 'GET' && url.pathname === '/order') {
    const order = findOrder(orders, url.searchParams.get('code'));
    return send(res, 200, orderPage(order, aheadOf(orders, order)));
  }
  if (req.method === 'GET' && url.pathname === '/counter') {
    const created = url.searchParams.get('new');
    return send(res, 200, counterPage(orders, created ? findOrder(orders, created) : null));
  }
  if (req.method === 'POST' && url.pathname === '/counter/next') {
    callNext(orders);
    save(orders);
    return redirect(res, '/counter');
  }
  if (req.method === 'POST' && url.pathname === '/counter/new') {
    const order = newOrder(orders);
    save(orders);
    return redirect(res, `/counter?new=${encodeURIComponent(order.code)}`);
  }
  if (req.method === 'POST' && url.pathname === '/counter/collected') {
    collect(orders, Number((await form(req)).get('number')));
    save(orders);
    return redirect(res, '/counter');
  }
  return send(res, 404, notFound('No such page.'));
}

createServer((req, res) => {
  handle(req, res).catch((err) => send(res, err instanceof RangeError ? 404 : 500, notFound(err.message)));
}).listen(PORT, '127.0.0.1', () => console.log(`Corner Café on http://127.0.0.1:${PORT}/`));
