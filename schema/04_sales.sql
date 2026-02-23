-- Sales: order and shipment
-- 銷售 + 出貨

CREATE TABLE IF NOT EXISTS sales_order (
    so_id SERIAL PRIMARY KEY,
    so_number TEXT NOT NULL UNIQUE,
    customer_id INT NOT NULL REFERENCES customer(customer_id),
    so_date DATE NOT NULL,
    note TEXT
);

CREATE TABLE IF NOT EXISTS sales_order_line (
    so_line_id SERIAL PRIMARY KEY,
    so_id INT NOT NULL REFERENCES sales_order(so_id),
    item_id TEXT NOT NULL REFERENCES item(item_id),
    qty INT NOT NULL CHECK (qty > 0),
    unit_price_twd NUMERIC(12,2) NOT NULL,
    line_note TEXT
);

CREATE TABLE IF NOT EXISTS shipment (
    ship_id SERIAL PRIMARY KEY,
    so_id INT NOT NULL REFERENCES sales_order(so_id),
    ship_date DATE NOT NULL,
    note TEXT
);

CREATE TABLE IF NOT EXISTS shipment_line (
    ship_line_id SERIAL PRIMARY KEY,
    ship_id INT NOT NULL REFERENCES shipment(ship_id),
    item_id TEXT NOT NULL REFERENCES item(item_id),
    qty INT NOT NULL CHECK (qty > 0)
);

-- 自動出庫：出貨明細 -> 庫存交易 (txn_type='out')
CREATE OR REPLACE FUNCTION fn_shipment_to_inventory_txn()
RETURNS TRIGGER AS $$
DECLARE
    v_so_id INT;
    v_so_number TEXT;
    v_location_id INT;
BEGIN
    -- 取得銷售單號（用於 ref_id）
    SELECT s.so_id INTO v_so_id
    FROM shipment s WHERE s.ship_id = NEW.ship_id;

    SELECT so.so_number INTO v_so_number
    FROM sales_order so WHERE so.so_id = v_so_id;

    -- 取最近一筆有庫存的 location（簡化：取主倉）
    SELECT location_id INTO v_location_id
    FROM stock_on_hand
    WHERE item_id = NEW.item_id AND qty_on_hand > 0
    ORDER BY qty_on_hand DESC
    LIMIT 1;

    -- 如果找不到有庫存的位置，用第一個 warehouse
    IF v_location_id IS NULL THEN
        SELECT location_id INTO v_location_id
        FROM location WHERE type = 'warehouse' LIMIT 1;
    END IF;

    INSERT INTO inventory_txn (
        item_id, location_id, txn_type, qty, ref_type, ref_id, note
    ) VALUES (
        NEW.item_id, v_location_id, 'out', NEW.qty,
        'shipment', v_so_number, '出貨扣庫存'
    );

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_shipment_to_inventory_txn ON shipment_line;
CREATE TRIGGER trg_shipment_to_inventory_txn
AFTER INSERT ON shipment_line
FOR EACH ROW
EXECUTE FUNCTION fn_shipment_to_inventory_txn();

