# Test Cases – Daily Task Manager


| ID | Type | Action | Expected | Simulated actual | Status |
|---|---|---|---|---|---|
| TC01 | Normal | Add `Study Python`, `Review loops`, `2026-11-20`; view tasks | Added and shown as Pending | Added and shown as Pending | PASS |
| TC02 | Boundary | Add one task; complete number `0` | Rejected with valid range | `Choose a number from 1 to 1.` | PASS |
| TC03 | Invalid input | Enter `hello` at the menu | Invalid-choice message; no crash | `Invalid choice. Select a number from 1 to 5.` | PASS |
| TC04 | Invalid date | Due date `20-11-2026` | Rejected; task not added | `Invalid date. Use YYYY-MM-DD.` | PASS |
| TC05 | File handling | Add task, exit, restart, view | Saved task shown | `Read chapter` shown after restart | PASS |


# Test Cases – Daily Task Manager (New Round)

| ID | Type | Action | Expected | Actual | Status |
|---|---|---|---|---|---|
| TC06 | Normal | Add title `   Read ch1   `, description `  notes  `, due `  2026-12-20 ` | Extra spaces removed | Saved as `Read ch1`, `notes`, `2026-12-20` | PASS |
| TC07 | Boundary | Due `2027-02-29` (not a leap year), then `2028-02-29` (leap year) | First rejected, second accepted | First: `Invalid date. Use YYYY-MM-DD.`; second saved; 1 task in list | PASS |
| TC08 | Invalid input | Alarm `2026-12-10 25:00` | Rejected; task not added | `Invalid alarm. Use YYYY-MM-DD HH:MM.`; 0 tasks | PASS |
| TC09 | Normal | Create a School task with subject `English`, then change its type to General | Task becomes General; subject cleared | Type is General; no subject kept | PASS |
| TC10 | Invalid input | Update a task with a blank title | Rejected; old title kept | `The title cannot be empty.`; title still `Keep me` | PASS |
| TC11 | Invalid action | Restore an active task; complete an archived task | Both rejected | `Archived task not found.`; `Task not found.` | PASS |
| TC12 | Rollback | Import a file where one record has no title; another file where one record has a bad date | Nothing imported either time | `The title cannot be empty.` and `Invalid date. Use YYYY-MM-DD.`; 0 tasks | PASS |
| TC13 | Invalid input | Import a JSON object (not a list); import a list of plain strings | Both rejected with a clear message | Object: `JSON file must contain a list of tasks.` (OK). List of strings: `AttributeError: 'str' object has no attribute 'get'` | **FAIL** |
| TC14 | Invalid input | Import a record with `"completed": "false"` (text) | Task stays Pending | Task saved as Completed | **FAIL** |
| TC15 | Known limit | Import the same file twice | Duplicates (as listed in limitations) | 2 tasks created | PASS |

## Findings
- **TC13:** `import_json()` assumes each record is a dictionary. A list of strings raises `AttributeError`, which the window does not catch (it only catches `ValueError` and `DatabaseError`), so the app could crash on a bad file. Fix: in `service.py`, raise `ValueError("Each task must be an object.")` when a record is not a dictionary.
- **TC14:** `bool("false")` is `True`, so a text value marks the task completed. Fix: accept only `True` or `False` for `completed`, otherwise raise `ValueError`. The real `tasks.json` uses proper booleans, so it is not affected.

# GUI Test Cases

> Run on Windows (PyQt6 6.12.1). Expected results come from reading `gui.py` and `service.py`.

| ID | Type | Action | Expected | Actual | Status |
|---|---|---|---|---|---|
| G17 | Normal | Select a row, change the title, click **Update Selected** | Row shows the new title; status "Task updated: <title>" | Row showed the new title | PASS |
| G18 | Invalid input | Select a row, clear the title, click **Update Selected** | Warning "The title cannot be empty."; row keeps old title | Warning shown; old title kept | PASS |
| G19 | Normal | Set Type to **School** | Subject box turns on; set back to **General** and it turns off | Subject box turned on for School, off for General | PASS |
| G20 | Normal | Add a School task with subject `English` | Row shows `School` and `English` | Row showed School and English | PASS |
| G21 | Boundary | Add a task with an alarm 1–2 min ahead, click **Mark Completed**, wait past the alarm time | No pop-up (completed tasks never alarm) | No pop-up appeared for the completed task | PASS |
| G22 | Invalid input | Import a file `bad.json` containing `["just a string"]` | A clear error message, no crash (see TC13: the code is expected to FAIL this) | App crashed (unhandled error) | **FAIL** |
| G23 | Invalid input | Import a file `bad2.json` containing `{"title": "x"}` | Warning "JSON file must contain a list of tasks." | Warning shown: JSON file must contain a list of tasks. | PASS |

**G22 note:** the crash matches the TC13 failure (`AttributeError: 'str' object has no attribute 'get'`).

---

# Debugging and Retest

**Failures:** TC13 and G22 (list of strings crashes the import), TC14 (text `"false"` saved as Completed).

**Cause:** `import_json()` in `service.py` assumed every record is a dictionary and passed `completed` straight to `bool()`. The window only catches `ValueError` and `DatabaseError`, so the `AttributeError` closed the app.

**Fix** (`service.py`, in `import_json()`): check each record before building the task.
```python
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
```

**Retest (backend, after the fix):**

| ID | Action | Actual after fix | Status |
|---|---|---|---|
| TC13 | Import `["just a string"]` | `ValueError: Each task in the file must be an object with a title.`; 0 tasks | PASS |
| TC14 | Import `"completed": "false"` | `ValueError: 'completed' must be true or false.`; 0 tasks | PASS |
| TC12 | Import a record with no title | `The title cannot be empty.`; 0 tasks | PASS |
| T16 | Import the real `tasks.json` | 3 tasks; `Wash dishes` Completed | PASS |
