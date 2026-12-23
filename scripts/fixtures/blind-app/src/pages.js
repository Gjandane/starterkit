// HTML for the ticket, spin and prize desk pages.
const DAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];

const esc = (s) => String(s).replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);

export function when(iso) {
  const d = new Date(iso);
  const hh = String(d.getUTCHours()).padStart(2, '0');
  const mm = String(d.getUTCMinutes()).padStart(2, '0');
  return `${DAYS[d.getUTCDay()]} ${hh}:${mm}`;
}

const STYLE = `
body { margin: 0; font: 16px/1.25 system-ui, sans-serif; color: #222; }
header { height: 120px; box-sizing: border-box; padding: 16px; background: #5b2a86; color: #fff; }
header h1 { margin: 0 0 6px; font-size: 22px; }
header p { margin: 0 0 4px; font-size: 14px; }
.wins { list-style: none; margin: 0; padding: 0; }
.win { height: 64px; box-sizing: border-box; padding: 0 16px; border-bottom: 1px solid #ddd;
  display: flex; align-items: center; justify-content: space-between; }
.win small { display: block; color: #666; font-size: 13px; }
.win.done { color: #999; }
footer { padding: 16px; text-align: center; font-size: 14px; }
footer strong { display: block; font-size: 24px; letter-spacing: 2px; }
button { font: inherit; padding: 8px 12px; }
main { padding: 16px; }
`;

function page(title, body) {
  return `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${esc(title)}</title>
<style>${STYLE}</style>
</head>
<body>
${body}
</body>
</html>
`;
}

function row(win, action) {
  const status = win.delivered ? 'Delivered' : (action ? action(win) : 'Ready');
  return `<li class="win${win.delivered ? ' done' : ''}"><span>${esc(win.prize)}<small>Won ${when(win.wonAt)}</small></span><span>${status}</span></li>`;
}

export function ticketPage(player) {
  return page('Your Spin Day ticket', `<header>
<h1>Your Spin Day ticket</h1>
<p>${esc(player.name)}</p>
<p>Screenshot this ticket and show it at the prize desk.</p>
</header>
<ul class="wins">
${player.wins.map((w) => row(w)).join('\n')}
</ul>
<footer>Ticket code<strong>${esc(player.code)}</strong><a href="/spin?code=${esc(player.code)}">Spin again</a></footer>`);
}

export function spinPage(player) {
  return page('Spin', `<header>
<h1>Spin the wheel</h1>
<p>${esc(player.name)}</p>
</header>
<main>
<form method="post" action="/spin"><input type="hidden" name="code" value="${esc(player.code)}"><button>Spin</button></form>
<p><a href="/ticket?code=${esc(player.code)}">See my ticket</a></p>
</main>`);
}

export function deskPage(player) {
  const form = (w) => `<form method="post" action="/desk/deliver"><input type="hidden" name="code" value="${esc(player.code)}"><input type="hidden" name="win" value="${esc(w.id)}"><button>Mark delivered</button></form>`;
  const list = player
    ? `<ul class="wins">\n${player.wins.map((w) => row(w, form)).join('\n')}\n</ul>`
    : '';
  return page('Prize desk', `<header>
<h1>Prize desk</h1>
<p>${player ? esc(player.name) : 'Enter the code from the player\'s ticket.'}</p>
</header>
<main>
<form method="get" action="/desk"><input name="code" value="${player ? esc(player.code) : ''}" placeholder="SD-0000"> <button>Open ticket</button></form>
</main>
${list}`);
}

export function homePage(players) {
  return page('Spin Day', `<header>
<h1>Spin Day</h1>
<p>Local players</p>
</header>
<main>
<ul>
${players.map((p) => `<li><a href="/ticket?code=${esc(p.code)}">${esc(p.name)}</a> (${esc(p.code)})</li>`).join('\n')}
</ul>
<p><a href="/desk">Prize desk</a></p>
</main>`);
}

export function notFound(message) {
  return page('Not found', `<main><p>${esc(message)}</p><p><a href="/">Back</a></p></main>`);
}
