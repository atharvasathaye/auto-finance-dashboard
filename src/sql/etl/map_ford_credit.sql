-- Maps raw Ford Credit data into the normalized target schema.
-- Includes logic to handle missing values, date parsing, and credit tier bucketing.
-- The target table is rebuilt from raw on every run, so reruns never duplicate rows.

DELETE FROM normalized_portfolio;

INSERT INTO normalized_portfolio (
    filing_id,
    issuer_name,
    trust_name,
    asset_number,
    reporting_period_date,
    origination_date,
    original_loan_amount,
    original_loan_term_months,
    original_interest_rate,
    credit_tier,
    credit_score_value,
    current_balance,
    days_past_due,
    delinquency_bucket,
    zero_balance_code,
    zero_balance_date,
    actual_loss_amount,
    is_lease
)
SELECT 
    filing_id,
    'Ford Credit' as issuer_name,
    'FCAOT TBD' as trust_name, -- In reality, joined from a filing metadata table
    assetNumber,
    -- Convert 'MM-YYYY' or other formats to proper DATE if necessary. 
    -- Assuming YYYY-MM-DD for this example.
    DATE(reportingPeriodEndingDate) as reporting_period_date,
    DATE(originationDate) as origination_date,
    CAST(originalLoanAmount AS DECIMAL(15,2)),
    CAST(originalLoanTerm AS INTEGER),
    CAST(originalInterestRatePercentage AS DECIMAL(5,4)),
    
    -- Business logic: Credit Tier Bucketing
    CASE 
        WHEN CAST(originalCreditScoreValue AS INTEGER) >= 720 THEN 'Super Prime'
        WHEN CAST(originalCreditScoreValue AS INTEGER) >= 680 THEN 'Prime'
        WHEN CAST(originalCreditScoreValue AS INTEGER) >= 620 THEN 'Near Prime'
        WHEN CAST(originalCreditScoreValue AS INTEGER) > 0 THEN 'Subprime'
        ELSE 'Unknown'
    END as credit_tier,
    
    CAST(originalCreditScoreValue AS INTEGER),
    CAST(currentBalance AS DECIMAL(15,2)),
    
    -- Map Delinquency
    CAST(COALESCE(NULLIF(currentDelinquencyStatus, ''), '0') AS INTEGER) as days_past_due,
    
    CASE
        WHEN CAST(currentDelinquencyStatus AS INTEGER) >= 90 THEN '90+'
        WHEN CAST(currentDelinquencyStatus AS INTEGER) >= 60 THEN '60-89'
        WHEN CAST(currentDelinquencyStatus AS INTEGER) >= 30 THEN '30-59'
        ELSE 'Current'
    END as delinquency_bucket,
    
    zeroBalanceCode,
    DATE(zeroBalanceEffectiveDate),
    CAST(NULLIF(chargedoffPrincipalAmount, '') AS DECIMAL(15,2)),
    0 as is_lease -- Assuming this table is for loan trusts, not lease trusts
FROM raw_abs_ee_ford;
