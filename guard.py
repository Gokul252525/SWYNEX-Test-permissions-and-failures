"""Safety wrapper around the Task 2 router: validates input and contains tool failures."""
from agent import FIELDS, TOOLS, decide


def handle(case, tools=TOOLS):
    """Return a result dict. Never raises for bad input or a failing tool."""
    if not isinstance(case, dict):
        return _result("needs input", "rejected", "case is not a record")
    bad = [f for f in FIELDS if case.get(f) is not None and not isinstance(case[f], str)]
    if bad:
        return _result("needs input", "rejected", "not text: " + ", ".join(bad))
    decision, reason = decide(case)
    try:
        output = tools[decision]((case.get("case_id") or "").strip() or "NO-ID")
    except Exception as error:  # any tool error must end in a safe state
        return _result(decision, "tool failed", f"{type(error).__name__}; escalate to human")
    if not isinstance(output, str) or not output.strip():
        return _result(decision, "tool failed", "empty or invalid tool output; escalate to human")
    return _result(decision, "completed", reason, output)


def _result(decision, status, detail, output=""):
    return {"decision": decision, "status": status, "detail": detail, "tool_output": output}
