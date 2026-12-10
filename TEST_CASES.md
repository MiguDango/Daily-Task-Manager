# Test Cases – Daily Task Manager

> These results are simulated. Run the same tests in PyCharm and update the actual results if your instructor asks for your own test evidence.

| ID | Type | Action | Expected | Simulated actual | Status |
|---|---|---|---|---|---|
| TC01 | Normal | Add `Study Python`, `Review loops`, `2026-11-20`; view tasks | Added and shown as Pending | Added and shown as Pending | PASS |
| TC02 | Boundary | Add one task; complete number `0` | Rejected with valid range | `Choose a number from 1 to 1.` | PASS |
| TC03 | Invalid input | Enter `hello` at the menu | Invalid-choice message; no crash | `Invalid choice. Select a number from 1 to 5.` | PASS |
| TC04 | Invalid date | Due date `20-11-2026` | Rejected; task not added | `Invalid date. Use YYYY-MM-DD.` | PASS |
| TC05 | File handling | Add task, exit, restart, view | Saved task shown | `Read chapter` shown after restart | PASS |
