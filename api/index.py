from flask import Flask, request, jsonify
import csv
import os

app = Flask(__name__)

# Note: Vercel serverless functions have a read-only filesystem except for /tmp.
# For demonstration/testing, we use /tmp on Vercel or the local directory otherwise.
IS_VERCEL = os.environ.get('VERCEL') == '1'
CSV_FILENAME = '/tmp/attendance_history.csv' if IS_VERCEL else 'attendance_history.csv'

# MOCKED / ANONYMIZED STUDENT DATA
# Real student data and teacher names have been removed to protect privacy.
STUDENT_GROUPS = {
    "Group A (Mocked)": [
        ("REG001", "Student One"),
        ("REG002", "Student Two"),
        ("REG003", "Student Three"),
        ("REG004", "Student Four"),
        ("REG005", "Student Five")
    ],
    "Group B (Mocked)": [
        ("REG101", "Student Alpha"),
        ("REG102", "Student Beta"),
        ("REG103", "Student Gamma"),
        ("REG104", "Student Delta")
    ]
}

@app.route('/api/groups', methods=['GET'])
def get_groups():
    return jsonify(STUDENT_GROUPS)

@app.route('/api/attendance', methods=['POST'])
def save_attendance():
    data = request.json
    records = data.get('records', [])
    
    if not records:
        return jsonify({"error": "No records provided"}), 400

    file_exists = os.path.exists(CSV_FILENAME)
    
    try:
        with open(CSV_FILENAME, mode="a", newline="", encoding="utf-8") as csvfile:
            fieldnames = ["Date", "Group", "Reg No", "Student Name", "Status"]
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            
            if not file_exists:
                writer.writeheader()
                
            for rec in records:
                writer.writerow(rec)
                
        return jsonify({"message": f"Successfully saved {len(records)} records."}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/history', methods=['GET'])
def get_history():
    if not os.path.exists(CSV_FILENAME):
        return jsonify([])
        
    records = []
    try:
        with open(CSV_FILENAME, mode="r", encoding="utf-8") as csvfile:
            reader = csv.DictReader(csvfile)
            for row in reader:
                records.append(row)
        return jsonify(records), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# For local testing
if __name__ == '__main__':
    app.run(debug=True, port=5000)
