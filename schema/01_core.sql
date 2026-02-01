-- Core master data
-- 核心主檔：品牌、品項、供應商、客戶、庫位/貨架

CREATE TABLE IF NOT EXISTS brand (
    brand_id SERIAL PRIMARY KEY,
    name TEXT NOT NULL UNIQUE -- 品牌
);

CREATE TABLE IF NOT EXISTS supplier (
    supplier_id SERIAL PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,          -- 供應商名稱
    supplier_type TEXT NOT NULL,        -- 原廠 / 網購
    country TEXT,
    contact TEXT,
    phone TEXT,
    email TEXT
);

CREATE TABLE IF NOT EXISTS customer (
    customer_id SERIAL PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    contact TEXT,
    phone TEXT,
    email TEXT,
    tax_id TEXT,
    address TEXT
);

CREATE TABLE IF NOT EXISTS item (
    item_id TEXT PRIMARY KEY,           -- 料號
    name TEXT NOT NULL,                 -- 品名
    brand_id INT REFERENCES brand(brand_id),
    description TEXT,                   -- 敘述
    package_length_cm NUMERIC(10,2),    -- 包裝尺寸
    package_width_cm NUMERIC(10,2),
    package_height_cm NUMERIC(10,2),
    package_weight_kg NUMERIC(10,3),    -- 包裝重量
    is_active BOOLEAN NOT NULL DEFAULT TRUE
);

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'location_type') THEN
        CREATE TYPE location_type AS ENUM ('warehouse', 'store');
    END IF;
END $$;

CREATE TABLE IF NOT EXISTS location (
    location_id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    type location_type NOT NULL,
    address TEXT
);

-- 貨架位置（想記錄更細位置）
CREATE TABLE IF NOT EXISTS shelf (
    shelf_id SERIAL PRIMARY KEY,
    location_id INT NOT NULL REFERENCES location(location_id),
    code TEXT NOT NULL,                 -- 例如 A-01-03
    note TEXT,
    UNIQUE (location_id, code)
);

