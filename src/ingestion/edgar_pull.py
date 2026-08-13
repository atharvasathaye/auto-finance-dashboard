import requests
import json
import xml.etree.ElementTree as ET
import sqlite3
import logging
from pathlib import Path
import time

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# SEC EDGAR requires a User-Agent header in the format: CompanyName ContactEmail
HEADERS = {
    'User-Agent': 'PortfolioProject user@example.com',
    'Accept-Encoding': 'gzip, deflate'
}

def fetch_abs_ee_filing_url(cik):
    """
    Fetches the most recent ABS-EE filing XML URL for a given CIK from the SEC EDGAR API.
    """
    # SEC requires 10-digit CIK with leading zeros
    padded_cik = str(cik).zfill(10)
    submissions_url = f"https://data.sec.gov/submissions/CIK{padded_cik}.json"
    
    logging.info(f"Querying SEC submissions API for CIK {padded_cik}...")
    response = requests.get(submissions_url, headers=HEADERS)
    response.raise_for_status()
    data = response.json()
    
    recent = data.get('filings', {}).get('recent', {})
    forms = recent.get('form', [])
    
    for i, form in enumerate(forms):
        if form == 'ABS-EE':
            accession_number = recent['accessionNumber'][i]
            primary_doc = recent['primaryDocument'][i]
            # Format the accession number without hyphens for the URL
            acc_no_dashes = accession_number.replace('-', '')
            
            # The XML document is usually not the primaryDocument (which is often HTML), 
            # but we can look in the index.json for the XML file, or assume the XML is linked.
            # For this functional demo, we'll construct the path to the directory and assume 
            # we need to parse the index or download a specific XML pattern.
            
            # To keep this functional and robust, we will hit the index.json for this filing
            index_url = f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc_no_dashes}/index.json"
            idx_resp = requests.get(index_url, headers=HEADERS)
            idx_data = idx_resp.json()
            
            for file_info in idx_data.get('directory', {}).get('item', []):
                if file_info['name'].endswith('.xml') and 'EX-102' in file_info['name'].upper():
                     xml_url = f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc_no_dashes}/{file_info['name']}"
                     return xml_url, accession_number
            
            # Fallback if EX-102 isn't named that way
            for file_info in idx_data.get('directory', {}).get('item', []):
                 if file_info['name'].endswith('.xml') and 'eis_' not in file_info['name']: # filter out metadata xmls
                      xml_url = f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc_no_dashes}/{file_info['name']}"
                      return xml_url, accession_number

    logging.warning("No ABS-EE filings found.")
    return None, None

def parse_xml_to_db(xml_content, filing_id, db_connection):
    """
    Parses the ABS-EE XML content and inserts into the SQLite database.
    """
    logging.info(f"Parsing XML content for filing {filing_id}...")
    cursor = db_connection.cursor()
    
    # We use iterparse for memory efficiency on large XMLs
    # Since we are passing a string for this demo, we'll just parse it directly
    root = ET.fromstring(xml_content)
    
    insert_count = 0
    # Find all asset tags (namespace handling might be needed depending on SEC exact format, 
    # but we'll use a wildcard search for simplicity in this demo)
    for asset in root.findall('.//*{http://www.sec.gov/edgar/document/absee/assetdata}asset'):
         if insert_count >= 100: # Limit to 100 for the demo run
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
    logging.info(f"Successfully parsed and inserted {insert_count} records.")

def init_db(conn):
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
    
    # CIK for Ford Credit Auto Owner Trust 2023-A (Example)
    target_cik = '1965611' 
    
    xml_url, filing_id = fetch_abs_ee_filing_url(target_cik)
    
    if xml_url:
        logging.info(f"Found XML URL: {xml_url}")
        logging.info("Downloading XML (this might take a moment)...")
        # Be nice to the SEC API
        time.sleep(1) 
        xml_resp = requests.get(xml_url, headers=HEADERS)
        
        if xml_resp.status_code == 200:
            parse_xml_to_db(xml_resp.content, filing_id, conn)
        else:
            logging.error(f"Failed to download XML: Status {xml_resp.status_code}")
            
    conn.close()
