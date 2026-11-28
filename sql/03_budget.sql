-- Exercise 3: budget vs actual
-- Run with: snow sql -c learn -f sql/03_budget.sql   (then: python -m pnl.seed)

-- Budget: one planned amount per account per month (positive, like GL_ENTRIES).
CREATE OR REPLACE TABLE BUDGET (
    month       DATE          NOT NULL,   -- first day of the month
    account_id  INTEGER       NOT NULL REFERENCES ACCOUNTS (account_id),
    amount      NUMBER(14, 2) NOT NULL,
    PRIMARY KEY (month, account_id)
);

-- Budget vs actual per account per month.
--   variance     = actual - budget              (raw difference)
--   fav_variance = variance, signed so that + is GOOD:
--                  more revenue is good, more cost is bad.
CREATE OR REPLACE VIEW PNL_BUDGET_VS_ACTUAL AS
WITH actuals AS (
    SELECT DATE_TRUNC('month', entry_date) AS month, account_id, SUM(amount) AS amount
    FROM GL_ENTRIES
    GROUP BY 1, 2
),
joined AS (
    -- FULL OUTER JOIN: keep accounts that have a budget but no bookings, and vice versa.
    SELECT
        COALESCE(a.month, b.month)           AS month,
        COALESCE(a.account_id, b.account_id) AS account_id,
        COALESCE(a.amount, 0)                AS actual,
        COALESCE(b.amount, 0)                AS budget
    FROM actuals a
    FULL OUTER JOIN BUDGET b
        ON b.month = a.month AND b.account_id = a.account_id
)
SELECT
    j.month,
    acc.pnl_section,
    acc.sort_order,
    j.account_id,
    acc.account_name,
    j.actual,
    j.budget,
    j.actual - j.budget                                              AS variance,
    CASE WHEN acc.pnl_section = 'REVENUE' THEN j.actual - j.budget
         ELSE j.budget - j.actual END                                AS fav_variance
FROM joined j
JOIN ACCOUNTS acc ON acc.account_id = j.account_id;
