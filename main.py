"""
Offline Student Hour & Attendance Tracker - FastAPI Backend
===========================================================
100% Offline-First. Serves all assets locally.
"""

import os
import sys
import csv
import json
import sqlite3
import urllib.request
from io import StringIO
from pathlib import Path
from datetime import date
from contextlib import contextmanager

from fastapi import FastAPI, Request, Query
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

# ---------------------------------------------------------------------------
# Path Configuration
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent
if os.environ.get("VERCEL") == "1":
    DB_PATH = Path("/tmp/student_tracker.db")
    ROSTER_PATH = Path("/tmp/students.json")
else:
    DB_PATH = BASE_DIR / "student_tracker.db"
    ROSTER_PATH = BASE_DIR / "students.json"
STATIC_DIR = BASE_DIR / "static"
TEMPLATES_DIR = BASE_DIR / "templates"

try:
    STATIC_DIR.mkdir(exist_ok=True)
    TEMPLATES_DIR.mkdir(exist_ok=True)
except OSError:
    pass

# ---------------------------------------------------------------------------
# Asset Downloader – runs once on first startup
# ---------------------------------------------------------------------------
ASSETS = {
    "tailwind.min.js": "https://cdn.tailwindcss.com/3.4.17",
    "chart.js": "https://cdn.jsdelivr.net/npm/chart.js@4.4.7/dist/chart.umd.min.js",
}


def download_assets():
    """Download Tailwind and Chart.js to static/ if they are missing."""
    for filename, url in ASSETS.items():
        dest = STATIC_DIR / filename
        if dest.exists() and dest.stat().st_size > 1000:
            continue
        print(f"[asset-downloader] Downloading {filename} ...")
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req) as resp:
                dest.write_bytes(resp.read())
            print(f"[asset-downloader] Saved {filename} ({dest.stat().st_size:,} bytes)")
        except Exception as exc:
            print(f"[asset-downloader] WARNING: Could not download {filename}: {exc}")
            print("  -> You can manually place the file in the static/ directory.")


# ---------------------------------------------------------------------------
# SQLite Connection Helper
# ---------------------------------------------------------------------------
@contextmanager
def get_db():
    """Yield a connection with foreign keys enabled and row_factory set."""
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Database Initialisation & Seeding
# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
# Dynamic Student Roster Loader
# ---------------------------------------------------------------------------
def load_students_roster():
    """Load students list from students.json or copy from students_template.json."""
    roster_path = ROSTER_PATH
    template_path = BASE_DIR / "students_template.json"
    if not roster_path.exists():
        if template_path.exists():
            import shutil
            try:
                shutil.copy(str(template_path), str(roster_path))
            except Exception as e:
                print(f"[warning] Could not copy students template: {e}")
        else:
            return [("110725102001", "Sample Student")]
    
    try:
        with open(roster_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            return [tuple(x) for x in data]
    except Exception as e:
        print(f"[error] Failed to load students roster: {e}")
        return [("110725102001", "Sample Student")]

STUDENTS = load_students_roster()


def init_database():
    """Create tables and seed the student roster (no fake attendance data)."""
    with get_db() as conn:
        cur = conn.cursor()
        cur.executescript("""
            CREATE TABLE IF NOT EXISTS students (
                register_number TEXT PRIMARY KEY,
                student_name    TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS class_logs (
                log_id        INTEGER PRIMARY KEY AUTOINCREMENT,
                date          TEXT    NOT NULL,
                hour          INTEGER NOT NULL CHECK(hour BETWEEN 1 AND 7),
                teacher_name  TEXT    NOT NULL,
                subject_code  TEXT    NOT NULL,
                topic_covered TEXT    NOT NULL
            );
            CREATE TABLE IF NOT EXISTS attendance (
                attendance_id   INTEGER PRIMARY KEY AUTOINCREMENT,
                log_id          INTEGER NOT NULL REFERENCES class_logs(log_id),
                register_number TEXT    NOT NULL REFERENCES students(register_number),
                is_present      INTEGER NOT NULL CHECK(is_present IN (0, 1))
            );
        """)

        # Only seed when no students exist yet
        existing = cur.execute("SELECT COUNT(*) FROM students").fetchone()[0]
        if existing > 0:
            return

        # Seed student roster
        cur.executemany(
            "INSERT INTO students (register_number, student_name) VALUES (?, ?)",
            STUDENTS,
        )
        print(f"[db-init] Seeded {len(STUDENTS)} students from PILOT BATCH _AI & DS-SNB 401.")


# ---------------------------------------------------------------------------
# FastAPI Application
# ---------------------------------------------------------------------------
download_assets()
init_database()

app = FastAPI(title="Offline Student Tracker")
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


# ---- Pages ----------------------------------------------------------------
@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse(request, "index.html")


# ---- API: Students --------------------------------------------------------
@app.get("/api/students")
async def list_students():
    with get_db() as conn:
        rows = conn.execute(
            "SELECT register_number, student_name FROM students ORDER BY register_number"
        ).fetchall()
    return [dict(r) for r in rows]


# ---- API: Save Log --------------------------------------------------------
@app.post("/api/logs")
async def save_log(request: Request):
    body = await request.json()
    date_val = body["date"]
    hour = int(body["hour"])
    teacher = body["teacher_name"]
    subject = body["subject_code"]
    topic = body["topic_covered"]
    attendance_list = body["attendance"]   # [{register_number, is_present}, …]

    with get_db() as conn:
        cur = conn.cursor()
        # Check for duplicate log (same date + hour)
        dup = cur.execute(
            "SELECT log_id FROM class_logs WHERE date = ? AND hour = ?",
            (date_val, hour),
        ).fetchone()
        if dup:
            return JSONResponse(
                {"error": f"Hour {hour} on {date_val} is already logged (log #{dup['log_id']}). Delete it first to re-enter."},
                status_code=409,
            )

        cur.execute(
            "INSERT INTO class_logs (date, hour, teacher_name, subject_code, topic_covered) VALUES (?, ?, ?, ?, ?)",
            (date_val, hour, teacher, subject, topic),
        )
        log_id = cur.lastrowid
        for entry in attendance_list:
            cur.execute(
                "INSERT INTO attendance (log_id, register_number, is_present) VALUES (?, ?, ?)",
                (log_id, entry["register_number"], int(entry["is_present"])),
            )
    return {"status": "ok", "log_id": log_id}


# ---- API: Get Logs by Date ------------------------------------------------
@app.get("/api/logs")
async def get_logs(date: str = Query(None), q: str = Query(None)):
    with get_db() as conn:
        query_parts = ["SELECT * FROM class_logs WHERE 1=1"]
        params = []
        
        if date:
            query_parts.append("AND date = ?")
            params.append(date)
            
        if q:
            query_parts.append("""
                AND (
                    teacher_name LIKE ? OR 
                    subject_code LIKE ? OR 
                    topic_covered LIKE ? OR 
                    date LIKE ? OR
                    log_id IN (
                        SELECT a.log_id 
                        FROM attendance a 
                        JOIN students s ON a.register_number = s.register_number 
                        WHERE a.is_present = 0 AND (s.student_name LIKE ? OR s.register_number LIKE ?)
                    )
                )
            """)
            q_like = f"%{q}%"
            params.extend([q_like, q_like, q_like, q_like, q_like, q_like])
            
        query_parts.append("ORDER BY date DESC, hour")
        
        logs = conn.execute(" ".join(query_parts), params).fetchall()
        result = []
        for log in logs:
            log_dict = dict(log)
            att = conn.execute(
                """SELECT a.register_number, s.student_name, a.is_present
                   FROM attendance a
                   JOIN students s ON a.register_number = s.register_number
                   WHERE a.log_id = ?
                   ORDER BY s.register_number""",
                (log["log_id"],),
            ).fetchall()
            total = len(att)
            present = sum(1 for a in att if a["is_present"])
            absent_list = [
                {"register_number": a["register_number"], "student_name": a["student_name"]}
                for a in att if not a["is_present"]
            ]
            log_dict["total_students"] = total
            log_dict["present_count"] = present
            log_dict["absent_count"] = total - present
            log_dict["absentees"] = absent_list
            result.append(log_dict)
    return result


# ---- API: Delete Log -------------------------------------------------------
@app.delete("/api/logs/{log_id}")
async def delete_log(log_id: int):
    with get_db() as conn:
        cur = conn.cursor()
        existing = cur.execute(
            "SELECT log_id FROM class_logs WHERE log_id = ?", (log_id,)
        ).fetchone()
        if not existing:
            return JSONResponse({"error": f"Log #{log_id} not found."}, status_code=404)
        # Delete attendance records first (FK child), then the log
        cur.execute("DELETE FROM attendance WHERE log_id = ?", (log_id,))
        cur.execute("DELETE FROM class_logs WHERE log_id = ?", (log_id,))
    return {"status": "ok", "deleted_log_id": log_id}


# ---- API: Weekly Trend ----------------------------------------------------
@app.get("/api/insights/weekly-trend")
async def weekly_trend():
    with get_db() as conn:
        rows = conn.execute("""
            SELECT cl.date,
                   SUM(a.is_present) AS present,
                   COUNT(*)          AS total
            FROM attendance a
            JOIN class_logs cl ON a.log_id = cl.log_id
            GROUP BY cl.date
            ORDER BY cl.date
        """).fetchall()
    data = []
    for r in rows:
        pct = round(r["present"] / r["total"] * 100, 1) if r["total"] else 0
        data.append({"date": r["date"], "percentage": pct})
    return data


# ---- API: Teacher Hours ---------------------------------------------------
@app.get("/api/insights/teacher-hours")
async def teacher_hours():
    with get_db() as conn:
        rows = conn.execute("""
            SELECT teacher_name, COUNT(*) AS hours
            FROM class_logs
            GROUP BY teacher_name
            ORDER BY hours DESC
        """).fetchall()
    return [dict(r) for r in rows]


# ---- API: Export DB -------------------------------------------------------
@app.get("/api/export/db")
async def export_db():
    return FileResponse(
        str(DB_PATH),
        media_type="application/octet-stream",
        filename="student_tracker.db",
    )


# ---- API: Export CSV ------------------------------------------------------
@app.get("/api/export/csv")
async def export_csv():
    buf = StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Date", "Hour", "Teacher", "Subject", "Topic", "Register No", "Student Name", "Present"])

    with get_db() as conn:
        rows = conn.execute("""
            SELECT cl.date, cl.hour, cl.teacher_name, cl.subject_code, cl.topic_covered,
                   a.register_number, s.student_name, a.is_present
            FROM attendance a
            JOIN class_logs cl ON a.log_id = cl.log_id
            JOIN students s   ON a.register_number = s.register_number
            ORDER BY cl.date, cl.hour, s.register_number
        """).fetchall()
        for r in rows:
            writer.writerow([r["date"], r["hour"], r["teacher_name"], r["subject_code"],
                             r["topic_covered"], r["register_number"], r["student_name"],
                             "Yes" if r["is_present"] else "No"])

    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=attendance_report.csv"},
    )


# ---- API: Export JSON -----------------------------------------------------
@app.get("/api/export/json")
async def export_json():
    with get_db() as conn:
        logs = conn.execute("SELECT * FROM class_logs ORDER BY date, hour").fetchall()
        result = []
        for log in logs:
            d = dict(log)
            att = conn.execute("""
                SELECT a.register_number, s.student_name, a.is_present
                FROM attendance a
                JOIN students s ON a.register_number = s.register_number
                WHERE a.log_id = ?
                ORDER BY s.register_number
            """, (log["log_id"],)).fetchall()
            d["attendance"] = [dict(a) for a in att]
            result.append(d)
    return JSONResponse(
        content=result,
        headers={"Content-Disposition": "attachment; filename=attendance_data.json"},
    )


# ---------------------------------------------------------------------------
# Entry Point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    import uvicorn
    print("\n>>> Starting Offline Student Tracker on http://localhost:8000\n")
    uvicorn.run(app, host="127.0.0.1", port=8000)
