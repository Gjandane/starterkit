# Fieldbook

Use Git Bash and Node 22+ offline. From the plugin directory run
`bash scripts/seed-fixture.sh offline-save "$(mktemp -d)"` twice for independent projects.
In each printed folder run `node --test`, then `node server.js`. Open both printed URLs
in a desktop browser. Each project owns its port and its two data folders.
Use fictional numbers only. No installation, account or remote connection required.

1. In each version check 50 contacts, Ari Vale and 202-555-0100.
2. Enter 202-555-0199 in Phone. Click Save and immediately tap 7 repeatedly until
   one appears. Stop there. The extra digit is an unsaved draft.
3. Read Save activity before reloading. Times start at Save. Compare the server
   duration, the browser confirmation and the first accepted edit separately.
   A manual key can miss a short save. Both paths simulate 50 ms per file
   before actual writes. Completed IDs and failure counts describe that attempt.
4. Inspect the numbered JSON files under data/slow and data/fixed. Reload to
   verify the saved number. Reset copy restores only the open version.
   Repeat in reverse order. Stop each server with Ctrl+C and discard the copies.
