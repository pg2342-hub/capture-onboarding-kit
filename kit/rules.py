"""Keyword baseline: the inbox a capability-word search would give. No model, no key."""

from __future__ import annotations

import re

from kit import award as aw

OUT_OF_SCOPE = {
    "launch": r"\blaunch (service|vehicle)s?\b|\blaunch services\b|\bnssl\b",
    "construction": r"\bconstruct|\bfacilit|\brenovat|\bmilcon\b|\breal property\b",
    "satcom": r"\bsatcom\b|satellite communications? (service|airtime|bandwidth|terminal)|\bterminals?\b",
    "staffing": r"\badvisory and assistance\b|\ba&as\b|\bstaffing\b|\badministrative\b|\bhelp desk\b",
    "weather": r"\bweather\b|\bmeteorolog",
}


def decide(a: dict, prof: dict) -> dict:
    text = aw.norm(aw.text_fields(a))
    hits, ev = [], []
    for c in prof["capabilities"]:
        for w in c["words"]:
            if re.search(r"\b" + re.escape(w.lower()) + r"\b", text):
                hits.append(c["id"])
                ev.append({"capability": c["id"], "award_text": w})
                break
    oos = [k for k, rx in OUT_OF_SCOPE.items() if re.search(rx, text)]
    big = (a.get("amount") or 0) >= 2_000_000
    if oos and not hits:
        d = "pass"
    elif len(hits) >= 2 and big:
        d = "pursue"
    elif hits:
        d = "watch"
    else:
        d = "pass"
    return {"decision": d, "fit": min(100, 30 * len(hits)), "capabilities": hits, "evidence": ev,
            "reasons": f"{len(hits)} capability term(s) matched" + (f"; out of scope: {', '.join(oos)}" if oos else ""),
            "next_step": ""}
