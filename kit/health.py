"""Portfolio health board: which accounts on the capture platform are healthy, slipping or ready to expand.

The accounts are synthetic and generic (no real customers). Each has a scripted 12-week trajectory, so the
board can be read at week 4 (end of onboarding) and week 12 (first renewal conversation).
The rules below are the point: they turn usage into a status a deployment lead can act on.
"""

from __future__ import annotations

ACCOUNTS = [
    # name, segment, seats, renewal_week, weekly path: (active seats, inbox items reviewed, accepted, capture plans, bids)
    {"id": "A1", "name": "Space startup", "segment": "Venture-backed, 40 people", "seats": 5, "renewal_week": 26,
     "path": lambda w: (min(5, 2 + w // 2), 25 + 3 * w, 6 + w // 2, w // 3, w // 6)},
    {"id": "A2", "name": "Drone maker", "segment": "Venture-backed, 150 people", "seats": 8, "renewal_week": 16,
     "path": lambda w: (max(2, 6 - w // 3), max(4, 30 - 2 * w), max(1, 5 - w // 3), 1 if w < 6 else 0, 0)},
    {"id": "A3", "name": "Prime division", "segment": "Fortune 500 business unit", "seats": 30, "renewal_week": 40,
     "path": lambda w: (min(30, 6 + 2 * w), 60 + 8 * w, 12 + w, w // 2, w // 4)},
    {"id": "A4", "name": "AI lab, public sector team", "segment": "AI company new to government, 6 people", "seats": 6, "renewal_week": 20,
     "path": lambda w: (6, 40 + 4 * w, 30 + 3 * w, w // 2, w // 5)},
    {"id": "A5", "name": "Mid-tier supplier", "segment": "Traditional supplier, 900 people", "seats": 12, "renewal_week": 14,
     "path": lambda w: (3, 10 if w < 4 else 0, 1 if w < 4 else 0, 0, 0)},
    {"id": "A6", "name": "Allied drone maker", "segment": "Allied company entering NATO procurement", "seats": 4, "renewal_week": 30,
     "path": lambda w: (min(4, 1 + w // 2), 8 + 2 * w, 2 + w // 3, w // 5, 0)},
    {"id": "A7", "name": "Services consultancy", "segment": "Government services firm, 300 people", "seats": 10, "renewal_week": 22,
     "path": lambda w: (min(10, 4 + w), 20 + 6 * w, 2 + w // 4, w // 4, w // 8)},
]


def week_metrics(acct: dict, week: int) -> dict:
    active, reviewed, accepted, plans, bids = acct["path"](week)
    return {"active": active, "reviewed": reviewed, "accepted": accepted, "plans": plans, "bids": bids}


def status(acct: dict, week: int, m: dict) -> dict:
    flags = []
    adoption = m["active"] / acct["seats"]
    accept = m["accepted"] / m["reviewed"] if m["reviewed"] else 0.0
    weeks_left = acct["renewal_week"] - week
    if adoption < 0.4:
        flags.append(f"Only {m['active']} of {acct['seats']} seats active")
    if m["reviewed"] == 0:
        flags.append("Nobody reviewed the inbox this week")
    elif accept < 0.10:
        flags.append(f"Accepts {accept:.0%} of the inbox: the profile needs tuning")
    elif accept > 0.60:
        flags.append(f"Accepts {accept:.0%} of the inbox: it is not filtering")
    if m["plans"] == 0 and week >= 6:
        flags.append("No capture plan opened yet")
    if weeks_left <= 12 and m["bids"] == 0 and week >= 4:
        flags.append(f"Renewal in {weeks_left} weeks and no bid submitted with the platform")
    expand = adoption >= 0.95 and 0.10 <= accept <= 0.60 and m["plans"] >= 2
    if any(f.startswith("Renewal") or f.startswith("Nobody") for f in flags) or len(flags) >= 3:
        state = "at risk"
    elif flags:
        state = "watch"
    else:
        state = "healthy"
    return {"state": state, "flags": flags, "expand": expand, "adoption": round(adoption, 2), "accept_rate": round(accept, 2),
            "weeks_to_renewal": weeks_left}


def board(week: int) -> list[dict]:
    rows = []
    for a in ACCOUNTS:
        m = week_metrics(a, week)
        rows.append({"id": a["id"], "name": a["name"], "segment": a["segment"], "seats": a["seats"],
                     "renewal_week": a["renewal_week"], **m, **status(a, week, m)})
    return rows
