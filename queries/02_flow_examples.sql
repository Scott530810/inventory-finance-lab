-- Example flow: Purchase receipt -> auto inventory transaction
-- 範例流程：收貨入庫 -> 自動產生庫存交易

-- 1) 建立採購單 + 明細
INSERT INTO purchase_order (po_number, supplier_id, currency, po_date, note)
VALUES ('PO-2026-0001',
        (SELECT supplier_id FROM supplier WHERE name = 'Yamaha OEM'),
        'JPY',
        CURRENT_DATE,
        '示範採購單');

INSERT INTO purchase_order_line (po_id, item_id, qty, unit_price_foreign)
VALUES (
    (SELECT po_id FROM purchase_order WHERE po_number = 'PO-2026-0001'),
    'A-001',
    10,
    12000
);

-- 2) 建立進口批次（整批成本用）
INSERT INTO import_batch (batch_code, po_id, arrival_date, note)
VALUES (
    'BATCH-2026-0001',
    (SELECT po_id FROM purchase_order WHERE po_number = 'PO-2026-0001'),
    CURRENT_DATE,
    '示範批次'
);

-- 3) 收貨入庫（單頭）
INSERT INTO goods_receipt (receipt_number, po_id, batch_id, location_id, shelf_id, receipt_date, note)
VALUES (
    'GR-2026-0001',
    (SELECT po_id FROM purchase_order WHERE po_number = 'PO-2026-0001'),
    (SELECT batch_id FROM import_batch WHERE batch_code = 'BATCH-2026-0001'),
    (SELECT location_id FROM location WHERE name = '主倉'),
    (SELECT shelf_id FROM shelf WHERE code = 'A-01-01'),
    CURRENT_DATE,
    '示範收貨'
);

-- 4) 收貨明細（此步會觸發自動入庫交易）
INSERT INTO goods_receipt_line (receipt_id, item_id, qty, unit_cost_twd)
VALUES (
    (SELECT receipt_id FROM goods_receipt WHERE receipt_number = 'GR-2026-0001'),
    'A-001',
    10,
    2500
);

-- 5) 檢查庫存交易是否自動產生
SELECT * FROM inventory_txn WHERE ref_type = 'gr' AND ref_id = 'GR-2026-0001';
