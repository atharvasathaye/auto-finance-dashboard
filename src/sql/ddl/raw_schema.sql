-- Raw schema representing the exact layout of the incoming SEC EDGAR ABS-EE XML files.
-- All fields are initially ingested as text to prevent load failures, before being cast and mapped.

CREATE TABLE IF NOT EXISTS raw_abs_ee_ford (
    filing_id TEXT,
    assetNumber TEXT,
    reportingPeriodBeginningDate TEXT,
    reportingPeriodEndingDate TEXT,
    originatorName TEXT,
    originationDate TEXT,
    originalLoanAmount TEXT,
    originalLoanTerm TEXT,
    loanMaturityDate TEXT,
    originalInterestRatePercentage TEXT,
    interestCalculationTypeCode TEXT,
    originalInterestRateTypeCode TEXT,
    originalCreditScoreName TEXT,
    originalCreditScoreValue TEXT,
    -- (70+ additional fields defined by Reg AB II Item 1111(h))
    currentBalance TEXT,
    currentDelinquencyStatus TEXT,
    zeroBalanceCode TEXT,
    zeroBalanceEffectiveDate TEXT,
    chargedoffPrincipalAmount TEXT,
    load_timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS raw_abs_ee_gm (
    -- Similar structure, but potentially different field naming conventions 
    -- if the issuer uses custom XML tags before the standard tags were strictly enforced
    filing_id TEXT,
    asset_num TEXT,
    rep_period_start TEXT,
    rep_period_end TEXT,
    -- ...
    load_timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
);
