from flask import Flask, render_template, request, redirect
import sqlite3

app = Flask(__name__)

def get_db_connection():
    conn = sqlite3.connect('bincom_test.db')
    conn.row_factory = sqlite3.Row
    return conn

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/polling_unit', methods=['GET', 'POST'])
def polling_unit():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM polling_unit WHERE state_id = 25")
    polling_units = cursor.fetchall()
    
    result = None
    if request.method == 'POST':
        pu_id = request.form.get('polling_unit_id')
        cursor.execute("SELECT party_abbreviation, party_score FROM announced_pu_results WHERE polling_unit_uniqueid = ?", (pu_id,))
        result = cursor.fetchall()
    
    conn.close()
    return render_template('polling_unit.html', polling_units=polling_units, result=result)

@app.route('/lga_result', methods=['GET', 'POST'])
def lga_result():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM lga WHERE state_id = 25")
    lgas = cursor.fetchall()
    
    result = None
    if request.method == 'POST':
        lga_id = request.form.get('lga_id')
        cursor.execute("""
            SELECT party_abbreviation, SUM(party_score) as total_score 
            FROM announced_pu_results 
            WHERE polling_unit_uniqueid IN (
                SELECT uniqueid FROM polling_unit WHERE lga_id = ?
            )
            GROUP BY party_abbreviation
        """, (lga_id,))
        result = cursor.fetchall()
    
    conn.close()
    return render_template('lga_result.html', lgas=lgas, result=result)

# ==================== QUESTION 3 ====================
@app.route('/new_pu', methods=['GET', 'POST'])
def new_pu():
    if request.method == 'POST':
        pu_name = request.form.get('pu_name')
        lga_id = request.form.get('lga_id')
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Insert new polling unit
        cursor.execute("INSERT INTO polling_unit (polling_unit_name, lga_id, state_id) VALUES (?, ?, 25)", 
                      (pu_name, lga_id))
        new_pu_id = cursor.lastrowid
        
        # Insert party results
        parties = {
            'PDP': request.form.get('pdp', 0),
            'DPP': request.form.get('dpp', 0),
            'ACN': request.form.get('acn', 0)
        }
        
        for party, score in parties.items():
            if score:
                cursor.execute("""
                    INSERT INTO announced_pu_results (polling_unit_uniqueid, party_abbreviation, party_score)
                    VALUES (?, ?, ?)
                """, (new_pu_id, party, int(score)))
        
        conn.commit()
        conn.close()
        
        return redirect('/new_pu?success=1')
    
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM lga WHERE state_id = 25")
    lgas = cursor.fetchall()
    conn.close()
    
    return render_template('new_pu.html', lgas=lgas)

import os

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port)