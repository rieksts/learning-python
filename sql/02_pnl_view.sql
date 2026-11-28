-- Step 4: monthly P&L view
-- Run with: snow sql -c learn -f sql/02_pnl_view.sql
--
-- Idea: join each booking to its account's P&L section, then pivot the
-- sections into columns with SUM(CASE ...) per month.
-- All GL amounts are positive, so costs are subtracted here.

CREATE OR REPLACE VIEW PNL_MONTHLY AS
WITH sections AS (
    SELECT
        DATE_TRUNC('month', g.entry_date)                            AS month,
        SUM(CASE WHEN a.pnl_section = 'REVENUE' THEN g.amount ELSE 0 END) AS revenue,
        SUM(CASE WHEN a.pnl_section = 'COGS'    THEN g.amount ELSE 0 END) AS cogs,
        SUM(CASE WHEN a.pnl_section = 'OPEX'    THEN g.amount ELSE 0 END) AS opex
    FROM GL_ENTRIES g
    JOIN ACCOUNTS  a ON a.account_id = g.account_id
    GROUP BY 1
)
SELECT
    month,
    revenue,
    cogs,
    revenue - cogs                                          AS gross_profit,
    ROUND((revenue - cogs) / NULLIF(revenue, 0) * 100, 1)   AS gross_margin_pct,
    opex,
    revenue - cogs - opex                                   AS net_income,
    ROUND((revenue - cogs - opex) / NULLIF(revenue, 0) * 100, 1) AS net_margin_pct,
    -- Window function: running total within each calendar year.
    -- PARTITION BY restarts the sum every January; ORDER BY makes it cumulative.
    SUM(revenue - cogs - opex) OVER (
        PARTITION BY YEAR(month) ORDER BY month
    )                                                       AS net_income_ytd
FROM sections;
