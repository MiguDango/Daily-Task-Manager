

from datetime import datetime

from PyQt6.QtCore import QDate, QDateTime, Qt, QTimer
from PyQt6.QtGui import QColor, QTextCharFormat
from PyQt6.QtWidgets import (
    QAbstractItemView, QApplication, QCalendarWidget, QCheckBox, QComboBox,
    QDateTimeEdit, QFileDialog, QFormLayout, QHBoxLayout, QHeaderView, QLabel,
    QLineEdit, QListWidget, QMessageBox, QPushButton, QTableWidget,
    QTableWidgetItem, QTabWidget, QVBoxLayout, QWidget,
)

from database import DatabaseError
from models import ARCHIVE_DAYS

TASK_HEADERS = ["ID", "Title", "Type", "Subject", "Due date", "Alarm", "Status", "Description"]
ARCHIVE_HEADERS = ["ID", "Title", "Type", "Deleted on", "Days left"]
ALARM_QT_FORMAT = "yyyy-MM-dd HH:mm"
ALARM_CHECK_MS = 30_000          # how often alarms and the archive purge are checked
SNOOZE_MINUTES = 5


def _make_table(headers):
    table = QTableWidget(0, len(headers))
    table.setHorizontalHeaderLabels(headers)
    table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    table.horizontalHeader().setStretchLastSection(True)
    return table


class TaskWindow(QWidget):
    def __init__(self, service):
        super().__init__()
        self.service = service
        self.selected_id = None
        self._alarm_dialog_open = False
        self.setWindowTitle("Daily Task Manager")
        self.resize(980, 640)
        self._build_ui()

        self._purge_silently()
        self.refresh_all()

        self.alarm_timer = QTimer(self)
        self.alarm_timer.setInterval(ALARM_CHECK_MS)
        self.alarm_timer.timeout.connect(self.check_alarms)
        self.alarm_timer.start()
        QTimer.singleShot(800, self.check_alarms)     # catch alarms missed while closed

    # =====================================================================
    # layout
    # =====================================================================
    def _build_ui(self):
        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_tasks_tab(), "Tasks")
        self.tabs.addTab(self._build_calendar_tab(), "Calendar")
        self.tabs.addTab(self._build_archive_tab(), "Archive")
        self.status_label = QLabel("Ready")

        layout = QVBoxLayout(self)
        layout.addWidget(self.tabs)
        layout.addWidget(self.status_label)
        self.tabs.currentChanged.connect(lambda _index: self.refresh_all())

    def _build_tasks_tab(self):
        self.title_input = QLineEdit()
        self.description_input = QLineEdit()
        self.due_input = QLineEdit()
        self.due_input.setPlaceholderText("YYYY-MM-DD (optional)")
        self.type_input = QComboBox()
        self.type_input.addItems(["General", "School"])
        self.subject_input = QLineEdit()
        self.subject_input.setEnabled(False)            # only used for School tasks

        self.alarm_check = QCheckBox("Set alarm")
        self.alarm_input = QDateTimeEdit(QDateTime.currentDateTime().addSecs(3600))
        self.alarm_input.setDisplayFormat(ALARM_QT_FORMAT)
        self.alarm_input.setCalendarPopup(True)
        self.alarm_input.setEnabled(False)
        alarm_row = QHBoxLayout()
        alarm_row.addWidget(self.alarm_check)
        alarm_row.addWidget(self.alarm_input)
        alarm_row.addStretch()

        form = QFormLayout()
        form.addRow("Title:", self.title_input)
        form.addRow("Description:", self.description_input)
        form.addRow("Due date:", self.due_input)
        form.addRow("Type:", self.type_input)
        form.addRow("Subject:", self.subject_input)
        form.addRow("Alarm:", alarm_row)

        self.add_button = QPushButton("Add Task")
        self.update_button = QPushButton("Update Selected")
        self.complete_button = QPushButton("Mark Completed")
        self.delete_button = QPushButton("Delete (to Archive)")
        self.import_button = QPushButton("Import tasks.json")
        self.clear_button = QPushButton("Clear Form")
        buttons = QHBoxLayout()
        for button in (self.add_button, self.update_button, self.complete_button,
                       self.delete_button, self.import_button, self.clear_button):
            buttons.addWidget(button)

        self.table = _make_table(TASK_HEADERS)

        page = QWidget()
        layout = QVBoxLayout(page)
        layout.addLayout(form)
        layout.addLayout(buttons)
        layout.addWidget(self.table)

        # signals -> slots
        self.add_button.clicked.connect(self.on_add_clicked)
        self.update_button.clicked.connect(self.on_update_clicked)
        self.complete_button.clicked.connect(self.on_complete_clicked)
        self.delete_button.clicked.connect(self.on_delete_clicked)
        self.import_button.clicked.connect(self.on_import_clicked)
        self.clear_button.clicked.connect(self.clear_form)
        self.type_input.currentTextChanged.connect(self.on_type_changed)
        self.alarm_check.toggled.connect(self.alarm_input.setEnabled)
        self.table.itemSelectionChanged.connect(self.on_selection_changed)
        return page

    def _build_calendar_tab(self):
        self.calendar = QCalendarWidget()
        self.calendar.setGridVisible(True)
        self.agenda_label = QLabel()
        self.agenda_list = QListWidget()

        right = QVBoxLayout()
        right.addWidget(self.agenda_label)
        right.addWidget(self.agenda_list)
        top = QHBoxLayout()
        top.addWidget(self.calendar, 3)
        top.addLayout(right, 2)

        self.week_table = QTableWidget(1, 7)
        self.week_table.verticalHeader().setVisible(False)
        self.week_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.week_table.setWordWrap(True)
        self.week_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)

        page = QWidget()
        layout = QVBoxLayout(page)
        layout.addLayout(top, 3)
        layout.addWidget(QLabel("Weekly timetable (the week of the selected date):"))
        layout.addWidget(self.week_table, 2)

        self.calendar.selectionChanged.connect(self.refresh_agenda)
        return page

    def _build_archive_tab(self):
        info = QLabel(f"Deleted tasks are kept here for {ARCHIVE_DAYS} days, "
                      "then removed permanently.")
        self.archive_table = _make_table(ARCHIVE_HEADERS)
        self.restore_button = QPushButton("Restore Selected")
        self.purge_button = QPushButton("Delete Permanently")
        buttons = QHBoxLayout()
        buttons.addWidget(self.restore_button)
        buttons.addWidget(self.purge_button)
        buttons.addStretch()

        page = QWidget()
        layout = QVBoxLayout(page)
        layout.addWidget(info)
        layout.addWidget(self.archive_table)
        layout.addLayout(buttons)

        self.restore_button.clicked.connect(self.on_restore_clicked)
        self.purge_button.clicked.connect(self.on_purge_clicked)
        return page

    # =====================================================================
    # helpers
    # =====================================================================
    def _form_values(self):
        is_school = self.type_input.currentText() == "School"
        alarm = (self.alarm_input.dateTime().toString(ALARM_QT_FORMAT)
                 if self.alarm_check.isChecked() else "")
        return dict(
            title=self.title_input.text(),
            description=self.description_input.text(),
            due_date=self.due_input.text(),
            task_type=self.type_input.currentText(),
            subject=self.subject_input.text() if is_school else "",
            alarm_at=alarm,
        )

    def _show_error(self, message):
        self.status_label.setText(message)
        QMessageBox.warning(self, "Cannot complete action", message)

    def _require_selection(self):
        if self.selected_id is None:
            self._show_error("Select a task in the table first.")
            return False
        return True

    def _selected_archive_id(self):
        rows = self.archive_table.selectionModel().selectedRows()
        if not rows:
            return None
        return self.archive_table.item(rows[0].row(), 0).data(Qt.ItemDataRole.UserRole)

    def clear_form(self):
        self.title_input.clear()
        self.description_input.clear()
        self.due_input.clear()
        self.subject_input.clear()
        self.type_input.setCurrentText("General")
        self.alarm_check.setChecked(False)
        self.alarm_input.setDateTime(QDateTime.currentDateTime().addSecs(3600))
        self.table.clearSelection()
        self.selected_id = None

    def _purge_silently(self):
        try:
            return self.service.purge_expired()
        except DatabaseError as error:
            self.status_label.setText(str(error))
            return 0

    # =====================================================================
    # refreshing the three tabs
    # =====================================================================
    def refresh_all(self):
        self.refresh_table()
        self.refresh_calendar()
        self.refresh_archive()

    def refresh_table(self):
        try:
            tasks = self.service.list_tasks()
        except DatabaseError as error:
            self._show_error(str(error))
            return
        self.table.setRowCount(len(tasks))
        for row, task in enumerate(tasks):
            values = [task.task_id, task.title, task.task_type, getattr(task, "subject", ""),
                      task.due_date or "No due date", task.alarm_at or "No alarm",
                      task.status, task.description]
            for column, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                if column == 0:
                    item.setData(Qt.ItemDataRole.UserRole, task.task_id)
                self.table.setItem(row, column, item)
        self.table.resizeColumnsToContents()

    def refresh_archive(self):
        try:
            tasks = self.service.list_archived()
        except DatabaseError as error:
            self._show_error(str(error))
            return
        now = datetime.now()
        self.archive_table.setRowCount(len(tasks))
        for row, task in enumerate(tasks):
            values = [task.task_id, task.title, task.task_type, task.deleted_at,
                      task.days_until_purge(now)]
            for column, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                if column == 0:
                    item.setData(Qt.ItemDataRole.UserRole, task.task_id)
                self.archive_table.setItem(row, column, item)
        self.archive_table.resizeColumnsToContents()

    def refresh_calendar(self):
        # An invalid QDate clears every previously set highlight.
        self.calendar.setDateTextFormat(QDate(), QTextCharFormat())
        marked = QTextCharFormat()
        marked.setBackground(QColor("#ffd966"))
        marked.setForeground(QColor("#000000"))
        marked.setFontWeight(700)
        try:
            dates = self.service.dates_with_tasks()
        except DatabaseError as error:
            self._show_error(str(error))
            return
        for text in dates:
            date = QDate.fromString(text, "yyyy-MM-dd")
            if date.isValid():
                self.calendar.setDateTextFormat(date, marked)
        self.refresh_agenda()

    def refresh_agenda(self):
        selected = self.calendar.selectedDate()
        self.agenda_label.setText(selected.toString("dddd, d MMMM yyyy"))
        self.agenda_list.clear()
        try:
            entries = self.service.agenda_for(selected.toString("yyyy-MM-dd"))
        except DatabaseError as error:
            self.status_label.setText(str(error))
            return
        if not entries:
            self.agenda_list.addItem("Nothing scheduled.")
        for time_text, text in entries:
            self.agenda_list.addItem(f"{time_text or 'Due'}  -  {text}")

        # weekly timetable: Monday..Sunday of the selected date's week
        monday = selected.addDays(-(selected.dayOfWeek() - 1))
        headers = []
        for offset in range(7):
            day = monday.addDays(offset)
            headers.append(day.toString("ddd d MMM"))
            day_entries = self.service.agenda_for(day.toString("yyyy-MM-dd"))
            cell = QTableWidgetItem("\n".join(f"{t or 'Due'} {x}" for t, x in day_entries))
            if day == selected:
                cell.setBackground(QColor("#cfe2ff"))
                cell.setForeground(QColor("#000000"))
            self.week_table.setItem(0, offset, cell)
        self.week_table.setHorizontalHeaderLabels(headers)
        self.week_table.resizeRowsToContents()

    # =====================================================================
    # slots: tasks tab
    # =====================================================================
    def on_type_changed(self, text):
        self.subject_input.setEnabled(text == "School")

    def on_selection_changed(self):
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            self.selected_id = None
            return
        row = rows[0].row()
        self.selected_id = self.table.item(row, 0).data(Qt.ItemDataRole.UserRole)
        self.title_input.setText(self.table.item(row, 1).text())
        self.type_input.setCurrentText(self.table.item(row, 2).text())
        self.subject_input.setText(self.table.item(row, 3).text())
        due = self.table.item(row, 4).text()
        self.due_input.setText("" if due == "No due date" else due)
        alarm = self.table.item(row, 5).text()
        if alarm == "No alarm":
            self.alarm_check.setChecked(False)
        else:
            self.alarm_check.setChecked(True)
            self.alarm_input.setDateTime(QDateTime.fromString(alarm, ALARM_QT_FORMAT))
        self.description_input.setText(self.table.item(row, 7).text())

    def on_add_clicked(self):
        try:
            task = self.service.add_task(**self._form_values())
        except (ValueError, DatabaseError) as error:
            self._show_error(str(error))
            return
        self.clear_form()
        self.refresh_all()
        self.status_label.setText(f"Task added: {task.title}")

    def on_update_clicked(self):
        if not self._require_selection():
            return
        try:
            task = self.service.update_task(self.selected_id, **self._form_values())
        except (ValueError, DatabaseError) as error:
            self._show_error(str(error))
            return
        self.refresh_all()
        self.status_label.setText(f"Task updated: {task.title}")

    def on_complete_clicked(self):
        if not self._require_selection():
            return
        try:
            self.service.complete_task(self.selected_id)
        except (ValueError, DatabaseError) as error:
            self._show_error(str(error))
            return
        self.refresh_all()
        self.status_label.setText("Task marked as completed.")

    def on_delete_clicked(self):
        if not self._require_selection():
            return
        answer = QMessageBox.question(
            self, "Move to archive",
            f"Move the selected task to the archive?\nIt can be restored for {ARCHIVE_DAYS} days, "
            "then it is deleted permanently.")
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            self.service.delete_task(self.selected_id)
        except (ValueError, DatabaseError) as error:
            self._show_error(str(error))
            return
        self.clear_form()
        self.refresh_all()
        self.status_label.setText("Task moved to the archive.")

    def on_import_clicked(self):
        path, _ = QFileDialog.getOpenFileName(self, "Choose tasks.json", "", "JSON files (*.json)")
        if not path:
            return
        try:
            count = self.service.import_json(path)
        except (ValueError, DatabaseError) as error:
            self._show_error(str(error))
            return
        self.refresh_all()
        self.status_label.setText(f"Imported {count} task(s) from JSON.")

    # =====================================================================
    # slots: archive tab
    # =====================================================================
    def on_restore_clicked(self):
        task_id = self._selected_archive_id()
        if task_id is None:
            self._show_error("Select an archived task first.")
            return
        try:
            self.service.restore_task(task_id)
        except (ValueError, DatabaseError) as error:
            self._show_error(str(error))
            return
        self.refresh_all()
        self.status_label.setText("Task restored.")

    def on_purge_clicked(self):
        task_id = self._selected_archive_id()
        if task_id is None:
            self._show_error("Select an archived task first.")
            return
        answer = QMessageBox.question(
            self, "Delete permanently", "Delete this task permanently? This cannot be undone.")
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            self.service.delete_permanently(task_id)
        except (ValueError, DatabaseError) as error:
            self._show_error(str(error))
            return
        self.refresh_archive()
        self.status_label.setText("Task deleted permanently.")

    # =====================================================================
    # timer: alarms + automatic archive purge
    # =====================================================================
    def check_alarms(self):
        if self._alarm_dialog_open:
            return
        purged = self._purge_silently()
        if purged:
            self.refresh_archive()
            self.status_label.setText(f"{purged} archived task(s) older than "
                                      f"{ARCHIVE_DAYS} days were deleted.")
        try:
            due = self.service.due_alarms()
        except DatabaseError as error:
            self.status_label.setText(str(error))
            return
        if not due:
            return

        self._alarm_dialog_open = True
        try:
            for task in due:
                self._show_alarm(task)
        finally:
            self._alarm_dialog_open = False
        self.refresh_all()

    def _show_alarm(self, task):
        QApplication.beep()
        self.raise_()
        self.activateWindow()

        box = QMessageBox(self)
        box.setIcon(QMessageBox.Icon.Information)
        box.setWindowTitle("Task alarm")
        box.setText(f"Alarm: {task.title}")
        box.setInformativeText(
            f"Alarm time: {task.alarm_at}\nDue: {task.due_date or 'No due date'}")
        snooze_button = box.addButton(f"Snooze {SNOOZE_MINUTES} min",
                                      QMessageBox.ButtonRole.ActionRole)
        box.addButton("Dismiss", QMessageBox.ButtonRole.AcceptRole)
        box.exec()
        try:
            if box.clickedButton() is snooze_button:
                self.service.snooze_alarm(task.task_id, SNOOZE_MINUTES)
            else:
                self.service.dismiss_alarm(task.task_id)
        except (ValueError, DatabaseError) as error:
            self.status_label.setText(str(error))
