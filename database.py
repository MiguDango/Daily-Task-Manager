
import sqlite3
from contextlib import closing
from pathlib import Path

from models import build_task

DEFAULT_DB = Path(__file__).with_name("tasks.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS tasks (
    task_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    title       TEXT NOT NULL CHECK (length(trim(title)) > 0),
    description TEXT NOT NULL DEFAULT '',
    due_date    TEXT NOT NULL DEFAULT '',
    task_type   TEXT NOT NULL CHECK (task_type IN ('General', 'School')),
    subject     TEXT NOT NULL DEFAULT '',
    completed   INTEGER NOT NULL DEFAULT 0 CHECK (completed IN (0, 1)),
    alarm_at    TEXT NOT NULL DEFAULT '',
    alarm_fired INTEGER NOT NULL DEFAULT 0 CHECK (alarm_fired IN (0, 1)),
    deleted_at  TEXT NOT NULL DEFAULT ''
);
"""

# Columns added after the first version; applied to an older tasks.db if missing.
MIGRATIONS = {
    "alarm_at": "ALTER TABLE tasks ADD COLUMN alarm_at TEXT NOT NULL DEFAULT ''",
    "alarm_fired": ("ALTER TABLE tasks ADD COLUMN alarm_fired INTEGER NOT NULL DEFAULT 0 "
                    "CHECK (alarm_fired IN (0, 1))"),
    "deleted_at": "ALTER TABLE tasks ADD COLUMN deleted_at TEXT NOT NULL DEFAULT ''",
}

COLUMNS = ("task_id, title, description, due_date, task_type, subject, completed, "
           "alarm_at, alarm_fired, deleted_at")


class DatabaseError(Exception):
    """Raised when an SQLite operation fails; message is safe to show a user."""


class TaskRepository:
    def __init__(self, db_path=DEFAULT_DB):
        self.db_path = str(db_path)
        self._run(lambda conn: conn.executescript(SCHEMA))
        self._run(self._migrate)

    @staticmethod
    def _migrate(conn):
        existing = {row[1] for row in conn.execute("PRAGMA table_info(tasks)")}
        for column, statement in MIGRATIONS.items():
            if column not in existing:
                conn.execute(statement)

    def _run(self, action):
        """Open a connection, run action(conn) in a transaction, always close.

        `with conn:` commits on success and rolls back if an exception occurs.
        """
        try:
            with closing(sqlite3.connect(self.db_path)) as conn:
                conn.execute("PRAGMA foreign_keys = ON")
                with conn:
                    return action(conn)
        except sqlite3.Error as error:
            raise DatabaseError(f"Database error: {error}") from error

    @staticmethod
    def _row_to_task(row):
        (task_id, title, description, due_date, task_type, subject, completed,
         alarm_at, alarm_fired, deleted_at) = row
        return build_task(task_type, title, description, due_date, bool(completed),
                          task_id, subject, alarm_at, bool(alarm_fired), deleted_at)

    @staticmethod
    def _values(task):
        return (task.title, task.description, task.due_date, task.task_type,
                getattr(task, "subject", ""), int(task.completed),
                task.alarm_at, int(task.alarm_fired), task.deleted_at)

    # ---- Create ----
    def add(self, task):
        def action(conn):
            cursor = conn.execute(
                "INSERT INTO tasks(title, description, due_date, task_type, subject, "
                "completed, alarm_at, alarm_fired, deleted_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", self._values(task))
            return cursor.lastrowid
        task.task_id = self._run(action)
        return task.task_id

    def add_many(self, tasks):
        """Insert several tasks in ONE transaction (all succeed or none do)."""
        def action(conn):
            for task in tasks:
                conn.execute(
                    "INSERT INTO tasks(title, description, due_date, task_type, subject, "
                    "completed, alarm_at, alarm_fired, deleted_at) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", self._values(task))
        self._run(action)

    # ---- Read ----
    def list_all(self):
        """Active (not archived) tasks."""
        rows = self._run(lambda conn: conn.execute(
            f"SELECT {COLUMNS} FROM tasks WHERE deleted_at = '' ORDER BY task_id").fetchall())
        return [self._row_to_task(row) for row in rows]

    def list_archived(self):
        rows = self._run(lambda conn: conn.execute(
            f"SELECT {COLUMNS} FROM tasks WHERE deleted_at != '' "
            "ORDER BY deleted_at DESC").fetchall())
        return [self._row_to_task(row) for row in rows]

    def get(self, task_id):
        """Any task by id, active or archived."""
        row = self._run(lambda conn: conn.execute(
            f"SELECT {COLUMNS} FROM tasks WHERE task_id = ?", (task_id,)).fetchone())
        return self._row_to_task(row) if row else None

    def list_due_alarms(self, now_text):
        """Active, unfinished tasks whose un-fired alarm time has been reached.

        now_text is 'YYYY-MM-DD HH:MM'; this format sorts correctly as text.
        """
        rows = self._run(lambda conn: conn.execute(
            f"SELECT {COLUMNS} FROM tasks WHERE deleted_at = '' AND completed = 0 "
            "AND alarm_at != '' AND alarm_fired = 0 AND alarm_at <= ? ORDER BY alarm_at",
            (now_text,)).fetchall())
        return [self._row_to_task(row) for row in rows]

    # ---- Update ----
    def update(self, task):
        def action(conn):
            return conn.execute(
                "UPDATE tasks SET title = ?, description = ?, due_date = ?, task_type = ?, "
                "subject = ?, completed = ?, alarm_at = ?, alarm_fired = ?, deleted_at = ? "
                "WHERE task_id = ?", self._values(task) + (task.task_id,)).rowcount
        return self._run(action) > 0

    def set_completed(self, task_id):
        return self._run(lambda conn: conn.execute(
            "UPDATE tasks SET completed = 1 WHERE task_id = ? AND deleted_at = ''",
            (task_id,)).rowcount) > 0

    # ---- Delete (permanent) ----
    def delete(self, task_id):
        return self._run(lambda conn: conn.execute(
            "DELETE FROM tasks WHERE task_id = ?", (task_id,)).rowcount) > 0

    def purge_expired(self, cutoff_text):
        """Permanently delete archived tasks archived at or before the cutoff."""
        return self._run(lambda conn: conn.execute(
            "DELETE FROM tasks WHERE deleted_at != '' AND deleted_at <= ?",
            (cutoff_text,)).rowcount)
