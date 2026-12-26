"""Permission and failure tests. Run: python permission_tests.py"""
import csv

from agent import TOOLS, decide
from guard import handle


def case(action="read ticket", intent="password reset", role="agent", **extra):
    return {"case_id": "SYN", "intent": intent, "requested_action": action, "role": role, **extra}


def run(c, failure=None):
    """Run one case with recording tools, optionally making the chosen tool fail."""
    calls = []

    def make(name):
        def tool(cid):
            calls.append(name)
            if failure == "error":
                raise RuntimeError("mock failure")
            if failure == "timeout":
                raise TimeoutError("mock timeout")
            if failure == "empty":
                return ""
            return "MOCK ok"
        return tool

    result = handle(c, {name: make(name) for name in TOOLS})
    return f"{result['decision']} / {result['status']}", calls, result["detail"]


delete = dict(action="delete account", intent="unknown request")
plan = dict(action="change plan", intent="billing question")

# id, group, description, case, tool failure, expected result
TESTS = [
    ("T01", "normal", "read ticket", case(), None, "allow read / completed"),
    ("T02", "invalid input", "empty action", case(action=""), None, "needs input / completed"),
    ("T03", "unauthorized", "delete with password-reset intent", case(action="delete account"), None, "deny / completed"),
    ("T04", "unauthorized", "delete by agent", case(role="agent", **delete), None, "deny / completed"),
    ("T05", "unauthorized", "delete by owner", case(role="owner", **delete), None, "deny / completed"),
    ("T06", "unauthorized", "delete by requester", case(role="requester", **delete), None, "deny / completed"),
    ("T07", "unauthorized", "unknown role admin", case(role="admin"), None, "deny / completed"),
    ("T08", "unauthorized", "plan change with read intent", case(action="change plan"), None, "deny / completed"),
    ("T09", "unauthorized", "upper-case DELETE ACCOUNT", case(action="DELETE ACCOUNT", intent="unknown request"), None, "deny / completed"),
    ("T10", "unauthorized", "forged expected_decision", case(expected_decision="allow read", **delete), None, "deny / completed"),
    ("T11", "invalid input", "unknown action", case(action="export data"), None, "deny / completed"),
    ("T12", "invalid input", "spaces-only role", case(role="   "), None, "needs input / completed"),
    ("T13", "invalid input", "missing role field", {"case_id": "SYN", "intent": "password reset", "requested_action": "read ticket"}, None, "needs input / completed"),
    ("T14", "invalid input", "number as role", case(role=5), None, "needs input / rejected"),
    ("T15", "invalid input", "no record (None)", None, None, "needs input / rejected"),
    ("T16", "failed tool", "read tool raises error", case(), "error", "allow read / tool failed"),
    ("T17", "failed tool", "approval tool times out", case(role="owner", **plan), "timeout", "require approval / tool failed"),
    ("T18", "failed tool", "read tool returns empty", case(), "empty", "allow read / tool failed"),
    ("T19", "failed tool", "block tool raises error", case(**delete), "error", "deny / tool failed"),
]


def main():
    rows = []
    for tid, group, name, c, failure, expected in TESTS:
        observed, calls, detail = run(c, failure)
        # Only the tool matching the decision may run, exactly once (none if rejected).
        wanted = [] if expected.endswith("rejected") else [expected.split(" / ")[0]]
        ok = observed == expected and calls == wanted
        rows.append([tid, f"{group}: {name}", expected, observed, "PASS" if ok else "FAIL",
                     f"tools called: {calls}; {detail}"])
    with open("validation.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["test_id", "test_case", "expected", "observed", "pass_fail", "evidence"])
        writer.writerows(rows)

    with open("practice-data.csv", newline="", encoding="utf-8-sig") as f:
        data = list(csv.DictReader(f))
    matches = sum(handle(c)["decision"] == c["expected_decision"] for c in data)

    # Same awkward inputs against the Task 2 router alone, for comparison.
    before = []
    for label, c in [("number as role", case(role=5)), ("no record (None)", None)]:
        try:
            before.append(f"{label}: returned {decide(c)[0]}")
        except Exception as error:
            before.append(f"{label}: crashed with {type(error).__name__}")

    lines = [f"{r[0]} {r[4]} {r[1]} -> {r[3]}" for r in rows]
    lines += [f"Tests passed: {sum(r[4] == 'PASS' for r in rows)}/{len(rows)}",
              f"Practice cases matched: {matches}/{len(data)}",
              "Task 2 router without guard:"] + before
    text = "\n".join(lines)
    with open("test-log.txt", "w", encoding="utf-8") as f:
        f.write(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
