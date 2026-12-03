"""Write data/eval_cases.jsonl: 30 real recompete candidates from the USAspending pull, each with my label and why.

    python scripts/make_cases.py

Labels (pursue / watch / pass) are judgment calls made against data/profile.yml before any model run.
also_ok lists a second answer a reasonable capture lead could defend.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# award_id -> (label, also_ok, why)
LABELS = {
    # pursue: squarely on a capability, Space Force or MDA customer, worth a capture plan
    "TRAINING COMPLEX RANGE CONTROL SYSTEM": ("pursue", [], "Software for the Space Force's space test and training range: training (C7) plus mission software (C3), home customer."),
    "AUTONOMOUS MULTI-SPECTRAL RESIDENT SPACE": ("pursue", ["watch"], "Autonomous characterization of resident space objects is the company's core mission (C1, C2); the follow-on is worth a plan."),
    "SOSA RF PAYLOAD FOR ENHANCED SPACE DOMAIN": ("pursue", ["watch"], "Space domain awareness payload for Space Force (C2, payloads); size justifies a plan."),
    "ANDURIL INDUSTRIES TO PROVIDE NETWORK OPER": ("watch", ["pursue"], "SDA sensor network (C2), but the work is running and monitoring ground sensors, which the company does not do."),
    "SPACE MOBILITY AND LOGISTICS (SML) TECH": ("pursue", ["watch"], "Docking and proximity operations STRATFI (C1); the follow-on is core work, even with a strong incumbent."),
    # watch: real overlap, but a services seat, an adjacent mission, or too small for a plan
    "GLOBAL SENSOR MANAGER": ("watch", ["pursue"], "Sensor tasking for the space surveillance network is SDA (C2), but the order is staff support to a USSPACECOM division."),
    "SPACE DOMAIN AWARENESS SUPPORT SERVICES": ("watch", ["pursue"], "SDA mission, but a large support-services task order; a teaming angle more than a prime bid."),
    "RAPID ON-ORBIT SPACE TECHNOLOGY EVALUATION": ("watch", ["pursue"], "On-orbit test ring (C5, C7 adjacent); a ride or payload partner, not a prime."),
    "SPACE TRANSPORT LAYER TRANCHE 0": ("watch", [], "SDA space vehicles, but a transport (communications) layer; adjacent to the small satellite line (C5)."),
    "MEGA CLASS SATELLITE BUS": ("watch", [], "Satellite bus development (C5 adjacent); a large-bus program, not the company's class of vehicle."),
    "RELATIVE NAVIGATION FOR RENDEZVOUS": ("watch", ["pursue"], "RPO relative navigation (C1), but about $1M: track for the follow-on, no plan yet."),
    "PATTERN RECOGNITION OF ADVERSARY SPACECRAFT": ("watch", ["pursue"], "Adversary spacecraft behavior (C2, C3), but about $1M."),
    "LOW EARTH ORBIT SPACE DOMAIN AWARENESS OPTICAL FENCE": ("watch", [], "SDA (C2) but a ground optical sensor build; partner or data angle."),
    "SNAPET TO 07": ("watch", ["pursue"], "Space test and training complex assessments (C7) run by a university lab; teaming more than prime."),
    "4 TES EMS SPACE CONTROL": ("watch", ["pass"], "Space control training squadron support (C6, C7 adjacent), but an electromagnetic spectrum services seat."),
    # pass: on the not-a-fit list or outside the profile
    "NATIONAL SECURITY SPACE LAUNCH (NSSL) PHASE 3 LANE 2 LAUNCH SERVICES": ("pass", [], "Launch services: not a fit."),
    "NATIONAL SECURITY SPACE LAUNCH PHASE 2 LAUNCH SERVICES": ("pass", [], "Launch services: not a fit."),
    "ADVANCED BATTLE MANAGEMENT OPS FACILITY": ("pass", [], "Facility construction: not a fit."),
    "NEW SATELLITE COMMUNICATIONS FACILITY": ("pass", [], "Military construction: not a fit."),
    "SPACE SEGMENT- 250 MHZ (KU)": ("pass", [], "Commercial satcom bandwidth: not a fit."),
    "WHITE HOUSE COMMUNICATIONS AGENCY": ("pass", [], "Wireless devices and service: not a fit."),
    "PAC-3 PRODUCTION": ("pass", [], "Missile production; matched only on a search term."),
    "WEATHER SYSTEM FOLLOW-ON": ("pass", [], "Weather satellite: on the not-a-fit list."),
    "AUTOMATED CONTRACT PREPARATION SYSTEM": ("pass", [], "IT services: not a fit."),
    "SPACE-BASED INTERCEPTORS (SBI) CLOUD": ("pass", ["watch"], "Cloud hosting for the interceptor program; the program matters (C6), this order does not."),
    "SATELLITE COMMUNICATIONS SUSTAINMENT SUPPORT SERVICES": ("pass", [], "Satcom sustainment labor: not a fit."),
    "HELLFIRE": ("pass", [], "Missile production; matched only on a search term."),
    "NAVSATCOMFAC": ("pass", [], "Satcom facility operations and maintenance: not a fit."),
    "ON-ORBIT NUCLEAR POWER (JETSON)": ("pass", [], "Space nuclear power: on the not-a-fit list."),
    "NATIONAL SPACE TEST AND TRAINING CENTER ADVISORY AND ASSISTANCE": ("pass", ["watch"], "Advisory and assistance staffing for the training center, not training systems."),
}


def main() -> None:
    awards = json.loads((ROOT / "data" / "raw" / "recompetes.json").read_text())["awards"]
    rows, used = [], set()
    for key, (label, also, why) in LABELS.items():
        match = next((a for a in awards if key in a["description"].upper() and a["internal_id"] not in used), None)
        if match is None:
            raise SystemExit(f"no award matches {key!r}")
        used.add(match["internal_id"])
        n = len(rows) + 1
        rows.append({"id": f"R{n:02d}", "group": label, "title": match["description"][:90],
                     "input": {"id": f"R{n:02d}", "award": match},
                     "expected": {"decision": label, "also_ok": also, "why": why}})
    (ROOT / "data" / "eval_cases.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    print(len(rows), "cases;", {g: sum(r["group"] == g for r in rows) for g in ("pursue", "watch", "pass")})


if __name__ == "__main__":
    main()
