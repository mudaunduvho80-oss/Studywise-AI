import os
import sqlite3
from pathlib import Path
from datetime import datetime

BASE_DIR = Path(__file__).resolve().parent
INSTANCE_DIR = BASE_DIR / "instance"
DB_PATH = Path(os.getenv("DATABASE_PATH", INSTANCE_DIR / "studywise.db"))


def get_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_db():
    with get_db() as db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                summary TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT DEFAULT '',
                subject TEXT DEFAULT '',
                owner TEXT DEFAULT '',
                due_date TEXT DEFAULT '',
                priority TEXT NOT NULL DEFAULT 'Medium',
                status TEXT NOT NULL DEFAULT 'Pending',
                source_note_id INTEGER,
                created_at TEXT NOT NULL,
                FOREIGN KEY(source_note_id) REFERENCES notes(id) ON DELETE SET NULL
            );
        """)


def save_note(title, content, summary):
    with get_db() as db:
        cursor = db.execute(
            "INSERT INTO notes (title, content, summary, created_at) VALUES (?, ?, ?, ?)",
            (title, content, summary, datetime.now().isoformat(timespec="seconds")),
        )
        return cursor.lastrowid


def get_note(note_id):
    with get_db() as db:
        row = db.execute("SELECT * FROM notes WHERE id = ?", (note_id,)).fetchone()
        return dict(row) if row else None


def get_notes(limit=30):
    with get_db() as db:
        rows = db.execute(
            "SELECT id, title, summary, created_at FROM notes ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(row) for row in rows]


def create_task(title, description="", subject="", owner="", due_date="",
                priority="Medium", source_note_id=None):
    if priority not in {"Low", "Medium", "High"}:
        priority = "Medium"
    with get_db() as db:
        db.execute(
            """INSERT INTO tasks
               (title, description, subject, owner, due_date, priority, status, source_note_id, created_at)
               VALUES (?, ?, ?, ?, ?, ?, 'Pending', ?, ?)""",
            (title, description, subject, owner, due_date, priority, source_note_id,
             datetime.now().isoformat(timespec="seconds")),
        )


def get_tasks(status="all", priority="all", note_id=None):
    query = "SELECT * FROM tasks WHERE 1=1"
    params = []
    if status in {"Pending", "Done"}:
        query += " AND status = ?"
        params.append(status)
    if priority in {"Low", "Medium", "High"}:
        query += " AND priority = ?"
        params.append(priority)
    if note_id is not None:
        query += " AND source_note_id = ?"
        params.append(note_id)
    query += " ORDER BY CASE WHEN due_date = '' THEN 1 ELSE 0 END, due_date ASC, id DESC"
    with get_db() as db:
        rows = db.execute(query, params).fetchall()
        return [dict(row) for row in rows]


def update_task(task_id, title, description, subject, owner, due_date, priority, status):
    if priority not in {"Low", "Medium", "High"}:
        priority = "Medium"
    if status not in {"Pending", "Done"}:
        status = "Pending"
    with get_db() as db:
        db.execute(
            """UPDATE tasks
               SET title=?, description=?, subject=?, owner=?, due_date=?, priority=?, status=?
               WHERE id=?""",
            (title, description, subject, owner, due_date, priority, status, task_id),
        )


def toggle_task(task_id):
    with get_db() as db:
        db.execute(
            """UPDATE tasks SET status = CASE
               WHEN status = 'Done' THEN 'Pending' ELSE 'Done' END
               WHERE id = ?""",
            (task_id,),
        )


def delete_task(task_id):
    with get_db() as db:
        db.execute("DELETE FROM tasks WHERE id = ?", (task_id,))


def get_dashboard_data():
    with get_db() as db:
        total = db.execute("SELECT COUNT(*) FROM tasks").fetchone()[0]
        pending = db.execute("SELECT COUNT(*) FROM tasks WHERE status='Pending'").fetchone()[0]
        done = db.execute("SELECT COUNT(*) FROM tasks WHERE status='Done'").fetchone()[0]
        high = db.execute("SELECT COUNT(*) FROM tasks WHERE status='Pending' AND priority='High'").fetchone()[0]
        recent_tasks = db.execute(
            "SELECT * FROM tasks ORDER BY id DESC LIMIT 6"
        ).fetchall()
        recent_notes = db.execute(
            "SELECT id, title, summary, created_at FROM notes ORDER BY id DESC LIMIT 4"
        ).fetchall()
    return {
        "total_tasks": total,
        "pending_tasks": pending,
        "done_tasks": done,
        "high_priority": high,
        "recent_tasks": [dict(row) for row in recent_tasks],
        "recent_notes": [dict(row) for row in recent_notes],
    }
