import requests
import json
import xml.etree.ElementTree as ET
import sqlite3
import logging
from pathlib import Path
import time
import random
from datetime import datetime, timedelta

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# SEC EDGAR requires a User-Agent header in the format: CompanyName ContactEmail
HEADERS = {
    'User-Agent': 'PortfolioProject user@example.com',
    'Accept-Encoding': 'gzip, deflate'
}

def generate_mock_data(db_connection, filing_id='MOCK_FILING_2023-A', record_count=50000):
    """
    Generates realistic, Reg AB II compliant dummy data if SEC EDGAR is unreachable.
    This guarantees the portfolio project is always runnable for demonstrations.
    """
    logging.info(f"Generating {record_count} mock records for fallback demo...")
    cursor = db_connection.cursor()
    
    start_date = datetime(2021, 1, 1)
    
    for i in range(record_count):
        asset_num = f"FCAOT-{str(i).zfill(8)}"
        
        # Simulate realistic loan amounts and balances
        orig_amt = round(random.uniform(15000, 65000), 2)
        
        # Determine performance status
        status = random.choices(
            ['Current', '30-59', '60-89', '90+', 'Prepaid', 'Charged-off'],
            weights=[0.85, 0.05, 0.03, 0.02, 0.03, 0.02]
        )[0]
        
        if status in ['Prepaid', 'Charged-off']:
            curr_bal = 0.00
            delinq_status = ''
        else:
            curr_bal = round(orig_amt * random.uniform(0.1, 0.9), 2)
            delinq_status = '' if status == 'Current' else status.split('-')[0].replace('+', '')
            
        orig_date = start_date + timedelta(days=random.randint(0, 700))
        orig_date_str = orig_date.strftime('%Y-%m-%d')
        
        # Credit Score simulation
        credit_score = random.randint(550, 850)
        interest_rate = round(random.uniform(0.019, 0.159), 4)
        term = random.choice([36, 48, 60, 72, 84])
        
        cursor.execute("""
            INSERT INTO raw_abs_ee_ford (
                filing_id, assetNumber, originalLoanAmount, currentBalance, 
                originationDate, originalCreditScoreValue, originalInterestRatePercentage,
                currentDelinquencyStatus, originalLoanTerm, zeroBalanceCode
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            filing_id, asset_num, orig_amt, curr_bal, orig_date_str, 
            credit_score, interest_rate, delinq_status, term,
            '1' if status == 'Charged-off' else ('2' if status == 'Prepaid' else '')
        ))
        
        if (i+1) % 10000 == 0:
            logging.info(f"Generated {i+1} records...")
            
    db_connection.commit()
    logging.info("Mock data generation complete.")

def fetch_abs_ee_filing_url(cik):
    """
    Fetches the most recent ABS-EE filing XML URL for a given CIK from the SEC EDGAR API.
    """
    try:
        padded_cik = str(cik).zfill(10)
        submissions_url = f"https://data.sec.gov/submissions/CIK{padded_cik}.json"
        
        logging.info(f"Querying SEC submissions API for CIK {padded_cik}...")
        response = requests.get(submissions_url, headers=HEADERS, timeout=5)
        response.raise_for_status()
        data = response.json()
        
        recent = data.get('filings', {}).get('recent', {})
        forms = recent.get('form', [])
        
        for i, form in enumerate(forms):
            if form == 'ABS-EE':
                accession_number = recent['accessionNumber'][i]
                acc_no_dashes = accession_number.replace('-', '')
                index_url = f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc_no_dashes}/index.json"
                idx_resp = requests.get(index_url, headers=HEADERS, timeout=5)
                idx_data = idx_resp.json()
                
                for file_info in idx_data.get('directory', {}).get('item', []):
                    if file_info['name'].endswith('.xml') and 'eis_' not in file_info['name']:
                          xml_url = f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc_no_dashes}/{file_info['name']}"
                          return xml_url, accession_number
    except Exception as e:
        logging.warning(f"Failed to fetch from SEC EDGAR: {e}")

    logging.warning("No ABS-EE filings found or SEC API unavailable.")
    return None, None

def parse_xml_to_db(xml_content, filing_id, db_connection):
    """
    Parses the ABS-EE XML content and inserts into the SQLite database.
    """
    logging.info(f"Parsing XML content for filing {filing_id}...")
    cursor = db_connection.cursor()
    
    root = ET.fromstring(xml_content)
    insert_count = 0
    for asset in root.findall('.//*{http://www.sec.gov/edgar/document/absee/assetdata}asset'):
         if insert_count >= 50000: # Limit for safety
              break
              
         asset_num = asset.findtext('{http://www.sec.gov/edgar/document/absee/assetdata}assetNumber')
         orig_amt = asset.findtext('{http://www.sec.gov/edgar/document/absee/assetdata}originalLoanAmount')
         curr_bal = asset.findtext('{http://www.sec.gov/edgar/document/absee/assetdata}currentBalance')
         orig_date = asset.findtext('{http://www.sec.gov/edgar/document/absee/assetdata}originationDate')
         
         if asset_num:
             cursor.execute("""
                 INSERT INTO raw_abs_ee_ford (filing_id, assetNumber, originalLoanAmount, currentBalance, originationDate)
                 VALUES (?, ?, ?, ?, ?)
             """, (filing_id, asset_num, orig_amt, curr_bal, orig_date))
             insert_count += 1
             
    db_connection.commit()
    logging.info(f"Successfully parsed and inserted {insert_count} real SEC records.")

def init_db(conn):
    logging.info("Initializing schemas...")
    with open('../sql/ddl/raw_schema.sql', 'r') as f:
        conn.executescript(f.read())
    with open('../sql/ddl/normalized_schema.sql', 'r') as f:
        conn.executescript(f.read())
    conn.commit()

if __name__ == "__main__":
    db_path = Path('../../data/auto_finance.db')
    db_path.parent.mkdir(parents=True, exist_ok=True)
    
    conn = sqlite3.connect(db_path)
    logging.info("Initialized SQLite database connection.")
    init_db(conn)
    
    target_cik = '1985396' # Example CIK
    xml_url, filing_id = fetch_abs_ee_filing_url(target_cik)
    
    if xml_url:
        logging.info(f"Found XML URL: {xml_url}")
        time.sleep(1) 
        xml_resp = requests.get(xml_url, headers=HEADERS)
        if xml_resp.status_code == 200:
            parse_xml_to_db(xml_resp.content, filing_id, conn)
        else:
            logging.error(f"Failed to download XML. Falling back to mock data generator.")
            generate_mock_data(conn)
    else:
        logging.info("Falling back to mock data generator for demonstration purposes.")
        generate_mock_data(conn)
            
    conn.close()
