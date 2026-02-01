-- Init database schema + seed (executed by Postgres on first start)

\i /docker-entrypoint-initdb.d/schema/01_core.sql
\i /docker-entrypoint-initdb.d/schema/02_purchasing.sql
\i /docker-entrypoint-initdb.d/schema/03_inventory.sql
\i /docker-entrypoint-initdb.d/schema/04_sales.sql
\i /docker-entrypoint-initdb.d/schema/05_finance.sql
\i /docker-entrypoint-initdb.d/seed/01_minimal.sql
