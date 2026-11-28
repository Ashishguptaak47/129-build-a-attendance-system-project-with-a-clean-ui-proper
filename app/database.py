import sqlite3
from datetime import datetime, date

def get_connection(db_path: str):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def init_db(db_path: str):
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.executescript("""
    CREATE TABLE IF NOT EXISTS members (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        member_code TEXT UNIQUE NOT NULL,
        full_name TEXT NOT NULL,
        email TEXT NOT NULL,
        department TEXT NOT NULL,
        role TEXT NOT NULL DEFAULT 'Member',
        is_active INTEGER NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS attendance (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        member_id INTEGER NOT NULL,
        attendance_date TEXT NOT NULL,
        check_in_time TEXT,
        status TEXT NOT NULL CHECK(status IN ('Present', 'Late', 'Absent', 'Excused')),
        notes TEXT,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(member_id) REFERENCES members(id) ON DELETE CASCADE,
        UNIQUE(member_id, attendance_date)
    );

    CREATE INDEX IF NOT EXISTS idx_att_date ON attendance(attendance_date);
    CREATE INDEX IF NOT EXISTS idx_member_dept ON members(department);
    """)
    conn.commit()
    conn.close()

def seed_demo_data(db_path: str):
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) as cnt FROM members;")
    if cursor.fetchone()["cnt"] == 0:
        demo_members = [
            ("M-101", "Alex Rivera", "alex.rivera@example.com", "Engineering", "Full-Time"),
            ("M-102", "Sophia Chen", "sophia.chen@example.com", "Engineering", "Full-Time"),
            ("M-103", "Marcus Brody", "marcus.b@example.com", "Design", "Lead"),
            ("M-104", "Elena Gomez", "elena.g@example.com", "Marketing", "Manager"),
            ("M-105", "David Kim", "david.kim@example.com", "Product", "Full-Time"),
            ("M-106", "Zoe Vance", "zoe.vance@example.com", "Human Resources", "Associate")
        ]
        cursor.executemany(
            """INSERT INTO members (member_code, full_name, email, department, role)
               VALUES (?, ?, ?, ?, ?);""",
            demo_members
        )
        
        # Add sample attendance for today
        today_str = date.today().isoformat()
        now_str = datetime.now().strftime("%H:%M")
        sample_attendance = [
            (1, today_str, now_str, "Present", "On time"),
            (2, today_str, now_str, "Present", "Checked in via web"),
            (3, today_str, "09:42", "Late", "Traffic delay"),
            (4, today_str, None, "Excused", "Attending external conference"),
            (5, today_str, None, "Absent", "No notice")
        ]
        cursor.executemany(
            """INSERT INTO attendance (member_id, attendance_date, check_in_time, status, notes)
               VALUES (?, ?, ?, ?, ?);""",
            sample_attendance
        )
        conn.commit()
    conn.close()
