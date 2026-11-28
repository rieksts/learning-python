-- Step 2: P&L tables in LEARN_DB.RAW
-- Run with: snow sql -c learn -f sql/01_tables.sql

-- Chart of accounts: which accounts exist and which P&L section each belongs to.
CREATE OR REPLACE TABLE ACCOUNTS (
    account_id    INTEGER      NOT NULL PRIMARY KEY,  -- e.g. 4000
    account_name  VARCHAR(100) NOT NULL,              -- e.g. 'Product sales'
    pnl_section   VARCHAR(20)  NOT NULL,              -- 'REVENUE', 'COGS' or 'OPEX'
    sort_order    INTEGER      NOT NULL               -- display order in the P&L
);

INSERT INTO ACCOUNTS VALUES
    (4000, 'Product sales',      'REVENUE', 10),
    (4100, 'Service revenue',    'REVENUE', 20),
    (5000, 'Cost of goods sold', 'COGS',    30),
    (6000, 'Salaries',           'OPEX',    40),
    (6100, 'Rent',               'OPEX',    50),
    (6200, 'Marketing',          'OPEX',    60);

-- General ledger entries: one row per booking. Amounts are positive;
-- the P&L view subtracts COGS and OPEX from REVENUE.
-- Note: Snowflake does not enforce PRIMARY KEY / REFERENCES (only NOT NULL).
CREATE OR REPLACE TABLE GL_ENTRIES (
    entry_id     INTEGER AUTOINCREMENT PRIMARY KEY,
    entry_date   DATE          NOT NULL,
    account_id   INTEGER       NOT NULL REFERENCES ACCOUNTS (account_id),
    amount       NUMBER(14, 2) NOT NULL,   -- up to 999,999,999,999.99
    description  VARCHAR(200)
);
