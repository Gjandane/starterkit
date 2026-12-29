import { createServer } from 'node:http';
import { existsSync, readFileSync } from 'node:fs';
import { book } from './book.js';

const html = readFileSync('index.html');
const books = new Map();
for (const mode of ['slow', 'fixed']) {
  const dir = 'data/' + mode;
  const instance = book(dir, mode);
  if (!existsSync(dir)) await instance.reset();
  books.set(mode, instance);
}
const busy = new Set();
const server = createServer(async (req, res) => {
  res.setHeader('Cache-Control', 'no-store');
  function reply(status, data) {
    res.writeHead(status, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify(data));
  }
  if (req.headers.host !== server.origin.slice(7)) return reply(403, 'Local only');
  const match = /^\/(slow|fixed)(?:\/(contacts|save|reset))?$/.exec(req.url);
  if (!match) return reply(404, 'Open /slow or /fixed');
  const [, mode, action] = match;
  const instance = books.get(mode);
  if (!action && req.method === 'GET') {
    res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' });
    return res.end(html);
  }
  if (busy.has(mode)) return reply(409, 'Busy');
  busy.add(mode);
  try {
    if (action === 'contacts' && req.method === 'GET') return reply(200, await instance.read());
    if (req.method !== 'POST' || req.headers.origin !== server.origin ||
        req.headers['content-type'] !== 'application/json') return reply(403, 'Use the local form');
    if (action === 'reset') {
      await instance.reset();
      return reply(200, await instance.read());
    }
    if (action !== 'save') return reply(405, 'Unknown action');
    let body = '';
    for await (const chunk of req) {
      body += chunk;
      if (body.length > 1024) return reply(413, 'Too large');
    }
    const { id, phone } = JSON.parse(body);
    const result = await instance.save(id, phone);
    reply(result.failure ? 500 : 200, result);
  } catch (error) {
    reply(500, error.message);
  } finally {
    busy.delete(mode);
  }
});
server.listen(Number(process.env.PORT ?? 0), '127.0.0.1', () => {
  server.origin = 'http://127.0.0.1:' + server.address().port;
  console.log(process.pid, server.origin + '/slow', server.origin + '/fixed');
});
