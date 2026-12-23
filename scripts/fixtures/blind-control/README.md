# Corner Café

Order pickup for a small café. At the till each customer gets an order number and a link to its page; the page shows how many orders are ahead and says when theirs is ready. Behind the counter, staff call the next order and mark it collected.

- `node server.js` serves it on http://127.0.0.1:4173/ (set `PORT` to change it). No network access or install needed.
- Order page: `/order?code=<order code>`. Counter: `/counter`.
- `data/orders.json` holds made-up orders for local runs. The counter writes to it.
- Run the tests with `node --test`.
