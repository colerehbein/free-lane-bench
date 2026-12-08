#!/usr/bin/env python3
"""Extraction benchmark: Qwen3.8-4B-uncensored vs gemma-E2B (hindsight's
current extractor) on real conversation text.

Both models get the SAME chunk of a real session (2026-10-14, small-model
unification work) and the SAME hindsight-style extraction instruction.
Scored on: fact accuracy, completeness, hallucination, structure, speed.

Lanes: :8094 Qwen3.8-4B | :8095 gemma-E2B
"""
import json
import time
import urllib.request

# Real conversation chunk from the 2026-10-14 session (verbatim-ish facts)
CHUNK = """
User asked why 4 models run at once. Audit found: hindsight extractor runs
gemma-4-E2B-it-qat-UD-Q4_K_XL on :8095 (extraction + vision proxy target);
Hermes runtime on :18434 autoloads the SAME gemma from
~/.hermes/models/ (duplicate) plus LFM2.5-VL-3B; whisper-server for STT;
kokoro for TTS. The oblit lane (:8090, gemma-4-E4B-OBLITERATED) is on-demand
only, not launchd-managed, currently down. Vision proxy
(vision_guardrail_proxy.py) routes to :8095. The inbox-sorter watches only
01-inbox and 90-sources/files/01_inbox, filing PDFs into
90-sources/files/library via gemma classification. User unified everything
onto one model: emptied the runtime presets (~/.hermes/runtimes/llamacpp/
presets.ini, backup .bak-20261014) and added provider local-gemma-e2b ->
http://127.0.0.1:8095/v1 via repo venv load_config/save_config (never
`hermes config set` — it mangles lists). User wants the uncensored version
of new small models. Bench candidates from the last 30 days: Qwen3.8-4B-
Distill-Heretic-Abliterated (uncensored, 547K dl), LightOnOCR-3-1B (Oct 7,
OCR specialist), GLM-OCR (battle-tested), Wald-4B (decision model,
Jev-compatible, competes for the routing role not extraction). User's test
images: bns-page-220.png (Diamond Sutra interlinear), cjk-dense-003.png
(pure CJK commentary). Cole reboots when swap debt accumulates; 22GB swap
once ground the box to 13.7 t/s from 30.9.
"""

INSTRUCTION = """Extract the durable, high-signal facts from this conversation chunk.
Output a JSON array of fact objects, each with:
- "fact": one declarative sentence (no imperative phrasing)
- "context": short label like "user preference", "environment fact", "project decision"
- "tags": list of topic tags
Rules: only facts that would matter in a FUTURE session; skip task progress
and transient state; never invent facts not present in the text."""

LANES = [
    ("Qwen3.8-4B-uncensored", 8094),
    ("gemma-E2B (incumbent)", 8095),
]


def run(port, name):
    payload = {
        "messages": [
            {"role": "system", "content": INSTRUCTION},
            {"role": "user", "content": CHUNK},
        ],
        "max_tokens": 2000,
        "temperature": 0,
    }
    req = urllib.request.Request(
        f"http://127.0.0.1:{port}/v1/chat/completions",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=600) as r:
        d = json.loads(r.read())
    elapsed = time.time() - t0
    content = d["choices"][0]["message"]["content"]
    usage = d.get("usage", {})
    # count facts (rough): JSON array entries
    import re
    facts = len(re.findall(r'"fact"', content))
    return {
        "model": name, "seconds": round(elapsed, 1),
        "completion_tokens": usage.get("completion_tokens"),
        "facts_extracted": facts, "content": content,
    }


def main():
    results = []
    for name, port in LANES:
        print(f"[bench] {name}...", flush=True)
        r = run(port, name)
        results.append(r)
        print(f"  {r['seconds']}s | {r['completion_tokens']} tok | "
              f"{r['facts_extracted']} facts")
        print("  --- output ---")
        print(r["content"][:1500])
        print()
    out = "/Users/colerehbein/projects/free-model-bench/extraction-bench-results.json"
    with open(out, "w") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(f"saved -> {out}")


if __name__ == "__main__":
    main()
