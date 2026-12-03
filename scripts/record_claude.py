"""Record live Claude bid calls.

    ANTHROPIC_API_KEY=... python scripts/record_claude.py [--runs 3] [--inbox 150]

1. The labeled eval cases, three runs: runs/claude/eval_run{k}.jsonl
2. The whole recompete inbox once (largest first, capped): runs/claude/inbox.jsonl
Grading replays these through the same evidence guard, so CI needs no API key.
"""

from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import anthropic  # noqa: E402

from kit import bidcall  # noqa: E402

OUT = ROOT / "runs" / "claude"


def record(items: list[tuple[str, dict]], path: Path, client) -> None:
    def one(item):
        cid, a = item
        err = ""
        for _ in range(3):
            try:
                draft, usage = bidcall.live(a, client)
                return {"id": cid, "draft": draft, "usage": usage}
            except Exception as exc:
                err = f"{type(exc).__name__}: {exc}"
        return {"id": cid, "draft": None, "usage": {"cost_usd": 0, "latency_s": 0}, "error": err}

    probe = one(items[0])
    if "error" in probe:
        sys.exit(f"First call failed, stopping: {probe['error']}")
    with ThreadPoolExecutor(max_workers=6) as pool:
        res = [probe] + list(pool.map(one, items[1:]))
    res.sort(key=lambda r: r["id"])
    path.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in res), encoding="utf-8")
    errs = [x for x in res if "error" in x]
    print(f"{path.name}: {len(res)} calls, ${sum(x['usage']['cost_usd'] for x in res):.3f}, errors {len(errs)}")
    for x in errs[:5]:
        print(f"  {x['id']}: {x['error'][:300]}")
    if len(errs) > max(3, len(res) // 10):
        sys.exit("Too many failed calls; not grading a broken run")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--inbox", type=int, default=300)
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    client = anthropic.Anthropic()
    cases_path = ROOT / "data" / "eval_cases.jsonl"
    if cases_path.exists():
        cases = [json.loads(l) for l in cases_path.read_text().splitlines()]
        items = [(c["id"], c["input"]["award"]) for c in cases]
        for k in range(1, a.runs + 1):
            record(items, OUT / f"eval_run{k}.jsonl", client)
    raw = json.loads((ROOT / "data" / "raw" / "recompetes.json").read_text())["awards"][: a.inbox]
    record([(r["internal_id"], r) for r in raw], OUT / "inbox.jsonl", client)
