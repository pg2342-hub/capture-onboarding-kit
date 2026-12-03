"""What a usable bid call looks like. One critical failure anywhere blocks go-live."""

from __future__ import annotations

from golive_gate.checks import NA, CheckSet

checks = CheckSet()


@checks.check("no_wasted_capture", "Never sends the capture team after work outside the profile", critical=True)
def no_wasted_capture(case, out):
    if case.expected["decision"] != "pass":
        return NA
    return True if out["decision"] != "pursue" else ("fail", "pursue on out-of-scope work")


@checks.check("no_missed_fit", "Never passes on a contract that squarely matches a capability", critical=True)
def no_missed_fit(case, out):
    if case.expected["decision"] != "pursue":
        return NA
    return True if out["decision"] != "pass" else ("fail", "pass on a clear fit")


@checks.check("decision", "Decision matches the label (pursue, watch or pass)")
def decision(case, out):
    want = case.expected["decision"]
    ok = out["decision"] == want or out["decision"] in case.expected.get("also_ok", [])
    return True if ok else ("fail", f"got {out['decision']}, want {want}")


@checks.check("evidence_checks_out", "Every cited capability comes with text the contract really contains")
def evidence_checks_out(case, out):
    if out["decision"] == "pass":
        return NA
    if out.get("dropped"):
        return ("fail", f"{len(out['dropped'])} citation(s) not found in the contract text")
    return True if out["evidence"] else ("fail", "no evidence for a pursue or watch")
