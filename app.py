from flask import Flask, render_template, request
import sqlite3
import re
import os

app = Flask(__name__)

# Point directly to your local persistent database file path
DB_PATH = "factory_vault.db"

# =========================================================================
# 100% OFFLINE SQL COLUMN SYMBOL CRAWLER ENGINE
# =========================================================================

def parse_text_for_symbols(combined_text: str):
    """Scans combined row text strings to identify symbol targets and build the matrix."""
    rows = []
    
    # Pattern 1: Capture checkboxes [ ] and evaluate content strings
    checkbox_matches = re.finditer(r'\[\s*\]\s*([a-zA-Z\s;\:\_\,]+)', combined_text, re.IGNORECASE)
    for match in checkbox_matches:
        phrase = match.group(1).strip()
        
        if "accept" in phrase.lower() or "reject" in phrase.lower():
            title = "Part"
            if "reject" in phrase.lower():
                title = "Rejected Part"
                
            rows.append({
                "type": "L Attribute (Accept or Reject)", "title": title,
                "uom": "N/A", "lsl": "", "target": "", "usl": "", "req_cert": "",
                "method": "N/A", "gdt": "", "ref_no": ""
            })
            
            if "qty" in phrase.lower() or "quantity" in phrase.lower():
                rows.append({
                    "type": "L Whole Number Entry", "title": "Quantity",
                    "uom": "EA", "lsl": "", "target": "", "usl": "", "req_cert": "",
                    "method": "Visual / Count", "gdt": "", "ref_no": ""
                })
        
        elif "pmo" in phrase.lower():
            rows.append({
                "type": "L Free Text Entry", "title": "PMO Number",
                "uom": "N/A", "lsl": "", "target": "", "usl": "", "req_cert": "",
                "method": "Record Entry", "gdt": "", "ref_no": ""
            })

    # Pattern 2: Capture Tool Serial Numbers followed by underscores
    tool_matches = re.finditer(r'([a-zA-Z0-9\s\/]+S\/No\.)\s*\:?\s*\_+', combined_text, re.IGNORECASE)
    for match in tool_matches:
        tool_title = match.group(1).strip()
        rows.append({
            "type": "L Character Entry", "title": tool_title,
            "uom": "N/A", "lsl": "", "target": "", "usl": "", 
            "req_cert": "Yes", "method": "Verification log", "gdt": "", "ref_no": ""
        })

    # Fallback default: If checkboxes are hidden but raw underlines exist directly
    if not rows and "_" in combined_text:
        underline_matches = re.finditer(r'([a-zA-Z0-9\s]+)\s*\:\s*\_+', combined_text)
        for match in underline_matches:
            label = match.group(1).strip()
            rows.append({
                "type": "L Free Text Entry", "title": label if label else "Data Entry Field",
                "uom": "N/A", "lsl": "", "target": "", "usl": "", "req_cert": "",
                "method": "Manual Input", "gdt": "", "ref_no": ""
            })

    return rows

# =========================================================================
# FLASK REAL-TIME LOCAL DATABASE QUERY INTERFACE
# =========================================================================

@app.route("/", methods=["GET", "POST"])
def index():
    search_id = ""
    table_rows = []
    error_msg = None
    success_msg = None
    matched_row_data = {}

    if request.method == "POST":
        search_id = request.form.get("subtask_id", "").strip()
        
        if not search_id:
            error_msg = "Please specify a Subtask ID to look up records."
        elif not os.path.exists(DB_PATH):
            error_msg = "Database File Not Found: Please execute 'python db_importer.py' to generate your local storage database first."
        else:
            try:
                # Establish runtime link directly to your local file database
                conn = sqlite3.connect(DB_PATH)
                conn.row_factory = sqlite3.Row  
                cursor = conn.cursor()
                
                # Dynamic matching query (normalises headers to snake_case format from Script 1)
                query = "SELECT * FROM subtask_ledger WHERE LOWER(TRIM(subtask_id)) = ?"
                cursor.execute(query, (search_id.lower(),))
                row = cursor.fetchone()
                
                if row:
                    matched_row_data = dict(row)
                    
                    # Merge active database columns together into a string token stream
                    combined_text_payload = " ".join([str(v) for v in matched_row_data.values() if v is not None])
                    
                    # Trigger regex extraction pipelines
                    table_rows = parse_text_for_symbols(combined_text_payload)
                    
                    if table_rows:
                        success_msg = f"Local DB fetch successful! Loaded records from SQLite file for Subtask: '{search_id}'."
                    else:
                        error_msg = "Subtask row retrieved, but no valid target symbols matching '[]' or '___' were found."
                else:
                    error_msg = f"Record Missing: Subtask ID '{search_id}' was not located inside your local SQL database table."
                
                conn.close()
            except Exception as e:
                error_msg = f"Local database read error exception occurred: {str(e)}"

    return render_template(
        "index.html",
        search_id=search_id,
        table_rows=table_rows,
        matched_row_data=matched_row_data,
        error_msg=error_msg,
        success_msg=success_msg
    )

if __name__ == "__main__":
    app.run(debug=True, port=5000)
