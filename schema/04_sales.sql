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
    UNIQUE (so_id, item_id)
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

