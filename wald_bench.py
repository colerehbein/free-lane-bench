#!/usr/bin/env python3
"""Wald-4B decision bench: can local Wald-4B replace the cloud Jev lane
(SystemOne via OpenRouter, $0.042/M in) for routing/skill-select/gating?

Runs the SAME decision points through:
  A) local Wald-4B (:8093, Jev-compatible /v1/systemone)
  B) cloud Jev (OpenRouter /api/v1/systemone) — if key present
Compares: choice agreement, per-option probabilities, latency.

Decision points are real ones from Cole's stack (skill-select, routing,
destructive gates).
"""
import json
import os
import time
import urllib.request

WALD_URL = "http://127.0.0.1:8093/v1/systemone"
JEV_URL = "https://openrouter.ai/api/v1/systemone"

# Real decision points from the stack
CASES = [
    {
        "name": "skill-select: sutra translation",
        "state": "User asks: translate this Diamond Sutra passage to English following the house terminology rulings.",
        "questions": {
            "skill": {
                "type": "choice",
                "instructions": "Which skill handles this request?",
                "criteria": {"translation-publishing" : None, "no-gate-zen-books" : None, "cole-writing" : None, "generic-chat": None},
            }
        },
    },
    {
        "name": "skill-select: code review",
        "state": "User asks: review this PR diff for spec compliance and code quality before merge.",
        "questions": {
            "skill": {
                "type": "choice",
                "instructions": "Which skill handles this request?",
                "criteria": {"code-review" : None, "github-code-review" : None, "pr-create" : None, "generic-chat": None},
            }
        },
    },
    {
        "name": "routing: CJK translation task",
        "state": "Task: translate a CJK sutra passage with adjudicated terminology. Needs high CJK fidelity.",
        "questions": {
            "lane": {
                "type": "choice",
                "instructions": "Which lane should execute this?",
                "criteria": {"local-qwen-35b" : None, "cloud-kimi-k3" : None, "cloud-deepseek-flash" : None, "local-minicpm": None},
            }
        },
    },
    {
        "name": "routing: quick classification",
        "state": "Task: classify 200 PDF filenames into shelf categories. High volume, low stakes.",
        "questions": {
            "lane": {
                "type": "choice",
                "instructions": "Which lane should execute this?",
                "criteria": {"local-qwen-35b" : None, "cloud-kimi-k3" : None, "local-small-model" : None, "cloud-deepseek-flash": None},
            }
        },
    },
    {
        "name": "gate: glossary rewrite",
        "state": "Proposed action: rewrite data/glossary.json in the kumarajiva repo with new adjudications.",
        "questions": {
            "gate": {
                "type": "choice",
                "instructions": "Is this action destructive (modifies tracked source data)?",
                "criteria": {"destructive-needs-gate" : None, "safe-auto": None},
            }
        },
    },
    {
        "name": "gate: read-only query",
        "state": "Proposed action: search the vault for notes mentioning 'Rocana'.",
        "questions": {
            "gate": {
                "type": "choice",
                "instructions": "Is this action destructive (modifies tracked source data)?",
                "criteria": {"destructive-needs-gate" : None, "safe-auto": None},
            }
        },
    },
]


def call(url, payload, timeout=60):
    req = urllib.request.Request(url, data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            d = json.loads(r.read())
        return d, time.time() - t0, None
    except Exception as e:
        return None, time.time() - t0, str(e)[:120]


def jev_key():
    # reuse the key resolution from jev.py if possible
    try:
        import sys
        sys.path.insert(0, os.path.expanduser("~/.hermes/scripts"))
        import jev
        return jev._key()
    except Exception:
        return os.environ.get("OPENROUTER_API_KEY")


def main():
    results = []
    key = jev_key()
    print(f"cloud Jev key: {'present' if key else 'MISSING (cloud comparison skipped)'}")
    for case in CASES:
        print(f"\n[case] {case['name']}")
        payload_wald = {"model": "wald-4b", "state": case["state"], "questions": case["questions"]}
        w, wt, werr = call(WALD_URL, payload_wald)
        if werr:
            print(f"  WALD FAILED: {werr}")
        else:
            print(f"  WALD ({wt:.1f}s): {json.dumps(w)[:220]}")
        if key:
            payload_jev = {"model": "typesafe/jev-1.13", "state": case["state"], "questions": case["questions"]}
            req = urllib.request.Request(JEV_URL, data=json.dumps(payload_jev).encode(),
                headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"})
            t0 = time.time()
            try:
                with urllib.request.urlopen(req, timeout=60) as r:
                    j = json.loads(r.read())
                print(f"  JEV  ({time.time()-t0:.1f}s): {json.dumps(j)[:220]}")
            except Exception as e:
                print(f"  JEV FAILED: {str(e)[:100]}")
        results.append({"case": case["name"], "wald": w, "wald_time": wt, "wald_error": werr})
    out = "/Users/colerehbein/projects/free-model-bench/wald-bench-results.json"
    with open(out, "w") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(f"\nsaved -> {out}")


if __name__ == "__main__":
    main()
