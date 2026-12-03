from kit import award as aw
from kit import bidcall, rules
from kit import profile as pf

A = {"award_id": "FA0000", "description": "RENDEZVOUS AND PROXIMITY OPERATIONS PROTOTYPE FOR SPACE DOMAIN AWARENESS",
     "psc_desc": "R&D- SPACE: SPACE FLIGHT (APPLIED RESEARCH)", "naics_desc": "RESEARCH AND DEVELOPMENT",
     "amount": 9_000_000, "agency": "Department of Defense", "sub_agency": "Department of the Air Force"}
B = {"award_id": "FA0001", "description": "LAUNCH SERVICES TASK ORDER", "psc_desc": "SPACE TRANSPORTATION",
     "naics_desc": "", "amount": 90_000_000}


def test_quote_must_appear():
    assert aw.quote_found("proximity operations", A)
    assert not aw.quote_found("orbital warfare", A)


def test_guard_drops_bad_citation_and_holds_pursue():
    draft = {"decision": "pursue", "fit": 80, "capabilities": ["C1", "C9"], "reasons": "", "next_step": "",
             "evidence": [{"capability": "C9", "award_text": "proximity operations"},
                          {"capability": "C1", "award_text": "inspection satellite"}]}
    out = bidcall.finish(A, draft)
    assert out["decision"] == "watch" and len(out["dropped"]) == 2 and out["capabilities"] == ["C1"]


def test_guard_keeps_good_citation():
    draft = {"decision": "pursue", "fit": 80, "capabilities": ["C1"], "reasons": "", "next_step": "",
             "evidence": [{"capability": "C1", "award_text": "Rendezvous and proximity operations"}]}
    assert bidcall.finish(A, draft)["decision"] == "pursue"


def test_rules_baseline():
    p = pf.load()
    assert rules.decide(A, p)["decision"] == "pursue"
    assert rules.decide(B, p)["decision"] == "pass"


def test_profile_ids():
    assert pf.capability_ids() == {f"C{i}" for i in range(1, 8)}


def test_health_board_states():
    from kit import health
    wk12 = {r["id"]: r for r in health.board(12)}
    assert wk12["A5"]["state"] == "at risk" and wk12["A3"]["expand"]
    assert wk12["A4"]["state"] == "watch"
