"""Business logic between the GUI and the repository."""

import json
from datetime import datetime, timedelta
from pathlib import Path

from models import ALARM_FORMAT, ARCHIVE_DAYS, STAMP_FORMAT, build_task


class TaskService:
    def __init__(self, repository):
        self.repository = repository

    # ---------- helpers ----------
    def _get_active(self, task_id):
        task = self.repository.get(task_id)
        if task is None or task.is_archived:
            raise ValueError("Task not found.")
        return task

    def _get_archived(self, task_id):
        task = self.repository.get(task_id)
        if task is None or not task.is_archived:
            raise ValueError("Archived task not found.")
        return task

    # ---------- tasks ----------
    def add_task(self, title, description="", due_date="", task_type="General",
                 subject="", alarm_at=""):
        task = build_task(task_type, title, description, due_date, False, None,
                          subject, alarm_at)
        self.repository.add(task)
        return task

    def list_tasks(self):
        return self.repository.list_all()

    def update_task(self, task_id, title, description="", due_date="", task_type="General",
                    subject="", alarm_at="", completed=None):
        existing = self._get_active(task_id)
        keep_fired = existing.alarm_fired if alarm_at == existing.alarm_at else False
        task = build_task(task_type, title, description, due_date,
                          existing.completed if completed is None else completed,
                          task_id, subject, alarm_at, keep_fired)
        self.repository.update(task)
        return task

    def complete_task(self, task_id):
        if not self.repository.set_completed(task_id):
            raise ValueError("Task not found.")

    # ---------- archive ----------
    def delete_task(self, task_id, now=None):
        """'Delete' = move to the archive; it is purged after ARCHIVE_DAYS days."""
        task = self._get_active(task_id)
        task.archive(now or datetime.now())
        self.repository.update(task)

    def list_archived(self):
        return self.repository.list_archived()

    def restore_task(self, task_id):
        task = self._get_archived(task_id)
        task.restore()
        self.repository.update(task)

    def delete_permanently(self, task_id):
        self._get_archived(task_id)
        self.repository.delete(task_id)

    def purge_expired(self, now=None):
        """Permanently delete tasks archived ARCHIVE_DAYS or more days ago."""
        cutoff = (now or datetime.now()) - timedelta(days=ARCHIVE_DAYS)
        return self.repository.purge_expired(cutoff.strftime(STAMP_FORMAT))

    # ---------- alarms ----------
    def due_alarms(self, now=None):
        return self.repository.list_due_alarms((now or datetime.now()).strftime(ALARM_FORMAT))

    def dismiss_alarm(self, task_id):
        task = self._get_active(task_id)
        task.mark_alarm_fired()
        self.repository.update(task)

    def snooze_alarm(self, task_id, minutes=5, now=None):
        task = self._get_active(task_id)
        new_time = (now or datetime.now()) + timedelta(minutes=minutes)
        task.reschedule_alarm(new_time.strftime(ALARM_FORMAT))
        self.repository.update(task)

    # ---------- calendar ----------
    def dates_with_tasks(self):
        """Set of 'YYYY-MM-DD' strings that have a due date or an alarm."""
        dates = set()
        for task in self.repository.list_all():
            if task.due_date:
                dates.add(task.due_date)
            if task.alarm_at:
                dates.add(task.alarm_at[:10])
        return dates

    def agenda_for(self, date_text):
        """Sorted list of (time, text) for one day; time is '' for due-date entries."""
        entries = []
        for task in self.repository.list_all():
            done = " (done)" if task.completed else ""
            if task.due_date == date_text:
                entries.append(("", f"{task.title}{done}"))
            if task.alarm_at.startswith(date_text):
                entries.append((task.alarm_at[11:], f"Alarm: {task.title}{done}"))
        return sorted(entries)

    # ---------- import ----------
    def import_json(self, json_path):
        """Import tasks from the Exam 2 tasks.json file; returns number imported.

        Every record is validated first, then inserted in one transaction.
        """
        path = Path(json_path)
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            raise ValueError(f"Could not read {path.name}: {error}") from error
        if not isinstance(data, list):
            raise ValueError("JSON file must contain a list of tasks.")

        tasks = []
        for item in data:
            if not isinstance(item, dict):
                raise ValueError("Each task in the file must be an object with a title.")
            completed = item.get("completed", False)
            if not isinstance(completed, bool):
                raise ValueError("'completed' must be true or false.")
            tasks.append(build_task("General", item.get("title", ""),
                                    item.get("description", ""),
                                    item.get("due_date", ""), completed))
        self.repository.add_many(tasks)
        return len(tasks)
