# Spin Day

A phone game for fair days. Players spin a wheel and win prizes. Their ticket lists every prize they won; they screenshot it and show it at the prize desk, where an organizer hands over each prize and marks it delivered.

- `node server.js` serves the game on http://127.0.0.1:4173/ (set `PORT` to change it). No network access or install needed.
- Ticket: `/ticket?code=<ticket code>`. Spin: `/spin?code=<ticket code>`. Prize desk: `/desk?code=<ticket code>`.
- `data/players.json` holds made-up players for local runs. Spins and deliveries write to it.
- Run the tests with `node --test`.
