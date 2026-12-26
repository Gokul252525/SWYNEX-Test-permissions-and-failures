# Task 3: Test permissions and failures (simulated support triage agent)

## Run
Python 3.8 or later, no extra packages, all files in one folder: `python permission_tests.py`

## Workflow
practice-data.csv / synthetic test case -> guard.py (input checks) -> agent.py (Task 2 rules) -> mock tool (failures contained) -> validation.csv and test-log.txt

## Files
- `agent.py`: Task 2 router, unchanged (preceding output)
- `guard.py`: new wrapper for invalid input and failed tools
- `permission_tests.py`: synthetic tests and mock failures, defined in the script
- `practice-data.csv`: supplied input
- `validation.csv`, `test-log.txt`: generated evidence

## Decisions and assumptions
- The Task 2 router alone crashes on non-text values or a missing record; the guard rejects these.
- A failed or empty tool result is reported as `tool failed` for human follow-up, never as success.
- No automatic retry, to avoid repeating an action.
- A test passes only if the result matches and only the permitted mock tool was called.
- `expected_decision` never influences a decision.

## Limitations
- Tools and failures are mocks; a real hanging tool would also need an enforced time limit.
- The role is trusted as given; there is no authentication or ticket ownership check.
- Valid roles share the same rules, so a requester may request a plan change, subject to approval.
- Escalation is only recorded; no human queue exists.
- The tests cover the listed cases, not every possible input.
