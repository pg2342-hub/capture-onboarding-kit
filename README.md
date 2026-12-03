# capture-onboarding-kit

[![ci](https://github.com/pg2342-hub/capture-onboarding-kit/actions/workflows/ci.yml/badge.svg)](https://github.com/pg2342-hub/capture-onboarding-kit/actions/workflows/ci.yml)

Demo page: https://pranavgudise.dev/capture-onboarding-kit/

The first weeks of putting a defense company on a contract-capture workflow, as code:

1. **Capability profile** (`data/profile.yml`): what the company can win, in the words contracting offices use, written from its public website and press coverage, plus a not-a-fit list. The pilot company is a venture-backed space defense company, described rather than named.
2. **Recompete inbox** (`scripts/fetch_usaspending.py`): real Department of Defense contracts from the public USAspending API whose period of performance ends in the next 24 months.
3. **Bid calls** (`kit/bidcall.py`): Claude marks each contract pursue, watch or pass, cites the capability and quotes the contract text that supports it. A guard drops any quote the contract does not contain and holds an unsupported pursue as watch.
4. **Go-live gate** (`golive.yml`, `checks.py`): 30 hand-labeled contracts, three runs, scored with [golive-gate](https://pypi.org/project/golive-gate/). Two critical checks: never send the capture team after out-of-scope work, never pass on a clear fit.
5. **Portfolio health board** (`kit/health.py`, `docs/health.html`): adoption, inbox accept rate, capture plans and bids per account turned into healthy, watch, at risk or ready to expand. Synthetic accounts.

## Run it yourself

```
pip install -r requirements.txt
python -m pytest -q tests
python scripts/fetch_usaspending.py            # public API, no key
golive run golive.yml --agent agent:rules --out reports/rules
ANTHROPIC_API_KEY=... python scripts/record_claude.py
golive run golive.yml --agent agent:claude_replay --out reports/claude
python scripts/build_demo.py
```

CI replays the recorded Claude runs through the same guard and gate, so it needs no key. The `live runs` workflow pulls fresh USAspending data and records new Claude runs. Calls that hit the API's concurrency limit are retried, never graded as answers; the `fill` step re-calls only those (used once, for 5 of 90 eval calls and 1 inbox call on 2026-12-03).

## Data

Contract records come from USAspending (public). The capability profile describes a real space defense company from its public website and press coverage, without naming it. Labels on the 30 eval contracts are my own judgment, with a reason for each. The portfolio accounts on the health board are synthetic.
