import pandas as pd
import sqlite3
import os

def import_excel_to_sql(excel_path="data_excel.xlsx", db_path="factory_vault.db"):
    """Reads local Excel ledger data and drops it directly into a clean SQL table."""
    if not os.path.exists(excel_path):
        print(f"❌ Error: Source file '{excel_path}' not found in current directory.")
        return

    try:
        print(f"📖 Reading source layout from: '{excel_path}'...")
        df = pd.read_excel(excel_path)
        
        # Sanitize and clean column headers for SQL compliance
        df.columns = [
            str(c).strip().lower().replace(" ", "_").replace("'", "").replace('"', "") 
            for c in df.columns
        ]
        
        # Connect to local SQLite database (creates factory_vault.db locally if missing)
        print(f"💾 Connecting to Local SQL Engine: '{db_path}'...")
        conn = sqlite3.connect(db_path)
        
        # Dump dataframe straight into a structured SQL table
        df.to_sql("subtask_ledger", conn, if_exists="replace", index=False)
        conn.close()
        
        print("\n=========================================================")
        print("🎉 SUCCESS: Excel data successfully uploaded to SQL database!")
        print(f"Database Table: 'subtask_ledger' inside '{db_path}'")
        print("=========================================================")
        
    except Exception as e:
        print(f"❌ Critical ingestion database error occurred: {str(e)}")

if __name__ == "__main__":
    import_excel_to_sql()
