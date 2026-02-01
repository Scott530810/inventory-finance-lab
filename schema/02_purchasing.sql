-- Purchasing and import costs
-- 採購 + 進口費用（整批）

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'currency_code') THEN
        CREATE TYPE currency_code AS ENUM ('USD', 'JPY', 'EUR', 'TWD');
    END IF;
END $$;

CREATE TABLE IF NOT EXISTS purchase_order (
    po_id SERIAL PRIMARY KEY,
    po_number TEXT NOT NULL UNIQUE,
    supplier_id INT NOT NULL REFERENCES supplier(supplier_id),
    currency currency_code NOT NULL,
    po_date DATE NOT NULL,
    eta_date DATE,
    note TEXT
);

CREATE TABLE IF NOT EXISTS purchase_order_line (
    po_line_id SERIAL PRIMARY KEY,
    po_id INT NOT NULL REFERENCES purchase_order(po_id),
    item_id TEXT NOT NULL REFERENCES item(item_id),
    qty INT NOT NULL CHECK (qty > 0),
    unit_price_foreign NUMERIC(12,4) NOT NULL, -- 原幣進價
    UNIQUE (po_id, item_id)
);

-- 進口批次（整批成本分攤用）
CREATE TABLE IF NOT EXISTS import_batch (
    batch_id SERIAL PRIMARY KEY,
    batch_code TEXT NOT NULL UNIQUE, -- 進口批次號
    po_id INT REFERENCES purchase_order(po_id),
    arrival_date DATE,
    note TEXT
);

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'import_cost_type') THEN
        CREATE TYPE import_cost_type AS ENUM ('freight', 'import_duty', 'excise_tax', 'other');
    END IF;
END $$;

CREATE TABLE IF NOT EXISTS import_cost (
    cost_id SERIAL PRIMARY KEY,
    batch_id INT NOT NULL REFERENCES import_batch(batch_id),
    cost_type import_cost_type NOT NULL,
    amount_twd NUMERIC(12,2) NOT NULL,
    note TEXT
);

-- 匯率（原幣 -> TWD）
CREATE TABLE IF NOT EXISTS fx_rate (
    fx_id SERIAL PRIMARY KEY,
    currency currency_code NOT NULL,
    rate_to_twd NUMERIC(12,6) NOT NULL,
    rate_date DATE NOT NULL,
    UNIQUE (currency, rate_date)
);

-- 收貨/入庫（由採購入庫觸發庫存交易）
CREATE TABLE IF NOT EXISTS goods_receipt (
    receipt_id SERIAL PRIMARY KEY,
    receipt_number TEXT NOT NULL UNIQUE,
    po_id INT REFERENCES purchase_order(po_id),
    batch_id INT REFERENCES import_batch(batch_id),
    location_id INT NOT NULL REFERENCES location(location_id),
    shelf_id INT REFERENCES shelf(shelf_id),
    receipt_date DATE NOT NULL,
    note TEXT
);

CREATE TABLE IF NOT EXISTS goods_receipt_line (
    receipt_line_id SERIAL PRIMARY KEY,
    receipt_id INT NOT NULL REFERENCES goods_receipt(receipt_id),
    item_id TEXT NOT NULL REFERENCES item(item_id),
    qty INT NOT NULL CHECK (qty > 0),
    unit_cost_twd NUMERIC(12,2)
);

