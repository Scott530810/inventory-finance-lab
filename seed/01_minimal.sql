-- Minimal seed data

INSERT INTO brand (name) VALUES ('Yamaha'), ('Honda') ON CONFLICT DO NOTHING;

INSERT INTO supplier (name, supplier_type, country) VALUES
('Yamaha OEM', '原廠', 'JP'),
('Web Parts Shop', '網購', 'US'),
('AAA', '原廠', 'TW')
ON CONFLICT DO NOTHING;

INSERT INTO customer (name, phone) VALUES
('客戶A', '0911-111-111'),
('客戶B', '0922-222-222')
ON CONFLICT DO NOTHING;

INSERT INTO item (item_id, name, brand_id, description, package_weight_kg)
VALUES
('A-001', '排氣管', (SELECT brand_id FROM brand WHERE name='Yamaha'), '全段不鏽鋼', 4.5),
('B-002', '空濾', (SELECT brand_id FROM brand WHERE name='Honda'), '高流量', 0.3)
ON CONFLICT DO NOTHING;

INSERT INTO location (name, type) VALUES ('主倉', 'warehouse') ON CONFLICT DO NOTHING;
INSERT INTO shelf (location_id, code) VALUES
((SELECT location_id FROM location WHERE name='主倉'), 'A-01-01')
ON CONFLICT DO NOTHING;

-- 基本會計科目
INSERT INTO gl_account (code, name) VALUES
('1100', '現金'),
('1200', '銀行存款'),
('1300', '應收帳款'),
('1400', '存貨'),
('2100', '應付帳款'),
('4100', '銷貨收入'),
('5100', '銷貨成本'),
('6100', '進貨費用')
ON CONFLICT DO NOTHING;

