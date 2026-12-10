

import math
from abc import ABC, abstractmethod
from datetime import datetime, timedelta

DATE_FORMAT = "%Y-%m-%d"
ALARM_FORMAT = "%Y-%m-%d %H:%M"          # alarm_at, e.g. 2026-12-05 08:30
STAMP_FORMAT = "%Y-%m-%d %H:%M:%S"       # deleted_at, e.g. 2026-12-02 09:15:00
ARCHIVE_DAYS = 30                        # days an archived task is kept


def validate_due_date(due_date):
    """Raise ValueError if due_date is non-empty and not YYYY-MM-DD."""
    if due_date:
        try:
            datetime.strptime(due_date, DATE_FORMAT)
        except ValueError:
            raise ValueError("Invalid date. Use YYYY-MM-DD.") from None


def validate_alarm(alarm_at):
    """Raise ValueError if alarm_at is non-empty and not YYYY-MM-DD HH:MM."""
    if alarm_at:
        try:
            datetime.strptime(alarm_at, ALARM_FORMAT)
        except ValueError:
            raise ValueError("Invalid alarm. Use YYYY-MM-DD HH:MM.") from None


class Task(ABC):
    """Common data and rules shared by every kind of task."""

    def __init__(self, title, description="", due_date="", completed=False, task_id=None,
                 alarm_at="", alarm_fired=False, deleted_at=""):
        title = (title or "").strip()
        if not title:
            raise ValueError("The title cannot be empty.")
        due_date = (due_date or "").strip()
        validate_due_date(due_date)
        alarm_at = (alarm_at or "").strip()
        validate_alarm(alarm_at)

        self.task_id = task_id
        self.description = (description or "").strip()
        self.__title = title            # name-mangled: use the property
        self.__due_date = due_date
        self.__completed = bool(completed)
        self.__alarm_at = alarm_at
        self.__alarm_fired = bool(alarm_fired)
        self.__deleted_at = deleted_at or ""

    # ---- read-only views of private data ----
    @property
    def title(self):
        return self.__title

    @property
    def due_date(self):
        return self.__due_date

    @property
    def completed(self):
        return self.__completed

    @property
    def status(self):
        return "Completed" if self.__completed else "Pending"

    @property
    def alarm_at(self):
        return self.__alarm_at

    @property
    def alarm_fired(self):
        return self.__alarm_fired

    @property
    def deleted_at(self):
        return self.__deleted_at

    @property
    def is_archived(self):
        return bool(self.__deleted_at)

    # ---- behaviour that changes private data ----
    def mark_completed(self):
        self.__completed = True

    def reschedule_alarm(self, alarm_at):
        """Set (or clear, with '') the alarm and re-arm it."""
        alarm_at = (alarm_at or "").strip()
        validate_alarm(alarm_at)
        self.__alarm_at = alarm_at
        self.__alarm_fired = False

    def mark_alarm_fired(self):
        self.__alarm_fired = True

    def archive(self, when):
        """Move to the archive; `when` is a datetime."""
        self.__deleted_at = when.strftime(STAMP_FORMAT)

    def restore(self):
        self.__deleted_at = ""

    def days_until_purge(self, now):
        """Whole days left before an archived task is deleted for good."""
        if not self.__deleted_at:
            return None
        purge_at = datetime.strptime(self.__deleted_at, STAMP_FORMAT) + timedelta(days=ARCHIVE_DAYS)
        seconds_left = (purge_at - now).total_seconds()
        return max(0, math.ceil(seconds_left / 86400))

    def _alarm_text(self):
        return f" | alarm: {self.alarm_at}" if self.alarm_at else ""

    @property
    @abstractmethod
    def task_type(self):
        """Category name stored in the database."""

    @abstractmethod
    def get_details(self):
        """One-line description; each subclass words it differently."""


class GeneralTask(Task):
    task_type = "General"

    def get_details(self):
        due = self.due_date or "No due date"
        return f"{self.title} [{self.status}] - due: {due}{self._alarm_text()}"


class SchoolTask(Task):
    task_type = "School"

    def __init__(self, title, description="", due_date="", completed=False,
                 task_id=None, subject="", **extra):
        super().__init__(title, description, due_date, completed, task_id, **extra)
        self.subject = (subject or "").strip()

    def get_details(self):
        due = self.due_date or "No due date"
        subject = self.subject or "No subject"
        return f"{self.title} ({subject}) [{self.status}] - due: {due}{self._alarm_text()}"


def build_task(task_type, title, description="", due_date="", completed=False,
               task_id=None, subject="", alarm_at="", alarm_fired=False, deleted_at=""):
    """Factory: create the right subclass from a stored/entered task type."""
    extra = dict(alarm_at=alarm_at, alarm_fired=alarm_fired, deleted_at=deleted_at)
    if task_type == SchoolTask.task_type:
        return SchoolTask(title, description, due_date, completed, task_id, subject, **extra)
    if task_type == GeneralTask.task_type:
        return GeneralTask(title, description, due_date, completed, task_id, **extra)
    raise ValueError(f"Unknown task type: {task_type}")
