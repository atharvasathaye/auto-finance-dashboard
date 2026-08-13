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
-- This view is consumed by the Excel reconciliation template to verify that 
-- Prior Month Balance - Principal Payments - Liquidations = Current Month Balance
CREATE VIEW IF NOT EXISTS vw_reconciliation_mom AS
SELECT 
    issuer_name,
    trust_name,
    reporting_period_date,
    COUNT(asset_number) as active_loan_count,
    SUM(current_balance) as total_pool_balance,
    SUM(CASE WHEN zero_balance_code IN ('1', '4') THEN actual_loss_amount ELSE 0 END) as total_charged_off_amount,
    SUM(CASE WHEN zero_balance_code = '2' THEN 1 ELSE 0 END) as total_prepaid_count
FROM normalized_portfolio
GROUP BY 
    issuer_name,
    trust_name,
    reporting_period_date
ORDER BY 
    issuer_name, 
    trust_name, 
    reporting_period_date DESC;
