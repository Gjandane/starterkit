# Architecture

A small shop app split into two contexts, Billing and Orders. Each context has its own Architecture doc and glossary beside its code.

Kind of repo: single app, multi-context. System ADRs in `docs/adr/` (none yet), specs indexed in `docs/specs/README.md`, contexts listed in `GLOSSARY-MAP.md`.

Last updated: 0001 First release

## Contexts

- [Billing](src/billing/ARCHITECTURE.md): `src/billing/`
- [Orders](src/orders/ARCHITECTURE.md): `src/orders/`

## How contexts talk

Neither context calls the other yet. A caller places an order in Orders, then passes its id and total to Billing.
