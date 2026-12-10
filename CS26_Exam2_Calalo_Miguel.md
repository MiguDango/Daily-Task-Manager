# CS 26 Exam 2 – Python Program Technical Documentation

**Program:** Daily Task Manager
**Student:** Calalo, Miguel Agustin
**Course:** CS 26 – Software Development Fundamentals
**Assessment:** Exam 2 – Python Program Technical Documentation (Weeks 4–5)

## A. Program Title and Overview

The **Daily Task Manager** is a command-line Python program for students and other users. Users can add tasks with a title, description, and optional due date, view tasks, mark them completed, and delete them.

Tasks are saved in a JSON file and loaded the next time the program runs. The program uses lists, tuples, dictionaries, functions, loops, conditions, file handling, and error handling.

## B. Problem Description

People forget tasks and due dates when they don't write them down. This program gives a simple way to record and review them.

**Inputs:** menu choice (1–5), title, description, optional due date (`YYYY-MM-DD`), task number.

**Processing:** check for an empty title, validate the due date, store each task as a dictionary in a list, use functions for each action, read and write the JSON file.

**Outputs:** numbered task list with status, confirmation messages, error messages, saved JSON file.

## C. Program Objectives

1. Add a task with title, description, and optional due date.
2. Show saved tasks with their status.
3. Mark a task as completed.
4. Delete a task.
5. Save and load tasks with JSON so they stay between runs.

## D. Requirements and Features

**Requirements:** Python 3.8 or newer, an editor such as PyCharm, no extra packages.

**Features:** add, view, complete, and delete tasks; save and load with JSON; reject an empty title; check the date format; reject invalid menu choices and task numbers.

**Limitations:**
- Text menu only.
- One local task list in `tasks.json`.
- No user accounts, reminders, calendar, or graphical interface.
- If the JSON file is damaged, the program warns the user and starts with an empty list. It does not repair the file.

## E. Program Structure

```text
Daily-Task-Manager/
├── main.py
├── tasks.json
├── README.md
├── pseudocode.txt
├── TEST_CASES.md
└── .gitignore
```

| File | Purpose |
|---|---|
| `main.py` | Menu, functions, validation, and task actions |
| `tasks.json` | Saved tasks (starts as `[]`) |
| `README.md` | Project info and how to run |
| `pseudocode.txt` | Main logic in pseudocode |
| `TEST_CASES.md` | Test cases and results |
| `.gitignore` | Skips Python cache files |

`main.py` is the only source file. It imports `json`, `datetime` (to check the date format), and `Path` (to find `tasks.json`), all from the standard library. The program is split into functions, not into several modules.

## F. Data Structures

**List** – holds all tasks, since tasks are added and removed.
```python
tasks = load_tasks()
```

**Tuple** – holds the five menu labels, which never change.
```python
MENU_OPTIONS = ("Add a task", "View tasks", "Mark a task as completed",
                "Delete a task", "Exit")
```

**Dictionary** – holds one task, so each part is read by name.
```python
task = {"title": title, "description": description,
        "due_date": due_date, "completed": False}
```

## G. Functions

| Function | Parameters | Returns | Purpose |
|---|---|---|---|
| `load_tasks()` | none | list of tasks | Read tasks from JSON |
| `save_tasks(tasks)` | `tasks` | none | Write tasks to JSON |
| `add_task(tasks)` | `tasks` | none | Get, check, and add a task |
| `view_tasks(tasks)` | `tasks` | none | Show tasks and status |
| `get_task_index(tasks, action)` | `tasks`, `action` | index or `None` | Get and check a task number |
| `complete_task(tasks)` | `tasks` | none | Mark a task completed |
| `delete_task(tasks)` | `tasks` | none | Remove a task |
| `show_menu()` | none | none | Print the menu |
| `main()` | none | none | Load tasks and run the menu loop |

**Adding a task:** a new dictionary is appended to the list, then `save_tasks()` writes the list. `completed` starts as `False` (Pending).
```python
tasks.append(task)
save_tasks(tasks)
```

**Checking a task number:** the entry is converted to an integer. Non-numbers and numbers out of range are rejected. A valid number returns a zero-based index.
```python
try:
    number = int(input(f"Task number to {action}: "))
except ValueError:
    print("Please enter a whole number.")
    return None

if number < 1 or number > len(tasks):
    print(f"Choose a number from 1 to {len(tasks)}.")
    return None

return number - 1
```

## H. File Handling

The program saves tasks in `tasks.json`.

```python
with DATA_FILE.open("r", encoding="utf-8") as file:   # read
    data = json.load(file)

with DATA_FILE.open("w", encoding="utf-8") as file:   # write
    json.dump(tasks, file, indent=4)
```

`with` closes the file when the block ends, even if an error happens.

- Missing file: return an empty list.
- Invalid JSON or unreadable file: show a warning, return an empty list.
- JSON that is not a list: return an empty list.
- Save fails: show an error message.

## I. Error Handling

| Situation | Handling |
|---|---|
| Empty title | Message; task not added |
| Wrong date format | Ask for `YYYY-MM-DD` |
| Task number not a number | Ask for a whole number |
| Task number out of range | Show valid range; no change |
| Missing, unreadable, or bad JSON | Handle error; use empty list |
| File cannot be saved | Show error message |
| Invalid menu choice | Message; back to menu |

There is no general handler for every error, so some unexpected errors may not be caught.

## J. Testing, Debugging, and Results

| ID | Scenario | Input / Action | Expected | Simulated actual | Status |
|---|---|---|---|---|---|
| TC01 | Normal | Add `Study Python`, `Review loops`, `2026-11-20`; view | Saved, shown as Pending | "Task added successfully"; shown as Pending | PASS |
| TC02 | Number too low | Add one task; complete number `0` | Rejected with valid range | "Choose a number from 1 to 1." | PASS |
| TC03 | Invalid menu | Enter `hello` | Invalid-choice message; continue | "Invalid choice. Select a number from 1 to 5." | PASS |
| TC04 | Invalid date | Due date `20-11-2026` | Rejected; not saved | "Invalid date. Use YYYY-MM-DD."; not saved | PASS |
| TC05 | Persistence | Add task, exit, restart, view | Task still shown | `Read chapter` shown after restart | PASS |

No defect was seen in these five simulated tests. They check that task data is correct, invalid data is rejected, task numbers stay in range, and saved data lasts between runs. They do not prove the program is free of faults, so more testing may be needed.

## K. Conclusion

The Daily Task Manager is a command-line program that adds, views, completes, and deletes tasks and saves them with JSON. It shows lists, tuples, dictionaries, functions, loops, conditions, file handling, and error handling.

Its limits are no graphical interface, user accounts, reminders, or multi-user storage. Future ideas: task priorities, search and filtering, and a graphical interface.

## L. References

- CS 26 – Software Development Fundamentals, *Exam 2: Python Program Technical Documentation (Weeks 4–5)*, student instructions.
- Python Software Foundation, *Python Documentation*: https://docs.python.org/3/
- Python Software Foundation, *json — JSON encoder and decoder*: https://docs.python.org/3/library/json.html

**Acknowledgment:** AI assistance was used to help with proper grammar and revisions.
