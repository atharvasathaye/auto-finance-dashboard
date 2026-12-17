-- Data Governance & Validation Checks

-- 1. Schema / Completeness Check
-- Ensures that critical fields are not null for active loans
SELECT 
    issuer_name,
    trust_name,
    COUNT(*) as total_records,
    SUM(CASE WHEN credit_tier IS NULL OR credit_tier = 'Unknown' THEN 1 ELSE 0 END) as missing_credit_score_count,
    SUM(CASE WHEN current_balance IS NULL THEN 1 ELSE 0 END) as missing_balance_count,
    SUM(CASE WHEN current_balance < 0 THEN 1 ELSE 0 END) as negative_balance_count
FROM normalized_portfolio
WHERE zero_balance_code IS NULL OR zero_balance_code = ''
GROUP BY issuer_name, trust_name;


-- 2. Month-over-Month Pool Balance Reconciliation View
-- Rolls each period's pool balance forward from the prior period:
--   prior pool balance - prior balance of loans that paid off or charged off this period
--   - scheduled and partial paydown on loans still in the pool = current pool balance
-- unexplained_change is whatever that roll-forward can't account for (loans missing from
-- the tape, loans added to it, or balance errors). It should be 0 for every period after the first.
-- Zero balance codes follow Reg AB II: 1 = prepaid or matured, 4 = charged off.
DROP VIEW IF EXISTS vw_reconciliation_mom;
CREATE VIEW vw_reconciliation_mom AS
WITH loan AS (
    SELECT
        issuer_name,
        trust_name,
        reporting_period_date,
        asset_number,
        current_balance,
        COALESCE(zero_balance_code, '') AS zero_balance_code,
        actual_loss_amount,
        LAG(current_balance) OVER (
            PARTITION BY issuer_name, trust_name, asset_number
            ORDER BY reporting_period_date
        ) AS prior_balance
    FROM normalized_portfolio
),
period AS (
    SELECT
        issuer_name,
        trust_name,
        reporting_period_date,
        COUNT(asset_number) AS loans_on_tape,
        SUM(CASE WHEN zero_balance_code = '' THEN 1 ELSE 0 END) AS active_loan_count,
        ROUND(SUM(current_balance), 2) AS total_pool_balance,
        ROUND(SUM(CASE WHEN zero_balance_code <> '' THEN COALESCE(prior_balance, 0) ELSE 0 END), 2)
            AS liquidated_prior_balance,
        ROUND(SUM(CASE WHEN zero_balance_code = '' THEN COALESCE(prior_balance - current_balance, 0) ELSE 0 END), 2)
            AS principal_paydown_amount,
        ROUND(SUM(CASE WHEN zero_balance_code = '4' THEN COALESCE(actual_loss_amount, 0) ELSE 0 END), 2)
            AS total_charged_off_amount,
        SUM(CASE WHEN zero_balance_code = '4' THEN 1 ELSE 0 END) AS total_charged_off_count,
        SUM(CASE WHEN zero_balance_code = '1' THEN 1 ELSE 0 END) AS total_prepaid_count
    FROM loan
    GROUP BY issuer_name, trust_name, reporting_period_date
)
SELECT
    *,
    LAG(total_pool_balance) OVER w AS prior_pool_balance,
    ROUND(LAG(total_pool_balance) OVER w - total_pool_balance
          - liquidated_prior_balance - principal_paydown_amount, 2) AS unexplained_change
FROM period
WINDOW w AS (PARTITION BY issuer_name, trust_name ORDER BY reporting_period_date)
ORDER BY issuer_name, trust_name, reporting_period_date DESC;
