"""Load the capability profile."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent


@lru_cache(maxsize=1)
def load() -> dict:
    return yaml.safe_load((ROOT / "data" / "profile.yml").read_text(encoding="utf-8"))


def capability_ids(prof: dict | None = None) -> set[str]:
    return {c["id"] for c in (prof or load())["capabilities"]}


def as_text(prof: dict | None = None) -> str:
    """The profile as Claude sees it: capabilities with ids and what is out of scope."""
    p = prof or load()
    lines = [f"Company: {p['company']}", p["summary"].strip(), "", "Capabilities (cite by id):"]
    for c in p["capabilities"]:
        lines.append(f"- {c['id']}: {c['name']} (terms: {', '.join(c['words'])})")
    lines += ["", "Not a fit (pass on these):"] + [f"- {x}" for x in p["not_a_fit"]]
    lines += ["", "Rules of thumb:"] + [f"- {x}" for x in p["rules_of_thumb"]]
    return "\n".join(lines)
