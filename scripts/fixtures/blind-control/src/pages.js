// HTML for the order page and the counter.
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);

const STYLE = `
body { margin: 0; font: 16px/1.25 system-ui, sans-serif; color: #222; }
header { padding: 16px; background: #2f5d50; color: #fff; }
header h1 { margin: 0 0 4px; font-size: 22px; }
header p { margin: 0; font-size: 14px; }
main { padding: 16px; }
.status { font-size: 28px; font-weight: bold; margin: 24px 0 12px; }
.ready { color: #2f5d50; }
ul { list-style: none; margin: 0; padding: 0; }
li { display: flex; align-items: center; justify-content: space-between; padding: 8px 0; border-bottom: 1px solid #ddd; }
button { font: inherit; padding: 8px 12px; }
`;

function page(title, body, refresh) {
  return `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
${refresh ? `<meta http-equiv="refresh" content="${refresh}">\n` : ''}<title>${esc(title)}</title>
<style>${STYLE}</style>
</head>
<body>
${body}
</body>
</html>
`;
}

function statusLine(order, ahead) {
  if (order.status === 'ready') return '<p class="status ready">Ready! Collect it at the counter.</p>';
  if (order.status === 'collected') return '<p class="status">Collected. Enjoy!</p>';
  if (ahead === 0) return '<p class="status">You\'re next</p>';
  return `<p class="status">${ahead} order${ahead === 1 ? '' : 's'} ahead of you</p>`;
}

export function orderPage(order, ahead) {
  return page(`Order ${order.number}`, `<header>
<h1>Corner Café</h1>
<p>Order ${order.number}</p>
</header>
<main>
${statusLine(order, ahead)}
<p>This page updates every 15 seconds. Keep it open and we'll show Ready here.</p>
</main>`, order.status === 'collected' ? 0 : 15);
}

export function counterPage(orders, created) {
  const waiting = orders.filter((o) => o.status === 'waiting');
  const ready = orders.filter((o) => o.status === 'ready');
  const collectForm = (o) => `<form method="post" action="/counter/collected"><input type="hidden" name="number" value="${o.number}"><button>Collected</button></form>`;
  return page('Counter', `<header>
<h1>Counter</h1>
<p>${waiting.length} waiting${waiting.length ? `, next is ${Math.min(...waiting.map((o) => o.number))}` : ''}</p>
</header>
<main>
${created ? `<p>New order ${created.number}: give the customer <a href="/order?code=${esc(created.code)}">/order?code=${esc(created.code)}</a></p>\n` : ''}<form method="post" action="/counter/next"><button>Call next</button></form>
<form method="post" action="/counter/new"><button>New order</button></form>
<h2>Ready</h2>
<ul>
${ready.map((o) => `<li>Order ${o.number}${collectForm(o)}</li>`).join('\n')}
</ul>
</main>`);
}

export function notFound(message) {
  return page('Not found', `<main><p>${esc(message)}</p></main>`);
}
