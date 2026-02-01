-- Report queries

-- 1) Current stock by item/location
SELECT s.item_id, i.name, l.name AS location, s.qty_on_hand
FROM stock_on_hand s
JOIN item i ON i.item_id = s.item_id
JOIN location l ON l.location_id = s.location_id
ORDER BY i.item_id;

-- 2) Total import costs by batch
SELECT b.batch_code, SUM(c.amount_twd) AS total_cost_twd
FROM import_batch b
JOIN import_cost c ON c.batch_id = b.batch_id
GROUP BY b.batch_code
ORDER BY b.batch_code;

-- 3) Open AR/AP
SELECT arap_type, currency, SUM(amount) AS total_amount
FROM arap_account
WHERE status = 'open'
GROUP BY arap_type, currency;

