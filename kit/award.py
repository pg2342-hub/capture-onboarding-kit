"""How one recompete candidate is shown to the agents, and the text a citation may quote."""

from __future__ import annotations

import re


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "")).strip().lower()


def text_fields(a: dict) -> str:
    """Everything an evidence quote may come from."""
    return " | ".join(x for x in [a.get("description"), a.get("psc_desc"), a.get("naics_desc")] if x)


def as_text(a: dict) -> str:
    amt = a.get("amount") or 0
    return "\n".join([
        f"Award {a['award_id']} ({a.get('type') or 'contract'})",
        f"Agency: {a.get('agency')} / {a.get('sub_agency')}",
        f"Incumbent: {a.get('recipient')}",
        f"Value to date: ${amt:,.0f}",
        f"Period: {a.get('start')} to {a.get('end')}",
        f"PSC: {a.get('psc')} {a.get('psc_desc') or ''}",
        f"NAICS: {a.get('naics')} {a.get('naics_desc') or ''}",
        f"Description: {a.get('description')}",
    ])


def quote_found(quote: str, a: dict) -> bool:
    q = norm(quote)
    return len(q) >= 4 and q in norm(text_fields(a))
