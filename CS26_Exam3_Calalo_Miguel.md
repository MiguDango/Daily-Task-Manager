# Daily Task Manager (OOP + SQLite + PyQt Edition)
## Technical Documentation – CS 26 Exam 3 (Weeks 6–7)

## 1. Project Information

| Field | Details |
|---|---|
| Project | Daily Task Manager (OOP + SQLite + PyQt Edition) |
| Student | Calalo, Miguel Agustin |
| Course | CS 26 – Software Development Fundamentals |
| Tools | Python 3, SQLite (`sqlite3`), PyQt6 |
| Python / SQLite (tests) | 3.13.18 / 3.53.1 |
| PyQt6 version | 6.12.1 |
| Date | [Date] |

> **Evolution.** Exam 2 was a command-line app saving tasks to `tasks.json`. This version rebuilds it with classes, SQLite, and a PyQt6 window, and adds an **archive** (30 days), **alarms**, and a **calendar with weekly timetable**. The old `tasks.json` can be imported.

## 2. System Overview

### 2.1 Problem
A command-line list is hard to scan and edit, deletions can't be undone, and nothing reminds the user of a task. JSON also has no rules, so a bad record is stored anyway. This app gives a window for managing tasks, restoring deleted ones, getting alarms, and viewing a calendar, with SQLite enforcing constraints.

### 2.2 Users
- **Students:** tasks with subject, due date, alarm; weekly timetable.
- **General users:** simple personal tasks; restore accidental deletes.

### 2.3 Objectives
1. Add, view, update, complete, delete tasks in a PyQt6 window.
2. Store tasks in SQLite so they persist.
3. Use classes with encapsulation, inheritance, polymorphism.
4. Reject empty titles and badly formatted dates/alarms before saving.
5. Keep deleted tasks 30 days (restorable), then remove them.
6. Alarms with snooze and dismiss.
7. Calendar with day agenda and weekly timetable.
8. Clear error messages; test logic and database layers.
9. Import the Exam 2 `tasks.json`.

### 2.4 Functional Requirements

| ID | Requirement | Implementation | Status |
|---|---|---|---|
| FR-01 | Add task (General/School) with optional alarm | `TaskService.add_task()` → `TaskRepository.add()` | Done |
| FR-02 | View active tasks | `list_all()` → `refresh_table()` | Done |
| FR-03 | Update task | `update_task()` → `update()` | Done |
| FR-04 | Mark completed | `complete_task()` → `set_completed()` | Done |
| FR-05 | Delete = archive (with confirmation) | `delete_task()` → `Task.archive()` | Done |
| FR-06 | Restore archived task | `restore_task()` → `Task.restore()` | Done |
| FR-07 | Permanent delete | `delete_permanently()` | Done |
| FR-08 | Auto-purge after 30 days | `purge_expired()` | Done |
| FR-09 | Alarm with snooze/dismiss | `QTimer` → `check_alarms()` → `due_alarms()` | Done |
| FR-10 | Calendar with highlights and agenda | `QCalendarWidget`, `dates_with_tasks()`, `agenda_for()` | Done |
| FR-11 | Weekly timetable | `refresh_agenda()` | Done |
| FR-12 | Validate title, due date, alarm | `Task.__init__()`, `validate_due_date()`, `validate_alarm()` | Done |
| FR-13 | Show errors | `QMessageBox.warning()` + status label | Done |
| FR-14 | Import Exam 2 `tasks.json` | `import_json()` | Done |

**Not implemented:** priorities, search/filter, repeating alarms, alarms while closed, hour-by-hour timetable, multiple users.

### 2.5 Input–Process–Output

| Input | Process | Output |
|---|---|---|
| Title, description, due date, type, subject, alarm | Validate, build `Task`, `INSERT` | New row, highlighted date |
| Edited fields on selected row | Validate, `UPDATE` (changed alarm re-armed) | Updated row |
| **Mark Completed** | `SET completed = 1` | Status Completed |
| **Delete (to Archive)** | Set `deleted_at` | Task moves to Archive tab |
| **Restore** | Clear `deleted_at` | Task back in list |
| Timer (every 30 s) | Purge old archive; find due alarms | Pop-up; archive refreshed |
| Calendar date | Query that day and week | Agenda and timetable |
| `tasks.json` | Validate all, insert in one transaction | Imported rows |

## 3. OOP Design

### 3.1 Classes
```text
Task (abstract, models.py)
├── GeneralTask
└── SchoolTask            (adds: subject)

TaskRepository (database.py)  -- all SQL
TaskService    (service.py)   -- business rules
TaskWindow     (gui.py)       -- user interface
```
Flow is one-way: `TaskWindow → TaskService → TaskRepository → SQLite`. The window has no SQL and the repository shows no message boxes, so logic and database could be tested without the GUI.

### 3.2 Responsibilities

| Class | Responsibility |
|---|---|
| `Task` (abstract) | Shared data, validation, archive and alarm rules. Abstract: `get_details()`, `task_type` |
| `GeneralTask` | Everyday task |
| `SchoolTask` | Task with a `subject` |
| `TaskRepository` | All SQLite access, migration, commit/rollback, closing connections |
| `DatabaseError` | Wraps `sqlite3.Error` with a user-safe message |
| `TaskService` | Rules between GUI and database; calendar data; import |
| `TaskWindow` | Layout, events, alarm timer |

### 3.3 Constructors and Objects
`Task.__init__` validates first. An empty title or bad date/alarm raises `ValueError`, so no invalid `Task` exists. Objects are made by the service (add/edit) and by the repository (row → object) through a factory:

```python
def build_task(task_type, title, description="", due_date="", completed=False,
               task_id=None, subject="", alarm_at="", alarm_fired=False, deleted_at=""):
    extra = dict(alarm_at=alarm_at, alarm_fired=alarm_fired, deleted_at=deleted_at)
    if task_type == SchoolTask.task_type:
        return SchoolTask(title, description, due_date, completed, task_id, subject, **extra)
    if task_type == GeneralTask.task_type:
        return GeneralTask(title, description, due_date, completed, task_id, **extra)
    raise ValueError(f"Unknown task type: {task_type}")
```

### 3.4 Encapsulation
Title, due date, completed, alarm, alarm-fired, and deleted-at are name-mangled (`__title`, …) with read-only properties. They change only through `mark_completed()`, `reschedule_alarm()`, `mark_alarm_fired()`, `archive()`, `restore()`. Test T05: `task.completed = True` raises `AttributeError`. Name mangling only discourages direct changes. `description` and `task_id` are public.

### 3.5 Inheritance
Both subclasses inherit the constructor, validation, properties, and archive/alarm methods. `SchoolTask` calls `super().__init__()` and adds `subject`.

### 3.6 Polymorphism and Abstraction
`Task("x")` fails (T01) because `get_details()` and `task_type` are abstract. Each subclass words `get_details()` differently (T02):
- `Wash dishes [Pending] - due: 2027-11-18`
- `Essay (English) [Pending] - due: 2026-12-10`

> **Note:** the GUI table uses individual attributes and does not call `get_details()`. Polymorphism shows in the model classes and tests only.

### 3.7 Example: Delete to Archive
1. `on_delete_clicked()` asks confirmation, calls `delete_task(task_id)`.
2. Service loads the task and checks it is active.
3. `task.archive(datetime.now())` sets the private `__deleted_at`.
4. `TaskRepository.update()` saves it with a parameterized `UPDATE`.
5. Window refreshes all tabs; the task appears in Archive with 30 days left.

## 4. SQLite Database

### 4.1 Overview
File `tasks.db` (auto-created next to `main.py`), one table `tasks`, so no foreign keys. `PRAGMA foreign_keys = ON` is still set for future tables. The archive is a **soft delete**: active = `deleted_at = ''`, archived = `deleted_at` holds the time. Restore is one `UPDATE` and keeps all data.

### 4.2 Data Dictionary

| Column | Type | Constraint | Purpose |
|---|---|---|---|
| `task_id` | INTEGER | PK AUTOINCREMENT | Identifier |
| `title` | TEXT | NOT NULL, `length(trim(title)) > 0` | Cannot be blank |
| `description` | TEXT | NOT NULL, default `''` | Details |
| `due_date` | TEXT | NOT NULL, default `''` | `YYYY-MM-DD` or empty |
| `task_type` | TEXT | NOT NULL, in (`General`, `School`) | Picks subclass |
| `subject` | TEXT | NOT NULL, default `''` | School tasks |
| `completed` | INTEGER | NOT NULL, 0/1 | 0 Pending, 1 Completed |
| `alarm_at` | TEXT | NOT NULL, default `''` | `YYYY-MM-DD HH:MM` or empty |
| `alarm_fired` | INTEGER | NOT NULL, 0/1 | 1 after alarm dismissed |
| `deleted_at` | TEXT | NOT NULL, default `''` | `YYYY-MM-DD HH:MM:SS` when archived |

Dates are text and flags are 0/1 (SQLite has no date/boolean type). The formats sort like time, so `alarm_at <= ?` and `deleted_at <= ?` work. Date formats are validated in Python; the database checks only `title`, `task_type`, and the flags.

### 4.3 Create and Upgrade
The schema from `database.py` runs on every start:

```sql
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
```
`IF NOT EXISTS` won't add columns to an older database, so `_migrate()` reads `PRAGMA table_info(tasks)` and runs `ALTER TABLE ... ADD COLUMN` for each missing one (T31).

### 4.4 Connection, Commit, Rollback
```python
def _run(self, action):
    try:
        with closing(sqlite3.connect(self.db_path)) as conn:
            conn.execute("PRAGMA foreign_keys = ON")
            with conn:
                return action(conn)
    except sqlite3.Error as error:
        raise DatabaseError(f"Database error: {error}") from error
```
- `closing()` always closes the connection (`connect()` alone as a context manager does not).
- `with conn:` commits on success, rolls back on exception.
- Any `sqlite3.Error` becomes `DatabaseError`, which the GUI shows.

### 4.5 Operations

| Operation | Method | SQL |
|---|---|---|
| Create | `add()` | `INSERT INTO tasks(...) VALUES (?, ?, ...)` |
| Bulk create | `add_many()` | Same `INSERT` in one transaction |
| Read active | `list_all()` | `SELECT ... WHERE deleted_at = '' ORDER BY task_id` |
| Read archive | `list_archived()` | `SELECT ... WHERE deleted_at != '' ORDER BY deleted_at DESC` |
| Read one | `get()` | `SELECT ... WHERE task_id = ?` |
| Update | `update()` | `UPDATE tasks SET ... WHERE task_id = ?` |
| Complete | `set_completed()` | `UPDATE ... SET completed = 1 WHERE task_id = ? AND deleted_at = ''` |
| Archive / Restore | `update()` | Same `UPDATE`; only `deleted_at` changes |
| Due alarms | `list_due_alarms()` | `WHERE deleted_at = '' AND completed = 0 AND alarm_at != '' AND alarm_fired = 0 AND alarm_at <= ?` |
| Delete | `delete()` | `DELETE FROM tasks WHERE task_id = ?` |
| Purge | `purge_expired()` | `DELETE ... WHERE deleted_at != '' AND deleted_at <= ?` |

The service computes the cutoff (now − 30 days) and the repository deletes everything at or before it. A task archived exactly 30 days ago is purged (T21). Values always go in as `?` parameters; T13 stores `x'); DROP TABLE tasks;--` as plain text and the table survives.

## 5. PyQt GUI

### 5.1 Screens
One `TaskWindow` (`QWidget`) with a `QTabWidget` and a status line.

| Tab | Purpose |
|---|---|
| **Tasks** | Form, action buttons, table of active tasks |
| **Calendar** | Month calendar (task dates highlighted), day agenda, weekly timetable |
| **Archive** | Deleted tasks, deletion time, days left; Restore and Delete Permanently |

```text
Tasks tab
+--------------------------------------------------------------+
| Title:       [                                             ] |
| Description: [                                             ] |
| Due date:    [YYYY-MM-DD (optional)                        ] |
| Type:        [General v]   Subject: [ (School only)        ] |
| Alarm:       [x] Set alarm  [2026-12-02 10:15 v]             |
| [Add][Update Selected][Mark Completed][Delete (to Archive)]  |
| [Import tasks.json][Clear Form]                              |
| ID|Title|Type|Subject|Due date|Alarm|Status|Description     |
+--------------------------------------------------------------+
Calendar tab:  [month calendar]  | Day agenda list
               Weekly timetable:  Mon | Tue | ... | Sun
Archive tab:   ID | Title | Type | Deleted on | Days left
               [Restore Selected] [Delete Permanently]
```

**Screenshots (add from your computer):**
- `![Tasks tab](screenshots/tasks_tab.png)`
- `![Task with alarm added](screenshots/task_added.png)`
- `![Invalid date error](screenshots/invalid_date.png)`
- `![Alarm pop-up](screenshots/alarm_popup.png)`
- `![Calendar and timetable](screenshots/calendar_tab.png)`
- `![Archive tab](screenshots/archive_tab.png)`

### 5.2 Components

| Component | Use |
|---|---|
| `QWidget`, `QTabWidget` | Window and tabs |
| `QLineEdit` | Title, description, due date, subject |
| `QComboBox` | General / School |
| `QCheckBox` + `QDateTimeEdit` | Alarm on/off and date-time picker |
| `QPushButton` | All actions |
| `QTableWidget` | Task, archive, and weekly tables |
| `QCalendarWidget` + `QTextCharFormat` | Month view with highlights |
| `QListWidget` | Day agenda |
| `QTimer` | Alarm check and purge every 30 s |
| `QMessageBox` | Errors, confirmations, alarm pop-up |
| `QFileDialog` | Pick JSON to import |
| `QFormLayout`, `QHBoxLayout`, `QVBoxLayout` | Layout |

### 5.3 Signals and Slots
```python
self.add_button.clicked.connect(self.on_add_clicked)
self.delete_button.clicked.connect(self.on_delete_clicked)
self.alarm_check.toggled.connect(self.alarm_input.setEnabled)
self.table.itemSelectionChanged.connect(self.on_selection_changed)
self.calendar.selectionChanged.connect(self.refresh_agenda)
self.restore_button.clicked.connect(self.on_restore_clicked)
self.alarm_timer.timeout.connect(self.check_alarms)
```
- `on_type_changed` enables Subject only for **School**.
- `on_selection_changed` fills the form from the row and stores `task_id` in `self.selected_id` (via `Qt.ItemDataRole.UserRole`), so actions hit the right record.
- `calendar.selectionChanged` rebuilds the agenda and the Monday–Sunday timetable.

### 5.4 Alarms
A `QTimer` runs every 30 s, and once shortly after start-up to catch missed alarms. `check_alarms()` purges old archive items, then calls `due_alarms()` and shows `_show_alarm()` for each. The pop-up shows title, alarm time, due date, with **Dismiss** (`dismiss_alarm()`, never repeats) and **Snooze 5 min** (`snooze_alarm()`, moves `alarm_at` and re-arms). Changing the alarm time re-arms it; other edits don't (T28). Completed and archived tasks never alarm (T27).

### 5.5 Validation and Errors
The window does not repeat validation; it calls the service and catches exceptions:

```python
def on_add_clicked(self):
    try:
        task = self.service.add_task(**self._form_values())
    except (ValueError, DatabaseError) as error:
        self._show_error(str(error))
        return
    self.clear_form()
    self.refresh_all()
    self.status_label.setText(f"Task added: {task.title}")
```
`_show_error()` sets the status label and opens a warning box. Update/Complete/Delete need a selected row ("Select a task in the table first."). Delete asks to confirm; Delete Permanently asks again.

### 5.6 Flow
Button click → `clicked` → `on_*_clicked` → `TaskService` (rules, `Task` validation) → `TaskRepository` (parameterized SQL in a transaction) → result/exception → `refresh_all()` and status/message box.

## 6. Workflows

### Delete, Restore, Purge
1. Select task, **Delete (to Archive)**, confirm.
2. It gets a `deleted_at` stamp and moves to Archive (section 3.7).
3. **Days left** counts down. **Restore Selected** clears `deleted_at`; alarm and data are kept.
4. Otherwise the first timer tick after 30 days purges it. **Delete Permanently** does it earlier.

### Alarm
1. Tick **Set alarm**, pick date/time, add the task.
2. Every 30 s `due_alarms()` returns active, unfinished tasks whose alarm time has passed and hasn't fired.
3. Pop-up: **Dismiss** (`alarm_fired = 1`) or **Snooze 5 min**.

### Import `tasks.json`
1. Click **Import tasks.json**, pick the file.
2. `import_json()` parses it; unreadable or non-list JSON raises `ValueError`.
3. Each record becomes a `GeneralTask`, so bad records fail before any insert.
4. `add_many()` inserts all in one transaction: all or none.

## 7. Testing

### 7.1 Environment
Python 3.13.18, SQLite 3.53.1, Linux, `unittest`. Tested 2026-12-02. Each test uses a fresh temporary database; time-based tests pass a fixed `now`. **PyQt6 was not available there, so the GUI was not run.** Results below cover model, database, and service only.

Run: `python -m unittest tests.test_core -v`

### 7.2 Automated Results
`Ran 31 tests in 0.111s — OK`

| ID | Feature | Test | Result |
|---|---|---|---|
| T01 | Abstraction | `Task("x")` → `TypeError` | PASS |
| T02 | Polymorphism | Two classes give different `get_details()` | PASS |
| T03 | Empty title | `GeneralTask("   ")` → `ValueError` | PASS |
| T04 | Invalid date | `20-11-2026` → `ValueError` | PASS |
| T05 | Encapsulation | `task.completed = True` → `AttributeError`; `mark_completed()` works | PASS |
| T06 | Create + Read | Add `Study Python`; one Pending task with id | PASS |
| T07 | Persistence | New repository on same file still has task and subject | PASS |
| T08 | Update | Title, description, due date change | PASS |
| T09 | Complete | `completed` becomes True | PASS |
| T10 | Delete | Active list empty (archived) | PASS |
| T11 | Missing id | id 9999 → "not found" | PASS |
| T12 | Invalid input | Empty title / bad date saves nothing | PASS |
| T13 | SQL injection | `x'); DROP TABLE tasks;--` stored as text | PASS |
| T14 | CHECK constraint | `task_type = 'Bogus'` → `IntegrityError` | PASS |
| T15 | Rollback | `add_many([valid, invalid])` → `DatabaseError`, nothing saved | PASS |
| T16 | Import Exam 2 file | 3 tasks imported in order, first completed | PASS |
| T17 | Malformed JSON | `{not json` → `ValueError`, nothing imported | PASS |
| T18 | Archive | Hidden from active, in archive with stamp | PASS |
| T19 | Days left | 30, 10, 0 at now, +20, +45 days | PASS |
| T20 | Restore | Back in list, stamp cleared, alarm kept | PASS |
| T21 | 30-day purge | +29 days: 0 purged; +30 days: 1 purged | PASS |
| T22 | Permanent delete | Rejected on active, works on archived | PASS |
| T23 | Archived protected | Complete/delete archived → "not found" | PASS |
| T24 | Alarm timing | None at 08:29, task at 08:30 | PASS |
| T25 | Dismiss | No repeat an hour later | PASS |
| T26 | Snooze | Alarm 08:35; none at +4, due at +5 | PASS |
| T27 | Finished tasks | Completed/archived never alarm | PASS |
| T28 | Re-arm on edit | Same alarm stays fired; new alarm re-arms | PASS |
| T29 | Invalid alarm | `05/12/2026 8:30` → `ValueError`, nothing saved | PASS |
| T30 | Calendar data | Archived excluded; agenda sorted, due first | PASS |
| T31 | Migration | Old 7-column DB keeps row; new columns work | PASS |

### 7.3 GUI Test Cases
Run on Windows with PyQt6 6.12.1 on 2026-12-10.

| ID | Feature | Action | Expected | Actual | Status | Evidence |
|---|---|---|---|---|---|---|
| G01 | Add | Title `Study Python`, due `2026-12-10`, Add | Pending row; form clears; "Task added" | Pending row added, form cleared, "Task added: Study Python" | PASS | `task_added.png` |
| G02 | Invalid date | Title `Test`, due `20-11-2026`, Add | "Invalid date. Use YYYY-MM-DD."; nothing added | Warning shown; no row added | PASS | `invalid_date.png` |
| G03 | Empty title | Blank title, Add | "The title cannot be empty." | Warning shown | PASS | `empty_title.png` |
| G04 | Complete | Select row, Mark Completed | Status Completed | Status Completed; "Task marked as completed." | PASS | `task_completed.png` |
| G05 | Delete | Select row, Delete, Yes | Leaves Tasks; in Archive with 30 days | In Archive with 30 days left; "Task moved to the archive." (No answer not screenshotted) | PASS | `archive_tab.png` |
| G06 | No selection | Delete with nothing selected | "Select a task in the table first." | Warning shown | PASS | `no_selection.png` |
| G07 | Restore | Archive: Restore Selected | Back in Tasks | Task back in Tasks; "Task restored." | PASS | `restore.png` |
| G08 | Permanent delete | Archive: Delete Permanently, Yes | Row removed | Archive empty; "Task deleted permanently." | PASS | `purge.png` |
| G09 | Alarm | Alarm a few minutes ahead; wait | Pop-up within ~30 s | Pop-up with Snooze 5 min and Dismiss appeared at the alarm time (14:30) | PASS | `alarm_popup.png` |
| G10 | Snooze | Click Snooze 5 min | Alarm +5 min; pops up again | Pop-up came back at 14:38, and again at 14:40 after snoozing | PASS | `snooze.png` |
| G11 | Missed alarm | Close, wait past alarm, reopen | Pop-up shortly after start | Pop-up for the 14:40 alarm appeared after reopening | PASS | `missed_alarm.png` |
| G12 | Calendar | Tasks on several dates | Dates highlighted; click lists tasks | 10, 15, 18 Dec highlighted; 15 Dec agenda lists `Study Python 1` | PASS | `calendar_tab.png` |
| G13 | Timetable | Pick date in a week with tasks | Mon–Sun columns; selected day shaded | Mon 14 – Sun 20 Dec; tasks under Tue 15 and Fri 18; selected day shaded | PASS | `calendar_tab.png` |
| G14 | Persistence | Add tasks, close, rerun | Tasks still listed | All tasks listed after restart | PASS | `restart.png` |
| G15 | Import | Import `tasks.json` | 3 tasks added | `Wash dishes` (Completed), `Bed`, `mce` added as IDs 6–8 | PASS | `import.png` |
| G16 | Old database | Run on older `tasks.db` | Starts; old tasks listed | Not run: no older-version database used (migration covered by automated test T31) | NOT RUN | — |

**Note (G09):** my first alarm did not pop up because the picker defaults to one hour ahead and I had not changed it. It was not a defect. After changing the time the alarm fired normally.

**Observation:** a test task was saved with due date `2025-12-10` (a typo). The app accepted it, as described in the limitations (past dates are accepted).

To test the 30-day purge quickly, temporarily set `ARCHIVE_DAYS = 0` in `models.py`, then set it back to 30. This was not done; the purge is covered by automated test T21.

### 7.4 Verification (No Defect Found)
No test failed, so there is no bug to report. Three claims were checked instead:
1. **Rollback (4.4):** T15 gives `add_many()` a valid task then one violating the CHECK. It raised `DatabaseError` and the list was empty, so the valid row rolled back too.
2. **30-day boundary (4.5):** T21 shows 29 days keeps the task and exactly 30 days purges it; active tasks untouched.
3. **Upgrade (4.3):** T31 starts the repository on an old-schema database; the row survives, new columns work, and a second start doesn't fail.

## 8. Conclusion and Limitations

**Achieved:** add, view, update, complete, and delete (30-day archive with restore) on SQLite; alarms with snooze/dismiss; calendar with agenda and weekly timetable; encapsulation, inheritance, polymorphism; a PyQt6 GUI that reports errors. 31 logic/database tests passed.

**Limitations:**
- The automated tests did not run the GUI. GUI behaviour was checked by hand (7.3); G16 (old database) was not run.
- Alarms and purge run only while the app is open (missed alarms show after next start). No background or system notifications.
- Alarms checked every 30 s, so up to ~30 s late. One alarm per task, no repeats.
- Timetable is a Monday–Sunday list, not hour-by-hour; no durations.
- Archived tasks aren't on the calendar; the 30 days count from deletion.
- Table doesn't call `get_details()`.
- Due date is a free-text field (no picker); past dates are accepted.
- Only core fields are strictly encapsulated; one table, no foreign keys.
- Imported tasks are always General; importing twice makes duplicates.
- Single user, single local file.

**Future work:** priorities, search/filter, repeating alarms, background notifications, hour-by-hour timetable, categories table with foreign key, due-date picker.

## 9. References
- Python Software Foundation. *Python documentation*. https://docs.python.org/3/
- *sqlite3*. https://docs.python.org/3/library/sqlite3.html
- *abc*. https://docs.python.org/3/library/abc.html
- *unittest*. https://docs.python.org/3/library/unittest.html
- *datetime*. https://docs.python.org/3/library/datetime.html
- Riverbank Computing. *PyQt6 documentation*; Qt docs for `QTimer`, `QCalendarWidget`, `QDateTimeEdit`.
- CS 26 – Software Development Fundamentals, *Exam 3 Student Instructions*.

## Appendix A. Project Layout
```text
daily_task_manager/
├── main.py              # entry point
├── models.py            # Task, GeneralTask, SchoolTask, build_task
├── database.py          # TaskRepository, DatabaseError, schema, migration
├── service.py           # TaskService
├── gui.py               # TaskWindow (PyQt6)
├── tasks.json           # Exam 2 data (importable)
├── tasks.db             # created on first run
├── tests/test_core.py   # 31 automated tests
└── screenshots/         # your GUI screenshots
```
