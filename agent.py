"""Setups graded by golive-gate. Each takes one recompete candidate and returns a bid call.

rules          capability keyword search (the baseline; no API key)
claude_agent   Claude, live (needs ANTHROPIC_API_KEY)
claude_replay  the recorded Claude calls in runs/claude, graded offline in CI
Claude's answers go through the same evidence guard (kit/bidcall.finish).
"""

from __future__ import annotations

import json
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

from golive_gate.runner import Response

from kit import bidcall, rules as rl
from kit import profile as pf

ROOT = Path(__file__).resolve().parent
RUNS = ROOT / "runs" / "claude"


def rules(case: dict):
    return Response(output=rl.decide(case["award"], pf.load()), cost_usd=0.0)


def claude_agent(case: dict):
    draft, usage = bidcall.live(case["award"])
    out = bidcall.finish(case["award"], draft)
    out["usage"] = usage
    return Response(output=out, cost_usd=usage["cost_usd"])


_calls: dict[str, int] = defaultdict(int)


@lru_cache(maxsize=None)
def _recorded(run: int) -> dict:
    path = RUNS / f"eval_run{run}.jsonl"
    return {r["id"]: r for r in map(json.loads, path.read_text(encoding="utf-8").splitlines())}


def claude_replay(case: dict):
    """Run k of a case uses the k-th recorded run, so three golive runs replay three live runs."""
    _calls[case["id"]] += 1
    rec = _recorded(_calls[case["id"]])[case["id"]]
    out = bidcall.finish(case["award"], rec["draft"])
    out["usage"] = rec["usage"]
    return Response(output=out, cost_usd=rec["usage"]["cost_usd"])
