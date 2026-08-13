-- Normalized target schema.
-- This represents the "Next-Gen" system schema that all legacy/diverse issuer data is mapped into.
-- Data types are strictly enforced here for downstream Power BI analytics.

CREATE TABLE IF NOT EXISTS normalized_portfolio (
    record_id INTEGER PRIMARY KEY AUTOINCREMENT,
    filing_id VARCHAR(100),
    issuer_name VARCHAR(100),       -- e.g., 'Ford Credit', 'GM Financial'
    trust_name VARCHAR(100),        -- e.g., 'FCAOT 2023-A'
    asset_number VARCHAR(100),
    reporting_period_date DATE,
    
    -- Origination Metrics
    origination_date DATE,
    original_loan_amount DECIMAL(15, 2),
    original_loan_term_months INTEGER,
    original_interest_rate DECIMAL(5, 4),
    
    -- Credit & Risk
    credit_tier VARCHAR(20),        -- Mapped from raw score (e.g., 'Prime', 'Subprime')
    credit_score_value INTEGER,
    
    -- Performance Metrics
    current_balance DECIMAL(15, 2),
    days_past_due INTEGER,
    delinquency_bucket VARCHAR(20), -- 'Current', '30-59', '60-89', '90+'
    
    -- Terminations & Loss
    zero_balance_code VARCHAR(50),  -- e.g., 'Prepaid', 'Charged-off'
    zero_balance_date DATE,
    actual_loss_amount DECIMAL(15, 2),
    
    -- Lease Specifics
    is_lease BOOLEAN,
    original_residual_value DECIMAL(15, 2),
    actual_residual_value DECIMAL(15, 2),
    
    -- Governance
    last_updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Indexing for dashboard performance
CREATE INDEX IF NOT EXISTS idx_portfolio_issuer ON normalized_portfolio(issuer_name, trust_name);
CREATE INDEX IF NOT EXISTS idx_portfolio_period ON normalized_portfolio(reporting_period_date);
CREATE INDEX IF NOT EXISTS idx_portfolio_asset ON normalized_portfolio(asset_number);
