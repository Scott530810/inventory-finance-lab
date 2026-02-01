# Inventory + Finance DB Playground

Personal sandbox for inventory, purchasing, sales, and accounting data modeling.
Focus: importer with multi-currency (USD/JPY/EUR), batch-level import costs,
serial/batch tracking, warehouse locations, and basic AR/AP.

## Scope (MVP)
- Master data: brand, item, supplier, customer, location, shelf
- Purchasing: PO, inbound, batch-level import costs
- Inventory: transaction-based stock, serial/batch tracking
- Sales: sales order, shipment
- Finance: AP/AR + basic GL entries

## Files
- `schema/01_core.sql`
- `schema/02_purchasing.sql`
- `schema/03_inventory.sql`
- `schema/04_sales.sql`
- `schema/05_finance.sql`
- `seed/01_minimal.sql`
- `queries/01_reports.sql`
- `queries/02_flow_examples.sql`

## Notes
- Use PostgreSQL
- Keep identifiers in English; use comments for Chinese labels
- Apply schema in order: `01_core.sql` -> `02_purchasing.sql` -> `03_inventory.sql` -> `04_sales.sql` -> `05_finance.sql`

## Docker
```powershell
# Start all services (Postgres + API + Web)
docker compose up -d

# Web UI
# http://localhost:8000

# API health check
# http://localhost:8001/health
```
