import sqlite3
import pandas as pd
import logging
from pathlib import Path

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def generate_reconciliation_report(db_path, output_path):
    """
    Queries the VW_RECONCILIATION_MOM view and exports a formatted Excel report.
    This completes the 'Excel reconciliation' component of the project stack.
    """
    logging.info("Connecting to database to generate reconciliation report...")
    
    try:
        conn = sqlite3.connect(db_path)
        
        # Query the validation view
        query = "SELECT * FROM vw_reconciliation_mom"
        df = pd.read_sql_query(query, conn)
        
        if df.empty:
            logging.warning("No data found in vw_reconciliation_mom view. Ensure ETL has run.")
            return
            
        logging.info(f"Retrieved {len(df)} rows for reconciliation.")
        
        # Export to Excel with some basic formatting
        output_file = Path(output_path) / 'Month_Over_Month_Reconciliation.xlsx'
        
        with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='MoM_Reconciliation', index=False)
            
            # Access the workbook and worksheet to apply formatting
            workbook = writer.book
            worksheet = writer.sheets['MoM_Reconciliation']
            
            # Format currency columns
            for col_idx, col_name in enumerate(df.columns, 1):
                if 'balance' in col_name.lower() or 'amount' in col_name.lower():
                    for row_idx in range(2, len(df) + 2): # +2 for header and 1-based index
                        cell = worksheet.cell(row=row_idx, column=col_idx)
                        cell.number_format = '"$"#,##0.00'
                        
            # Adjust column widths
            for col in worksheet.columns:
                max_length = 0
                column = col[0].column_letter # Get the column name
                for cell in col:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except:
                        pass
                adjusted_width = (max_length + 2)
                worksheet.column_dimensions[column].width = adjusted_width

        logging.info(f"Successfully generated Excel report at {output_file}")
        
    except Exception as e:
        logging.error(f"Failed to generate report: {e}")
    finally:
        if 'conn' in locals():
            conn.close()

if __name__ == "__main__":
    db_path = Path('../../data/auto_finance.db')
    output_path = Path('.')
    generate_reconciliation_report(db_path, output_path)
