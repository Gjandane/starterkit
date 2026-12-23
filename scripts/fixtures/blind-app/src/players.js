// Players and their wins: find a ticket, record a spin, mark a win delivered.
export function findPlayer(players, code) {
  const player = players.find((p) => p.code === code);
  if (!player) throw new RangeError(`no ticket ${code}`);
  return player;
}

export function addWin(players, code, prize, wonAt) {
  const player = findPlayer(players, code);
  const win = { id: `w${player.wins.length + 1}`, prize, wonAt, delivered: false };
  player.wins.push(win);
  return win;
}

export function deliver(players, code, winId) {
  const win = findPlayer(players, code).wins.find((w) => w.id === winId);
  if (!win) throw new RangeError(`no win ${winId} on ticket ${code}`);
  win.delivered = true;
  return win;
}
