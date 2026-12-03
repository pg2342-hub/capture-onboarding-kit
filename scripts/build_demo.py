"""Build docs/index.html (the bid-call gate and the inbox) and docs/health.html (the portfolio board).

    python scripts/build_demo.py
"""

from __future__ import annotations

import html
import json
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from kit import bidcall, health  # noqa: E402
from kit import profile as pf  # noqa: E402

REPO = "capture-onboarding-kit"
E = html.escape
BASE = (ROOT / "scripts" / "base.css").read_text()
CASES = [json.loads(l) for l in (ROOT / "data" / "eval_cases.jsonl").read_text().splitlines()]
RAW = json.loads((ROOT / "data" / "raw" / "recompetes.json").read_text())
CAPS = {c["id"]: c["name"] for c in pf.load()["capabilities"]}
CRIT = {"no_wasted_capture", "no_missed_fit"}


def report(name):
    p = ROOT / "reports" / name / "results.json"
    return json.loads(p.read_text()) if p.exists() else None


def money(x):
    x = x or 0
    return f"${x / 1e6:,.1f}M" if x >= 1e6 else f"${x / 1e3:,.0f}K"


def case_state(c):
    runs = c["runs"]
    if any(set(r["failed_checks"]) & CRIT for r in runs):
        return "crit"
    return "pass" if all(r["passed"] for r in runs) else "fail"


def verdict_row(rep, who, sub):
    if rep is None:
        return ""
    cells = []
    for c in rep["cases"]:
        st = case_state(c)
        lab = {"pass": "passed on all three runs", "fail": "failed on at least one run", "crit": "had a critical error"}[st]
        cells.append(f'<a class="cell {st}" href="#case-{c["id"]}" data-case="{c["id"]}" aria-label="{E(who)} case {c["id"]} {lab}"></a>')
    worst = min(r["passed"] for r in rep["summary"]["by_run"])
    crit = max(r["critical"] for r in rep["summary"]["by_run"])
    go = rep["decision"] == "go"
    cost = rep["summary"]["total_cost_usd"] / max(1, rep["runs"] * len(rep["cases"]))
    extra = f"<br>${cost:.4f} per contract" if cost else "<br>no model calls"
    return (f'<div class="vrow"><div class="vwho"><b>{E(who)}</b><span>{E(sub)}</span></div>'
            f'<div class="strip" role="group" aria-label="{E(who)}: every case">{"".join(cells)}</div>'
            f'<div class="vscore"><b>{worst}</b><span>of 30 on the worst run<br>{crit} critical{extra}</span></div>'
            f'<span class="gate {"go" if go else "nogo"}">{"GO" if go else "NO-GO"}</span></div>')


def inbox_rows():
    p = ROOT / "runs" / "claude" / "inbox.jsonl"
    if not p.exists():
        return []
    by_id = {a["internal_id"]: a for a in RAW["awards"]}
    out = []
    for line in p.read_text().splitlines():
        r = json.loads(line)
        a = by_id.get(r["id"])
        if a is None or r.get("draft") is None:
            continue
        o = bidcall.finish(a, r.get("draft"))
        out.append({"a": a, "o": o, "usage": r.get("usage", {})})
    return out


SMALL = {"a", "an", "and", "as", "at", "by", "for", "from", "in", "of", "on", "or", "the", "to", "with"}
KEEP = {"SDA", "SSA", "RPO", "LEO", "GEO", "AFRL", "DARPA", "NRO", "MDA", "NSSL", "SBIR", "SOSA", "RF", "II", "III", "IV",
        "USSPACECOM", "NSTTC", "SNAPET", "EMS", "TES", "STRATFI", "SML", "DAF", "AI", "SBI", "IT", "DISA", "WHCA",
        "MILCON", "PAC-3", "MSE", "ABMS", "JETSON", "QTY", "D2P2", "LLC", "INC", "NAVSATCOMFAC", "SATCOM", "C2", "A&AS", "ISR",
        "US", "USA", "NASA", "SSFB", "QZSS-HP", "EC2-S", "GPS", "IDIQ", "CO", "LP", "LC", "ULA", "USSF", "SSC", "ROOSTER", "K2"}


def nice(t: str, n: int = 0) -> str:
    """Title case that keeps acronyms and program codes in capitals; cut at a word boundary when n is set."""
    if n and len(t) > n:
        t = t[:n].rsplit(" ", 1)[0].rstrip(",;-") + "..."
    out = []
    for i, w in enumerate(t.split()):
        core = w.strip("(),.;:")
        if core.upper() in KEEP or any(ch.isdigit() for ch in core):
            out.append(w.upper() if core.upper() not in {"TO", "INC", "LLC"} or i == 0 else w.capitalize())
        elif i and core.lower() in SMALL:
            out.append(w.lower())
        else:
            out.append(w.capitalize())
    return " ".join(out)


def funnel_svg(rows):
    """One bar per search term: how Claude split that term's contracts into pursue, watch and pass. Drawn to scale."""
    by = defaultdict(Counter)
    for r in rows:
        by[r["a"]["matched_term"]][r["o"]["decision"]] += 1
    terms = sorted(by, key=lambda t: (-(by[t]["pursue"] * 100 + by[t]["watch"]), -sum(by[t].values())))
    mx = max(sum(by[t].values()) for t in terms)
    W, L, BH, GAP = 720, 210, 20, 9
    scale = (W - L - 60) / mx
    H = len(terms) * (BH + GAP) + 10
    g = []
    for i, t in enumerate(terms):
        y = i * (BH + GAP) + 4
        x = L
        g.append(f'<text x="{L - 10}" y="{y + 14}" text-anchor="end" class="lb">{E(t)}</text>')
        for k, cls in (("pursue", "sp"), ("watch", "sw"), ("pass", "sx")):
            n = by[t][k]
            if n:
                w = n * scale
                g.append(f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{BH}" class="{cls}"><title>{E(t)}: {n} {k}</title></rect>')
                if k == "pursue" or w > 22:
                    g.append(f'<text x="{x + w / 2:.1f}" y="{y + 14}" text-anchor="middle" class="in {cls}t">{n}</text>' if w > 16 else "")
                x += w
        g.append(f'<text x="{x + 6:.1f}" y="{y + 14}" class="tot">{sum(by[t].values())}</text>')
    return (f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Claude decisions by search term" class="funnel">{"".join(g)}</svg>'
            '<div class="legend fl"><span><i class="sp"></i>Pursue</span><span><i class="sw"></i>Watch</span><span><i class="sx"></i>Pass</span><span>Bar length is the number of contracts; the number at the end is the total.</span></div>')


def run_cell(rep_case):
    if rep_case is None:
        return "<td>Not run</td>"
    ds = [r["output"]["decision"] for r in rep_case["runs"]]
    fails = sorted({f for r in rep_case["runs"] for f in r["failed_checks"]})
    st = case_state(rep_case)
    label = ds[0] if len(set(ds)) == 1 else " / ".join(ds)
    times = " (all 3 runs)" if len(set(ds)) == 1 else ""
    why = ""
    if fails:
        reasons = sorted({r["verdicts"][f]["reason"] for r in rep_case["runs"] for f in r["failed_checks"] if r["verdicts"][f]["reason"]})
        why = f'<div class="why">{E("; ".join(reasons))}</div>'
    cls = {"pass": "v ok", "fail": "v bad", "crit": "v bad crit"}[st]
    return f'<td class="{cls}">{E(label)}{times}{why}</td>'


def page_index():
    rules, claude = report("rules"), report("claude")
    rows = inbox_rows()
    rc = {c["id"]: c for c in (rules or {}).get("cases", [])}
    cc = {c["id"]: c for c in (claude or {}).get("cases", [])}
    dec = Counter(r["o"]["decision"] for r in rows)
    pursue = sorted([r for r in rows if r["o"]["decision"] == "pursue"], key=lambda r: -(r["a"]["amount"] or 0))
    flagged = sum(1 for r in rows if r["o"].get("flag"))
    dropped = sum(len(r["o"].get("dropped", [])) for r in rows)
    inbox_cost = sum(r["usage"].get("cost_usd", 0) for r in rows)
    lat = [r["usage"].get("latency_s", 0) for r in rows if r["usage"].get("latency_s")]
    lat_med = sorted(lat)[len(lat) // 2] if lat else 0

    case_rows = []
    for c in CASES:
        a = c["input"]["award"]
        ex = c["expected"]
        cr = cc.get(c["id"])
        ev = ""
        if cr:
            e0 = cr["runs"][0]["output"]
            ev = "; ".join(f'{e["capability"]}: "{e["award_text"]}"' for e in e0.get("evidence", []))
        lab = ex["decision"] + (f" (or {', '.join(ex['also_ok'])})" if ex["also_ok"] else "")
        case_rows.append(
            f'<tr id="case-{c["id"]}" data-tier="{ex["decision"]}"><td class="n">{c["id"]}</td>'
            f'<td class="tx"><a href="{E(a["url"])}">{E(nice(a["description"], 110))}</a>'
            f'<div class="ch">{E(a["sub_agency"] or "")} · {E(nice(a["recipient"] or ""))} · {money(a["amount"])} · ends {E(a["end"])}</div></td>'
            f'<td><b>{E(lab)}</b><div class="why">{E(ex["why"])}</div></td>'
            f'{run_cell(rc.get(c["id"]))}{run_cell(cr)}'
            f'<td class="tx ch">{E(ev)}</td></tr>')

    pur_rows = []
    for r in pursue:
        a, o = r["a"], r["o"]
        q = "; ".join(f'{e["capability"]} "{e["award_text"]}"' for e in o["evidence"])
        pur_rows.append(
            f'<tr><td class="tx"><a href="{E(a["url"])}">{E(nice(a["description"], 100))}</a>'
            f'<div class="ch">{E(a["sub_agency"] or "")} · incumbent {E(nice(a["recipient"] or ""))}</div></td>'
            f'<td class="n">{money(a["amount"])}</td><td class="n">{E(a["end"])}</td>'
            f'<td class="tx ch">{E(q)}</td><td class="tx ch">{E(o.get("next_step", ""))}</td></tr>')

    counts = Counter(c["expected"]["decision"] for c in CASES)
    seg = "".join(f'<button type="button" role="radio" aria-checked="{str(k == "all").lower()}" data-t="{k}">{lab}&nbsp; <span>{n}</span></button>'
                  for k, lab, n in [("all", "All", len(CASES)), ("pursue", "Pursue", counts["pursue"]),
                                    ("watch", "Watch", counts["watch"]), ("pass", "Pass", counts["pass"])])
    caps = "".join(f"<li><b>{k}</b> {E(v)}</li>" for k, v in CAPS.items())
    funnel = funnel_svg(rows) if rows else "<p>Inbox not recorded yet.</p>"
    pulled = RAW["meta"]["pulled_on"]
    n_in = len(RAW["awards"])

    body = f"""<main>
<div class="head">
<h1>Capture onboarding kit</h1>
<p class="lead">The first weeks of putting a space defense company on a contract capture workflow, as code. A capability profile, an inbox of real Defense contracts that end in the next 24 months, and a pursue, watch or pass call on each one that quotes the contract text behind it.</p>
</div>
<section class="verdict" aria-labelledby="verdict-h">
  <div class="vhead"><h2 id="verdict-h">Same 30 real contracts, three runs each</h2><p>Gate: <b>27 of 30 on every run, no critical errors</b></p></div>
  {verdict_row(rules, "Keyword search", "Capability terms matched against the contract text")}
  {verdict_row(claude, "Claude with an evidence guard", "Bid call plus quotes; unsupported quotes are dropped")}
  <div class="legend"><span><i class="pass"></i>Passed all three runs</span><span><i class="fail"></i>Failed a run</span><span><i class="crit"></i>Critical: chased out-of-scope work or passed on a clear fit</span><span>Select a square to read the case.</span></div>
</section>
<div class="layout">
<div class="content">
  <h2 id="inbox">The first inbox</h2>
  <p class="point">USAspending returned <b>{n_in} Defense contracts</b> that match the search terms and end between {pulled} and {E(RAW["meta"]["window_end"])}. Claude marked <b>{dec["pursue"]} pursue</b>, {dec["watch"]} watch and {dec["pass"]} pass, at about ${inbox_cost / max(1, len(rows)):.3f} and {lat_med:.0f} seconds per contract. The guard dropped {dropped} quotes it could not find in the contract text and held {flagged} pursue calls back as watch.</p>
  {funnel}
  <p class="note">Broad terms like launch services and satellite communications fill the inbox with work this company does not do. That noise is why week 1 is spent tuning the profile with the capture lead, and why the not-a-fit list matters as much as the capabilities.</p>

  <h2 id="pursue">The pursue list</h2>
  <div class="scroll"><table class="t"><thead><tr><th>Contract</th><th>Value</th><th>Ends</th><th>Evidence</th><th>Next step</th></tr></thead><tbody>{"".join(pur_rows)}</tbody></table></div>

  <h2 id="detail">Every labeled case</h2>
  <p class="note">I labeled 30 contracts from the pull before any model ran. "Or" marks a second answer a capture lead could defend, which also counts as a pass.</p>
  <div class="seg" role="radiogroup" aria-label="Filter by label">{seg}</div>
  <div class="scroll"><table class="t" id="cases"><thead><tr><th>#</th><th>Contract</th><th>My label</th><th>Keyword search</th><th>Claude</th><th>Claude's evidence (run 1)</th></tr></thead><tbody>{"".join(case_rows)}</tbody></table></div>

  <h2 id="profile">The capability profile</h2>
  <p class="point">Seven capabilities in the words contracting offices use, plus a not-a-fit list. Every call must cite these ids.</p>
  <ul class="caps">{caps}</ul>
</div>
<aside class="side" aria-label="About this build">
  <nav aria-label="On this page"><a href="#inbox">The first inbox</a><a href="#pursue">The pursue list</a><a href="#detail">Every labeled case</a><a href="#profile">The capability profile</a><a href="health.html">Portfolio health board</a></nav>
  <div><h3>Data</h3><p>Contracts are real, from the public USAspending API, pulled {pulled}. The capability profile describes a real venture-backed space defense company from its public website and press coverage, without naming it. The 30 labels are my own judgment. Nothing is invented.</p></div>
  <div><h3>Run it yourself</h3><p>Python 3.12. CI replays the recorded Claude runs, so it needs no key.</p><pre>pip install -r requirements.txt
python scripts/fetch_usaspending.py
golive run golive.yml --agent agent:rules</pre></div>
  <div><a class="pill" href="https://github.com/pg2342-hub/{REPO}">Code on GitHub</a></div>
</aside>
</div>
</main>"""
    return wrap("Capture onboarding kit",
                f"Claude bid calls on {n_in} real expiring Defense contracts for a space defense company, gated on 30 labeled cases.",
                body, EXTRA_INDEX, SCRIPT_INDEX)


def page_health():
    weeks = {w: health.board(w) for w in (4, 12)}
    panes = []
    for w, rows in weeks.items():
        cnt = Counter(r["state"] for r in rows)
        exp = sum(r["expand"] for r in rows)
        tiles = []
        for r in rows:
            fl = "".join(f"<li>{E(f)}</li>" for f in r["flags"]) or "<li>No flags</li>"
            badge = {"healthy": "go", "watch": "mid", "at risk": "nogo"}[r["state"]]
            tiles.append(
                f'<button type="button" class="tile" aria-expanded="false"><span class="tn">{E(r["name"])}</span>'
                f'<span class="gate {badge}">{E(r["state"].upper())}</span>{"<span class=xp>READY TO EXPAND</span>" if r["expand"] else ""}'
                f'<span class="ts">{E(r["segment"])}</span>'
                f'<span class="tm">{r["active"]} of {r["seats"]} seats active · accepts {r["accept_rate"]:.0%} of inbox · '
                f'{r["plans"]} capture plan{"s" * (r["plans"] != 1)} · {r["bids"]} bid{"s" * (r["bids"] != 1)} · renewal in {r["weeks_to_renewal"]} weeks</span>'
                f'<ul class="tf">{fl}</ul></button>')
        bar = "".join(f'<span class="bar {k.replace(" ", "")}" style="flex:{cnt[k]}">{cnt[k]} {k}</span>' for k in ("healthy", "watch", "at risk") if cnt[k])
        panes.append(f'<div class="pane" data-w="{w}" {"hidden" if w != 4 else ""}><div class="sum">{bar}</div>'
                     f'<p class="note">{exp} account{"s" if exp != 1 else ""} ready to expand.</p><div class="board">{"".join(tiles)}</div></div>')
    rules_html = """<ul class="caps">
<li>Fewer than 40% of paid seats active: watch.</li>
<li>Nobody reviewed the inbox this week: at risk.</li>
<li>Accepts under 10% of the inbox: the profile needs tuning. Over 60%: it is not filtering.</li>
<li>No capture plan by week 6: watch.</li>
<li>Renewal within 12 weeks and no bid submitted with the platform: at risk.</li>
<li>Every seat active, a healthy accept rate and two or more capture plans: ready to expand.</li></ul>"""
    body = f"""<main>
<div class="head"><h1>Portfolio health board</h1>
<p class="lead">How a deployment lead watches a book of accounts on a capture platform: seat use, how much of the inbox each team accepts, capture plans and bids, turned into healthy, watch, at risk or ready to expand.</p></div>
<section class="verdict" aria-labelledby="hb">
<div class="vhead"><h2 id="hb">Seven accounts</h2>
<div class="seg" role="radiogroup" aria-label="Week"><button type="button" role="radio" aria-checked="true" data-w="4">Week 4, end of onboarding</button><button type="button" role="radio" aria-checked="false" data-w="12">Week 12, before renewals</button></div></div>
<div class="hb">{"".join(panes)}</div>
</section>
<div class="layout"><div class="content">
<h2 id="rules">The rules behind each status</h2>{rules_html}
<p class="note">The same thresholds are the scorecard for the onboarding pilot in the <a href="index.html">capture onboarding kit</a>, so one account and a whole book are judged the same way.</p>
</div>
<aside class="side" aria-label="About this board"><nav><a href="index.html">Capture onboarding kit</a><a href="#rules">The rules</a></nav>
<div><h3>Data</h3><p>All seven accounts are synthetic, with scripted 12-week usage. The rules in kit/health.py are the point.</p></div>
<div><h3>Run it yourself</h3><pre>python -c "from kit import health; print(health.board(12))"</pre></div>
<div><a class="pill" href="https://github.com/pg2342-hub/{REPO}">Code on GitHub</a></div></aside></div>
</main>"""
    return wrap("Portfolio health board", "Seven synthetic accounts on a capture platform, scored healthy, watch, at risk or ready to expand at week 4 and week 12.",
                body, EXTRA_HEALTH, SCRIPT_HEALTH)


EXTRA_INDEX = """
.strip{grid-template-columns:repeat(30,minmax(0,1fr))}
.funnel{width:100%;height:auto;margin:8px 0 0}
.funnel .lb{font:400 13px var(--sans);fill:var(--ink-2)}
.funnel .tot{font:400 12px var(--mono);fill:var(--ink-2)}
.funnel .in{font:500 11px var(--mono)}
.sp{fill:var(--green)}.sw{fill:var(--green-wash);stroke:var(--green);stroke-width:1}.sx{fill:var(--rule)}
.spt{fill:var(--paper)}.swt{fill:var(--green-deep)}.sxt{fill:var(--ink)}
.fl{border:0;padding:8px 0 0}
.fl .sp{background:var(--green)}.fl .sw{background:var(--green-wash);border-color:var(--green)}.fl .sx{background:var(--rule)}
.caps{font-size:15px;max-width:44em}.caps b{font-family:var(--mono);font-weight:500;margin-right:6px}
.t td a{color:var(--ink)}
"""
EXTRA_HEALTH = """
.vhead .seg{margin:0}
.hb{padding:18px 24px 24px}
.sum{display:flex;gap:4px;margin:0 0 6px}
.bar{display:block;padding:8px 10px;border-radius:8px;font:500 13px var(--mono);white-space:nowrap;overflow:hidden}
.bar.healthy{background:var(--green-wash);color:var(--green)}
.bar.watch{background:var(--paper);border:1.5px dashed var(--ink);color:var(--ink)}
.bar.atrisk{background:var(--ink);color:var(--paper)}
.board{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:12px;margin-top:12px}
.tile{all:unset;box-sizing:border-box;cursor:pointer;display:flex;flex-direction:column;gap:8px;padding:16px;border:1px solid var(--rule);border-radius:14px;background:var(--paper)}
.tile:focus-visible{outline:2px solid var(--ink)}
.tn{font:300 20px/1.2 var(--serif)}
.tile .gate{justify-self:start;align-self:flex-start}
.gate.mid{background:var(--paper);color:var(--ink);border:1.5px dashed var(--ink)}
.xp{font:500 12px var(--mono);color:var(--green-deep)}
.ts{font-size:13px;color:var(--ink-2)}
.tm{font-size:13px}
.tf{display:none;margin:0;padding-left:18px;font-size:13px}
.tile[aria-expanded=true] .tf{display:block}
"""
SCRIPT_INDEX = """<script>
const seg=[...document.querySelectorAll('.seg button')];
seg.forEach(b=>b.addEventListener('click',()=>{
 seg.forEach(x=>x.setAttribute('aria-checked',String(x===b)));
 const t=b.dataset.t;document.querySelectorAll('#cases tbody tr').forEach(r=>r.hidden=!(t==='all'||r.dataset.tier===t));
}));
document.querySelectorAll('.cell').forEach(c=>c.addEventListener('click',()=>{
 document.querySelectorAll('#cases tr').forEach(r=>{r.classList.remove('lit');r.hidden=false});
 seg.forEach(x=>x.setAttribute('aria-checked',String(x.dataset.t==='all')));
 const row=document.getElementById('case-'+c.dataset.case); row&&row.classList.add('lit');
}));
</script>"""
SCRIPT_HEALTH = """<script>
const seg=[...document.querySelectorAll('.seg button')];
seg.forEach(b=>b.addEventListener('click',()=>{
 seg.forEach(x=>x.setAttribute('aria-checked',String(x===b)));
 document.querySelectorAll('.pane').forEach(p=>p.hidden=p.dataset.w!==b.dataset.w);
}));
document.querySelectorAll('.tile').forEach(t=>t.addEventListener('click',()=>t.setAttribute('aria-expanded',String(t.getAttribute('aria-expanded')!=='true'))));
</script>"""


def wrap(title, desc, body, extra, script):
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{E(title)}</title><meta name="description" content="{E(desc)}"><style>{BASE}{extra}</style></head><body>{body}{script}</body></html>')


if __name__ == "__main__":
    docs = ROOT / "docs"
    docs.mkdir(exist_ok=True)
    (docs / "index.html").write_text(page_index(), encoding="utf-8")
    (docs / "health.html").write_text(page_health(), encoding="utf-8")
    subprocess.run([sys.executable, str(ROOT / "scripts" / "demo_chrome.py"), str(docs / "index.html"), str(docs / "health.html"), "--repo", REPO], check=True)
    print("wrote docs/index.html and docs/health.html")
