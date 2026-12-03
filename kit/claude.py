"""One Claude call with a JSON schema, timed and priced."""

from __future__ import annotations

import json
import os
import time

MODEL = os.environ.get("KIT_MODEL", "claude-opus-5-5")
PRICE_IN, PRICE_OUT = 4.0 / 1e6, 20.0 / 1e6  # USD per token, list price, for the cost column


def call(system: str, user: str, schema: dict, client=None) -> tuple[dict, dict]:
    import anthropic

    client = client or anthropic.Anthropic()
    t0 = time.time()
    msg = client.beta.messages.create(
        model=MODEL,
        max_tokens=8000,
        system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        output_config={"effort": "low", "format": {"type": "json_schema", "schema": schema}},
        messages=[{"role": "user", "content": user}],
    )
    latency = time.time() - t0
    if msg.stop_reason == "refusal":
        raise RuntimeError("model declined the request")
    text = next(b.text for b in msg.content if b.type == "text")
    u = msg.usage
    cache_read = getattr(u, "cache_read_input_tokens", 0) or 0
    cache_write = getattr(u, "cache_creation_input_tokens", 0) or 0
    cost = u.input_tokens * PRICE_IN + cache_read * PRICE_IN * 0.05 + cache_write * PRICE_IN * 1.25 + u.output_tokens * PRICE_OUT
    return json.loads(text), {"model": msg.model, "latency_s": round(latency, 2), "cost_usd": round(cost, 5),
                              "input_tokens": u.input_tokens, "cache_read": cache_read, "output_tokens": u.output_tokens}
