"""The agent step: bid / watch / pass on one recompete, with evidence the guard can check."""

from __future__ import annotations

from kit import award as aw
from kit import claude
from kit import profile as pf

SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["decision", "fit", "capabilities", "evidence", "reasons", "next_step"],
    "properties": {
        "decision": {"type": "string", "enum": ["pursue", "watch", "pass"]},
        "fit": {"type": "integer"},
        "capabilities": {"type": "array", "items": {"type": "string"}},
        "evidence": {"type": "array", "items": {
            "type": "object", "additionalProperties": False, "required": ["capability", "award_text"],
            "properties": {"capability": {"type": "string"}, "award_text": {"type": "string"}}}},
        "reasons": {"type": "string"},
        "next_step": {"type": "string"},
    },
}

SYSTEM = """You screen expiring federal contracts for a company's capture team during its first weeks on a capture platform.
For one contract that is up for recompete, decide:
- pursue: the work matches a listed capability, the customer is one the company already serves or should, and the size justifies a capture effort. The capture lead should open a capture plan now.
- watch: some overlap (adjacent mission, a teaming or subcontract angle, or too early or small to plan), worth tracking but not a capture plan yet.
- pass: outside the capability profile or on the not-a-fit list.
Rules:
- Cite only capability ids from the profile.
- For every capability you cite, give award_text copied word for word from the contract's Description, PSC or NAICS text (a few words is enough). Never paraphrase in award_text.
- pursue needs at least one cited capability with award_text. If the contract text is too thin to tell, choose watch.
- fit is 0 to 100. reasons is two plain sentences a capture lead can act on. next_step is one concrete action (who to call, what to read) or empty for pass.

CAPABILITY PROFILE
"""


def system_prompt() -> str:
    return SYSTEM + pf.as_text()


def live(a: dict, client=None) -> tuple[dict, dict]:
    return claude.call(system_prompt(), aw.as_text(a), SCHEMA, client)


def finish(a: dict, draft: dict | None) -> dict:
    """The guard. Drop evidence that cites an unknown capability or text the contract does not contain.
    A pursue left with no supported evidence goes to the capture lead as watch, flagged."""
    if not draft:
        return {"decision": "watch", "fit": 0, "capabilities": [], "evidence": [], "dropped": [],
                "reasons": "No answer recorded; sent to the capture lead.", "next_step": "", "flag": "no answer"}
    ids = pf.capability_ids()
    keep, dropped = [], []
    for e in draft.get("evidence", []):
        ok = e.get("capability") in ids and aw.quote_found(e.get("award_text", ""), a)
        (keep if ok else dropped).append(e)
    out = dict(draft)
    out["evidence"] = keep
    out["dropped"] = dropped
    out["capabilities"] = [c for c in draft.get("capabilities", []) if c in ids]
    out["flag"] = ""
    if out["decision"] == "pursue" and not keep:
        out["decision"] = "watch"
        out["flag"] = "pursue without checkable evidence, held as watch"
    return out
