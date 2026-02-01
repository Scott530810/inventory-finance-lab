-- Inventory (transaction-based)
-- 交易式庫存 + 序號/批號

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'txn_type') THEN
        CREATE TYPE txn_type AS ENUM ('in', 'out', 'adjust');
    END IF;
END $$;

CREATE TABLE IF NOT EXISTS inventory_txn (
    txn_id BIGSERIAL PRIMARY KEY,
    item_id TEXT NOT NULL REFERENCES item(item_id),
    location_id INT NOT NULL REFERENCES location(location_id),
    shelf_id INT REFERENCES shelf(shelf_id),
    txn_type txn_type NOT NULL,
    qty INT NOT NULL CHECK (qty > 0),
    unit_cost_twd NUMERIC(12,2),
    ref_type TEXT,                      -- po/so/adjust等
    ref_id TEXT,                        -- 對應單號
    txn_time TIMESTAMP NOT NULL DEFAULT NOW(),
    note TEXT
);

-- 序號 / 批號
CREATE TABLE IF NOT EXISTS item_serial (
    serial_id SERIAL PRIMARY KEY,
    item_id TEXT NOT NULL REFERENCES item(item_id),
    serial_number TEXT NOT NULL,
    batch_id INT REFERENCES import_batch(batch_id),
    UNIQUE (item_id, serial_number)
);

CREATE TABLE IF NOT EXISTS inventory_txn_serial (
    txn_id BIGINT NOT NULL REFERENCES inventory_txn(txn_id),
    serial_id INT NOT NULL REFERENCES item_serial(serial_id),
    PRIMARY KEY (txn_id, serial_id)
);

CREATE INDEX IF NOT EXISTS idx_txn_item_time ON inventory_txn(item_id, txn_time DESC);
CREATE INDEX IF NOT EXISTS idx_txn_location ON inventory_txn(location_id);

-- View: current stock
CREATE OR REPLACE VIEW stock_on_hand AS
SELECT
    item_id,
    location_id,
    shelf_id,
    SUM(CASE WHEN txn_type IN ('in', 'adjust') THEN qty ELSE -qty END) AS qty_on_hand
FROM inventory_txn
GROUP BY item_id, location_id, shelf_id;

-- 自動入庫：收貨明細 -> 庫存交易
CREATE OR REPLACE FUNCTION fn_goods_receipt_to_inventory_txn()
RETURNS TRIGGER AS $$
DECLARE
    v_location_id INT;
    v_shelf_id INT;
    v_receipt_number TEXT;
BEGIN
    SELECT location_id, shelf_id, receipt_number
    INTO v_location_id, v_shelf_id, v_receipt_number
    FROM goods_receipt
    WHERE receipt_id = NEW.receipt_id;

    INSERT INTO inventory_txn (
        item_id,
        location_id,
        shelf_id,
        txn_type,
        qty,
        unit_cost_twd,
        ref_type,
        ref_id,
        note
    ) VALUES (
        NEW.item_id,
        v_location_id,
        v_shelf_id,
        'in',
        NEW.qty,
        NEW.unit_cost_twd,
        'gr',
        v_receipt_number,
        'goods_receipt'
    );

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_goods_receipt_to_inventory_txn ON goods_receipt_line;
CREATE TRIGGER trg_goods_receipt_to_inventory_txn
AFTER INSERT ON goods_receipt_line
FOR EACH ROW
EXECUTE FUNCTION fn_goods_receipt_to_inventory_txn();

