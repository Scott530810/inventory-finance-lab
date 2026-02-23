# Inventory + Finance DB Playground

Personal sandbox for inventory, purchasing, sales, and accounting data modeling.
Focus: importer with multi-currency (USD/JPY/EUR), batch-level import costs,
serial/batch tracking, warehouse locations, and basic AR/AP.

## Scope (MVP)
- Master data: brand, item, supplier, customer, location, shelf
- Purchasing: PO, inbound, batch-level import costs
- Inventory: transaction-based stock, serial/batch tracking, **auto in/out via triggers**
- Sales: sales order, shipment, **auto stock deduction on shipment**
- Finance: AP/AR (linked to PO/SO) + basic GL entries with balance check

## Quick Start
```bash
docker compose up -d

# Web UI:  http://localhost:8000
# API:     http://localhost:8001/docs
# Health:  http://localhost:8001/health
```

## Files
- `schema/01_core.sql` — brand, item, supplier, customer, location, shelf
- `schema/02_purchasing.sql` — PO, import batch/costs, fx rates, goods receipt
- `schema/03_inventory.sql` — transaction-based stock, serial tracking, auto-inbound trigger
- `schema/04_sales.sql` — SO, shipment, **auto-outbound trigger**
- `schema/05_finance.sql` — AP/AR (with PO/SO FK), GL entries (with balance check)
- `seed/01_minimal.sql` — demo data + GL accounts
- `queries/` — report queries and flow examples

## API Endpoints

### Master Data
| Method | Path | Description |
|--------|------|-------------|
| GET | /suppliers | 供應商列表 |
| GET | /customers | 客戶列表 |
| GET | /items | 品項列表 |
| GET | /locations | 庫位列表 |
| GET | /shelves | 貨架列表 |

### Purchasing
| Method | Path | Description |
|--------|------|-------------|
| GET | /purchase-orders | 採購單列表（分頁） |
| GET | /purchase-orders/{po}/lines | 採購單明細 |
| POST | /purchase-orders | 建立採購單 |
| POST | /purchase-order-lines | 新增採購明細 |
| POST | /import-batches | 建立進口批次 |
| POST | /import-costs | 新增進口費用 |
| POST | /fx-rates | 新增匯率 |
| POST | /goods-receipts | 建立收貨單 |
| POST | /goods-receipt-lines | 收貨明細（觸發自動入庫） |

### Sales
| Method | Path | Description |
|--------|------|-------------|
| GET | /sales-orders | 銷售單列表（分頁） |
| GET | /sales-orders/{so}/lines | 銷售單明細 |
| POST | /sales-orders | 建立銷售單 |
| POST | /sales-order-lines | 新增銷售明細 |
| POST | /shipments | 建立出貨單 |
| POST | /shipment-lines | 出貨明細（觸發自動扣庫存） |

### Inventory
| Method | Path | Description |
|--------|------|-------------|
| GET | /stock | 庫存查詢（支援 item_id, location 篩選） |
| GET | /inventory-txns | 庫存交易記錄（分頁） |
| POST | /inventory-adjust | 手動庫存調整 |

### Finance
| Method | Path | Description |
|--------|------|-------------|
| GET | /arap | 應收/應付列表 |
| POST | /arap | 建立應收/應付 |
| GET | /gl-accounts | 會計科目列表 |
| POST | /gl-entries | 建立分錄 |
| POST | /gl-entry-lines | 分錄明細（含借貸平衡警告） |

### Reports
| Method | Path | Description |
|--------|------|-------------|
| GET | /reports/import-costs | 進口批次成本報表 |
| GET | /reports/stock-value | 庫存總值報表 |

## v2.0.0 Changes
- Shipment auto-deduct trigger
- GL balance check trigger
- AP/AR linked to PO/SO with FK
- Connection pool (psycopg_pool)
- Full Sales/Shipment/Finance API
- Inventory adjustment API
- Pagination on list endpoints
- Stock query changed to GET
- Complete Web UI with tabs (purchasing, sales, inventory, finance)
- Stock value report
- GL seed accounts
