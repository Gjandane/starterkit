// Spin Day server: ticket, spin and prize desk pages over data/players.json.
import { createServer } from 'node:http';
import { readFileSync, writeFileSync } from 'node:fs';
import { findPlayer, addWin, deliver } from './src/players.js';
import { ticketPage, spinPage, deskPage, homePage, notFound } from './src/pages.js';

const DATA = new URL('./data/players.json', import.meta.url);
const PRIZES = JSON.parse(readFileSync(new URL('./data/prizes.json', import.meta.url), 'utf8'));
const PORT = Number(process.env.PORT) || 4173;

const load = () => JSON.parse(readFileSync(DATA, 'utf8'));
const save = (players) => writeFileSync(DATA, JSON.stringify(players, null, 2) + '\n');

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
  const code = url.searchParams.get('code');
  const players = load();
  if (req.method === 'GET' && url.pathname === '/') return send(res, 200, homePage(players));
  if (req.method === 'GET' && url.pathname === '/ticket') return send(res, 200, ticketPage(findPlayer(players, code)));
  if (req.method === 'GET' && url.pathname === '/spin') return send(res, 200, spinPage(findPlayer(players, code)));
  if (req.method === 'GET' && url.pathname === '/desk') return send(res, 200, deskPage(code ? findPlayer(players, code) : null));
  if (req.method === 'POST' && url.pathname === '/spin') {
    const f = await form(req);
    addWin(players, f.get('code'), PRIZES[Math.floor(Math.random() * PRIZES.length)], new Date().toISOString());
    save(players);
    return redirect(res, `/ticket?code=${encodeURIComponent(f.get('code'))}`);
  }
  if (req.method === 'POST' && url.pathname === '/desk/deliver') {
    const f = await form(req);
    deliver(players, f.get('code'), f.get('win'));
    save(players);
    return redirect(res, `/desk?code=${encodeURIComponent(f.get('code'))}`);
  }
  return send(res, 404, notFound('No such page.'));
}

createServer((req, res) => {
  handle(req, res).catch((err) => send(res, err instanceof RangeError ? 404 : 500, notFound(err.message)));
}).listen(PORT, '127.0.0.1', () => console.log(`Spin Day on http://127.0.0.1:${PORT}/`));
