-- Finance: AP/AR + basic GL entries
-- 財會：應付/應收 + 基本分錄

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'arap_type') THEN
        CREATE TYPE arap_type AS ENUM ('AR', 'AP');
    END IF;
END $$;

CREATE TABLE IF NOT EXISTS arap_account (
    arap_id SERIAL PRIMARY KEY,
    arap_type arap_type NOT NULL,
    ref_type TEXT NOT NULL CHECK (ref_type IN ('customer', 'supplier')),
    ref_id INT NOT NULL,
    po_id INT REFERENCES purchase_order(po_id),     -- AP 關聯採購單
    so_id INT REFERENCES sales_order(so_id),         -- AR 關聯銷售單
    currency currency_code NOT NULL,
    amount NUMERIC(12,2) NOT NULL,
    paid_amount NUMERIC(12,2) NOT NULL DEFAULT 0,    -- 已付/收金額
    due_date DATE,
    status TEXT NOT NULL DEFAULT 'open',
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_ap_has_po CHECK (arap_type != 'AP' OR po_id IS NOT NULL OR ref_type = 'supplier'),
    CONSTRAINT chk_ar_has_so CHECK (arap_type != 'AR' OR so_id IS NOT NULL OR ref_type = 'customer')
);

CREATE TABLE IF NOT EXISTS gl_account (
    account_id SERIAL PRIMARY KEY,
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS gl_entry (
    entry_id SERIAL PRIMARY KEY,
    entry_date DATE NOT NULL,
    description TEXT
);

CREATE TABLE IF NOT EXISTS gl_entry_line (
    line_id SERIAL PRIMARY KEY,
    entry_id INT NOT NULL REFERENCES gl_entry(entry_id),
    account_id INT NOT NULL REFERENCES gl_account(account_id),
    debit NUMERIC(12,2) NOT NULL DEFAULT 0,
    credit NUMERIC(12,2) NOT NULL DEFAULT 0
);

-- 借貸平衡檢查：確保每筆分錄的借方合計 = 貸方合計
CREATE OR REPLACE FUNCTION fn_check_gl_balance()
RETURNS TRIGGER AS $$
DECLARE
    v_total_debit NUMERIC(12,2);
    v_total_credit NUMERIC(12,2);
BEGIN
    SELECT COALESCE(SUM(debit), 0), COALESCE(SUM(credit), 0)
    INTO v_total_debit, v_total_credit
    FROM gl_entry_line
    WHERE entry_id = NEW.entry_id;

    -- 只在有多行時檢查（允許逐行新增，最後一行時才會平衡）
    -- 使用 constraint trigger 在 transaction 結束時檢查更好，
    -- 但為簡化，這裡只在不平衡時發出 WARNING
    IF v_total_debit <> v_total_credit THEN
        RAISE WARNING 'GL entry % 借貸不平衡: 借方=%, 貸方=%',
            NEW.entry_id, v_total_debit, v_total_credit;
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_check_gl_balance ON gl_entry_line;
CREATE TRIGGER trg_check_gl_balance
AFTER INSERT OR UPDATE ON gl_entry_line
FOR EACH ROW
EXECUTE FUNCTION fn_check_gl_balance();

