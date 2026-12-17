import logging
import os
import random
import sqlite3
import time
import xml.etree.ElementTree as ET
from datetime import date, datetime
from io import BytesIO
from pathlib import Path

import requests

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# SEC EDGAR asks for a User-Agent naming the requester and a contact address.
# Set SEC_USER_AGENT to your own "Name email" to pull real filings.
HEADERS = {
    'User-Agent': os.environ.get('SEC_USER_AGENT', 'PortfolioProject user@example.com'),
    'Accept-Encoding': 'gzip, deflate',
}

MAX_RECORDS = 50000

RAW_FIELDS = [
    'assetNumber', 'reportingPeriodBeginningDate', 'reportingPeriodEndingDate',
    'originatorName', 'originationDate', 'originalLoanAmount', 'originalLoanTerm',
    'loanMaturityDate', 'originalInterestRatePercentage', 'originalCreditScoreName',
    'originalCreditScoreValue', 'currentBalance', 'currentDelinquencyStatus',
    'zeroBalanceCode', 'zeroBalanceEffectiveDate', 'chargedoffPrincipalAmount',
]
# Fields filed as dates. EDGAR uses MM-DD-YYYY or MM/YYYY; the database stores ISO dates.
DATE_FIELDS = {'reportingPeriodBeginningDate', 'reportingPeriodEndingDate', 'originationDate',
               'loanMaturityDate', 'zeroBalanceEffectiveDate'}
# EDGAR XML tag for each raw column, where the two differ.
XML_TAGS = {'currentBalance': 'reportingPeriodActualEndBalanceAmount',
            'zeroBalanceCode': 'zeroBalanceCode',
            'chargedoffPrincipalAmount': 'chargedoffPrincipalAmount'}


def to_iso_date(value):
    """Convert EDGAR date strings (MM-DD-YYYY, MM/DD/YYYY, MM/YYYY, YYYY-MM-DD) to YYYY-MM-DD."""
    if not value:
        return value
    value = value.strip()
    for fmt in ('%Y-%m-%d', '%m-%d-%Y', '%m/%d/%Y', '%m/%Y', '%m-%Y'):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            continue
    return value


def insert_rows(conn, filing_id, rows):
    cols = ['filing_id'] + RAW_FIELDS
    sql = f"INSERT INTO raw_abs_ee_ford ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})"
    conn.executemany(sql, ([filing_id] + [r.get(c) for c in RAW_FIELDS] for r in rows))
    conn.commit()


def month_end(year, month):
    nxt = date(year + month // 12, month % 12 + 1, 1)
    return date.fromordinal(nxt.toordinal() - 1)


def generate_mock_data(conn, filing_id='MOCK_FILING_2023-A', loan_count=20000, periods=6, seed=42):
    """
    Generates a Reg AB II style loan tape for one pool over several monthly reporting periods,
    for demos when SEC EDGAR is unreachable. Balances amortize on schedule; each month some
    loans prepay or charge off, appear once with a zero balance and code, then leave the tape.
    """
    logging.info(f"Generating {loan_count} mock loans over {periods} monthly periods...")
    rng = random.Random(seed)
    loans = []
    for i in range(loan_count):
        amount = round(rng.uniform(15000, 65000), 2)
        rate = round(rng.uniform(0.019, 0.159), 4)
        term = rng.choice([36, 48, 60, 72, 84])
        r = rate / 12
        payment = amount * r / (1 - (1 + r) ** -term)
        age = rng.randint(6, 24)  # months seasoned at the first reporting period
        balance = amount * (1 + r) ** age - payment * ((1 + r) ** age - 1) / r
        loans.append({
            'assetNumber': f"FCAOT-{str(i).zfill(8)}",
            'originatorName': 'Ford Motor Credit Company LLC',
            'originationDate': date(2023, 1, 1).replace(month=1 + (i % 12)).isoformat(),
            'originalLoanAmount': amount, 'originalLoanTerm': term,
            'originalInterestRatePercentage': rate,
            'originalCreditScoreName': 'FICO', 'originalCreditScoreValue': rng.randint(550, 850),
            'rate': r, 'payment': payment, 'balance': max(balance, 0.0), 'dpd': 0,
        })

    total = 0
    for p in range(periods):
        year, month = 2025 + (p // 12), 1 + (p % 12)
        begin, end = date(year, month, 1).isoformat(), month_end(year, month).isoformat()
        rows, survivors = [], []
        for ln in loans:
            interest = ln['balance'] * ln['rate']
            new_balance = max(ln['balance'] - (ln['payment'] - interest), 0.0)
            event = rng.random()
            zero_code, loss = '', ''
            if ln['dpd'] >= 90 and event < 0.35:
                zero_code, loss, new_balance = '4', round(ln['balance'] * 0.55, 2), 0.0
            elif event < 0.015 or new_balance < 1:
                zero_code, new_balance = '1', 0.0
            if not zero_code:
                roll = rng.random()
                if ln['dpd'] == 0:
                    ln['dpd'] = 30 if roll < 0.03 else 0
                else:
                    ln['dpd'] = min(ln['dpd'] + 30, 120) if roll < 0.45 else (0 if roll < 0.8 else ln['dpd'])
            rows.append({
                **{k: ln[k] for k in ('assetNumber', 'originatorName', 'originationDate',
                                      'originalLoanAmount', 'originalLoanTerm',
                                      'originalInterestRatePercentage', 'originalCreditScoreName',
                                      'originalCreditScoreValue')},
                'reportingPeriodBeginningDate': begin, 'reportingPeriodEndingDate': end,
                'currentBalance': round(new_balance, 2),
                'currentDelinquencyStatus': '' if zero_code else ln['dpd'],
                'zeroBalanceCode': zero_code,
                'zeroBalanceEffectiveDate': end if zero_code else '',
                'chargedoffPrincipalAmount': loss,
            })
            if not zero_code:
                ln['balance'] = new_balance
                survivors.append(ln)
        insert_rows(conn, filing_id, rows)
        total += len(rows)
        logging.info(f"Period ending {end}: {len(rows)} loans on tape, {len(rows) - len(survivors)} paid off or charged off")
        loans = survivors
    logging.info(f"Mock data generation complete: {total} rows.")


def fetch_abs_ee_filing_url(cik):
    """Finds the newest ABS-EE filing for a CIK and returns its asset data (EX-102) XML URL."""
    try:
        padded_cik = str(cik).zfill(10)
        submissions_url = f"https://data.sec.gov/submissions/CIK{padded_cik}.json"
        logging.info(f"Querying SEC submissions API for CIK {padded_cik}...")
        response = requests.get(submissions_url, headers=HEADERS, timeout=30)
        response.raise_for_status()
        recent = response.json().get('filings', {}).get('recent', {})
        for i, form in enumerate(recent.get('form', [])):
            if form != 'ABS-EE':
                continue
            accession_number = recent['accessionNumber'][i]
            acc_no_dashes = accession_number.replace('-', '')
            base = f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{acc_no_dashes}"
            idx_resp = requests.get(f"{base}/index.json", headers=HEADERS, timeout=30)
            idx_resp.raise_for_status()
            names = [f['name'] for f in idx_resp.json().get('directory', {}).get('item', [])]
            xmls = [n for n in names if n.lower().endswith('.xml') and n != 'primary_doc.xml']
            # The asset-level data is exhibit 102; exhibit 103 is the asset related document.
            xmls.sort(key=lambda n: ('102' not in n, n))
            if xmls:
                return f"{base}/{xmls[0]}", accession_number
    except Exception as e:
        logging.warning(f"Failed to fetch from SEC EDGAR: {e}")
    logging.warning("No ABS-EE filings found or SEC API unavailable.")
    return None, None


def parse_xml_to_db(xml_content, filing_id, conn):
    """Streams ABS-EE asset records into raw_abs_ee_ford. Returns the number of records loaded."""
    logging.info(f"Parsing XML content for filing {filing_id}...")
    rows = []
    for _, elem in ET.iterparse(BytesIO(xml_content), events=('end',)):
        if not elem.tag.endswith('}assets') and not elem.tag.endswith('}asset'):
            continue
        ns = elem.tag[:elem.tag.index('}') + 1]
        row = {}
        for field in RAW_FIELDS:
            node = elem.find(f'.//{ns}{XML_TAGS.get(field, field)}')
            value = node.text if node is not None else None
            row[field] = to_iso_date(value) if field in DATE_FIELDS else value
        elem.clear()
        if row['assetNumber']:
            rows.append(row)
        if len(rows) >= MAX_RECORDS:
            break
    insert_rows(conn, filing_id, rows)
    logging.info(f"Successfully parsed and inserted {len(rows)} real SEC records.")
    return len(rows)


def init_db(conn, sql_dir):
    logging.info("Initializing schemas...")
    for name in ('raw_schema.sql', 'normalized_schema.sql'):
        conn.executescript((sql_dir / name).read_text())
    # Each run reloads the raw tape, so reruns never stack duplicate records.
    conn.execute("DELETE FROM raw_abs_ee_ford")
    conn.commit()


if __name__ == "__main__":
    here = Path(__file__).resolve().parent
    db_path = here.parent.parent / 'data' / 'auto_finance.db'
    db_path.parent.mkdir(parents=True, exist_ok=True)
    # The database is a build output: rebuild it from scratch so schema changes always apply.
    db_path.unlink(missing_ok=True)

    conn = sqlite3.connect(db_path)
    logging.info("Initialized SQLite database connection.")
    init_db(conn, here.parent / 'sql' / 'ddl')

    target_cik = os.environ.get('ABS_EE_CIK', '1985396')
    loaded = 0
    if os.environ.get('OFFLINE') != '1':
        xml_url, filing_id = fetch_abs_ee_filing_url(target_cik)
        if xml_url:
            logging.info(f"Found XML URL: {xml_url}")
            time.sleep(1)
            try:
                xml_resp = requests.get(xml_url, headers=HEADERS, timeout=300)
                xml_resp.raise_for_status()
                loaded = parse_xml_to_db(xml_resp.content, filing_id, conn)
            except Exception as e:
                logging.error(f"Failed to download or parse XML: {e}")
    if not loaded:
        logging.info("Falling back to mock data generator for demonstration purposes.")
        generate_mock_data(conn)
    conn.close()
