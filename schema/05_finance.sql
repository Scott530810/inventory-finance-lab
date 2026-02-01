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
    ref_type TEXT NOT NULL,             -- customer/supplier
    ref_id INT NOT NULL,
    currency currency_code NOT NULL,
    amount NUMERIC(12,2) NOT NULL,
    due_date DATE,
    status TEXT NOT NULL DEFAULT 'open'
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

