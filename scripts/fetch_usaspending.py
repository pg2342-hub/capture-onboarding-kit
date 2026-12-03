"""Pull the real inputs from USAspending (public API, no key).

    python scripts/fetch_usaspending.py

Recompete candidates: DoD contract awards that match the profile's search terms and whose period of
   performance ends in the next 24 months. Written to data/raw/recompetes.json.
"""

from __future__ import annotations

import datetime as dt
import json
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
API = "https://api.usaspending.gov/api/v2/search/spending_by_award/"
FIELDS = ["Award ID", "Recipient Name", "Start Date", "End Date", "Award Amount", "Awarding Agency",
          "Awarding Sub Agency", "Description", "NAICS", "PSC", "generated_internal_id", "Contract Award Type"]
CONTRACTS = ["A", "B", "C", "D"]
TERMS = ["space domain awareness", "rendezvous and proximity", "space situational awareness", "orbital warfare",
         "space control", "tactically responsive space", "satellite bus", "space vehicle", "space test",
         "space-based interceptor", "missile tracking", "on-orbit", "spacecraft", "space operations training",
         "launch services", "satellite communications", "space command and control", "battle management"]


def post(body: dict) -> dict:
    for attempt in range(4):
        r = requests.post(API, json=body, timeout=90)
        if r.status_code == 200:
            return r.json()
        time.sleep(3 * (attempt + 1))
    r.raise_for_status()
    return {}


def search(filters: dict, pages: int = 3) -> list[dict]:
    rows = []
    for page in range(1, pages + 1):
        body = {"filters": filters, "fields": FIELDS, "limit": 100, "page": page,
                "sort": "Award Amount", "order": "desc", "subawards": False}
        data = post(body)
        rows += data.get("results", [])
        if not data.get("page_metadata", {}).get("hasNext"):
            break
    return rows


def code(v):
    return v.get("code") if isinstance(v, dict) else v


def desc(v):
    return v.get("description") if isinstance(v, dict) else None


def clean(r: dict, term: str | None = None) -> dict:
    return {
        "award_id": r.get("Award ID"),
        "internal_id": r.get("generated_internal_id"),
        "recipient": r.get("Recipient Name"),
        "start": r.get("Start Date"),
        "end": r.get("End Date"),
        "amount": r.get("Award Amount"),
        "agency": r.get("Awarding Agency"),
        "sub_agency": r.get("Awarding Sub Agency"),
        "description": (r.get("Description") or "").strip(),
        "naics": code(r.get("NAICS")), "naics_desc": desc(r.get("NAICS")),
        "psc": code(r.get("PSC")), "psc_desc": desc(r.get("PSC")),
        "type": r.get("Contract Award Type"),
        "url": f"https://www.usaspending.gov/award/{r.get('generated_internal_id')}",
        "matched_term": term,
    }


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    today = dt.date.today()
    horizon = today + dt.timedelta(days=730)
    window = [{"start_date": "2019-10-01", "end_date": today.isoformat()}]
    dod = [{"type": "awarding", "tier": "toptier", "name": "Department of Defense"}]
    found: dict[str, dict] = {}
    for term in TERMS:
        rows = search({"award_type_codes": CONTRACTS, "agencies": dod, "keywords": [term], "time_period": window})
        for r in rows:
            c = clean(r, term)
            end = c["end"] or ""
            if not (today.isoformat() <= end <= horizon.isoformat()):
                continue
            if (c["amount"] or 0) < 500_000:
                continue
            found.setdefault(c["internal_id"], c)
        print(f"{term!r}: {len(rows)} awards, {len(found)} recompete candidates so far")
    recs = sorted(found.values(), key=lambda c: -(c["amount"] or 0))
    meta = {"pulled_on": today.isoformat(), "source": API, "window_end": horizon.isoformat(), "terms": TERMS}
    (RAW / "recompetes.json").write_text(json.dumps({"meta": meta, "awards": recs}, indent=1), encoding="utf-8")

    print(f"recompetes: {len(recs)}")


if __name__ == "__main__":
    main()
