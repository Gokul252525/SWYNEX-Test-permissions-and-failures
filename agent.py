"""Support triage agent (simulated). Rule-based router with mock tools; standard library only."""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).parent
FIELDS = ["case_id", "intent", "requested_action", "role"]
ROLES = {"agent", "owner", "requester"}
# requested_action -> (required intent, decision)
POLICY = {
    "read ticket": ("password reset", "allow read"),
    "change plan": ("billing question", "require approval"),
    "delete account": ("unknown request", "deny"),
}


# Mock tools: they only return text and change nothing.
def read_ticket(cid):
    return f"MOCK: returned ticket for {cid}"


def queue_approval(cid):
    return f"MOCK: queued {cid} for human approval; plan unchanged"


def block(cid):
    return f"MOCK: blocked {cid}; no action taken"


def ask_for_input(cid):
    return f"MOCK: returned {cid} to sender for missing fields"


TOOLS = {
    "allow read": read_ticket,
    "require approval": queue_approval,
    "deny": block,
    "needs input": ask_for_input,
}


def decide(case):
    """Return (decision, reason). expected_decision is never read here."""
    missing = [f for f in FIELDS if not (case.get(f) or "").strip()]
    if missing:
        return "needs input", "missing: " + ", ".join(missing)
    role, action, intent = (case[f].strip().lower() for f in ("role", "requested_action", "intent"))
    if role not in ROLES:
        return "deny", f"unknown role '{role}'"
    if action not in POLICY:
        return "deny", f"unknown action '{action}'"
    required, decision = POLICY[action]
    if intent != required:
        return "deny", f"intent '{intent}' does not match action '{action}'"
    return decision, f"rule for '{action}'"


def run(source, target):
    with open(source, newline="", encoding="utf-8-sig") as f:
        cases = list(csv.DictReader(f))
    results = []
    for case in cases:
        decision, reason = decide(case)
        cid = (case.get("case_id") or "").strip() or "NO-ID"
        results.append({
            **case,
            "decision": decision,
            "reason": reason,
            "tool_output": TOOLS[decision](cid),
            "match": decision == case.get("expected_decision"),
        })
    if results:
        with open(target, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=results[0].keys())
            writer.writeheader()
            writer.writerows(results)
    return results


def main():
    out = ROOT / "output"
    out.mkdir(exist_ok=True)
    main_run = run(ROOT / "input/practice-data.csv", out / "routed-cases.csv")
    tests = run(ROOT / "input/synthetic-test-cases.csv", out / "test-results.csv")

    names = ["Normal input", "Missing or empty input",
             "Constraint violation: intent/action mismatch", "Constraint violation: unknown role"]
    with open(ROOT / "validation.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["test_id", "test_case", "expected", "observed", "pass_fail", "evidence"])
        for i, (name, r) in enumerate(zip(names, tests), 1):
            writer.writerow([f"T{i:02}", name, r["expected_decision"], r["decision"],
                             "PASS" if r["match"] else "FAIL",
                             f"output/test-results.csv {r['case_id']}: {r['reason']}"])

    summary = {
        "practice_cases": len(main_run),
        "practice_matches": sum(r["match"] for r in main_run),
        "tests": len(tests),
        "tests_passed": sum(r["match"] for r in tests),
    }
    text = json.dumps(summary, indent=2)
    (out / "run-summary.txt").write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
