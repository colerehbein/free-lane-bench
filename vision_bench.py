#!/usr/bin/env python3
"""Vision benchmark: OCR models vs gemma-E2B on Cole's actual book pages.

Usage: python3 vision_bench.py
Lanes (must be running):
  :8097 LightOnOCR-3-1B | :8096 GLM-OCR | :8095 gemma-E2B (extractor)
Test images:
  bns-page-220.png  — Diamond Sutra interlinear (CJK over English, diacritics)
  cjk-dense-003.png — pure CJK commentary page
"""
import base64
import json
import time
import urllib.request

IMAGES = [
    ("/Users/colerehbein/.hermes/cache/scratch/bns-page-220.png", "interlinear"),
    ("/Users/colerehbein/.hermes/cache/scratch/cjk-dense-003.png", "dense-CJK"),
]

LANES = [
    ("LightOnOCR-3", 8097),
    ("GLM-OCR", 8096),
    ("gemma-E2B (incumbent)", 8095),
]

PROMPT = ("Transcribe this page exactly as printed. Output the Chinese characters "
          "and the English text, preserving the original reading order. "
          "Do not translate, summarize, or add commentary.")


def bench(port, model_name, img_path, img_label):
    with open(img_path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
    payload = {
        "messages": [{"role": "user", "content": [
            {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}},
            {"type": "text", "text": PROMPT},
        ]}],
        "max_tokens": 2000,
        "temperature": 0,
    }
    req = urllib.request.Request(
        f"http://127.0.0.1:{port}/v1/chat/completions",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            d = json.loads(r.read())
    except Exception as e:
        return {"model": model_name, "image": img_label, "error": str(e)[:100]}
    elapsed = time.time() - t0
    msg = d["choices"][0]["message"]
    content = msg.get("content") or ""
    usage = d.get("usage", {})
    return {
        "model": model_name,
        "image": img_label,
        "seconds": round(elapsed, 1),
        "completion_tokens": usage.get("completion_tokens"),
        "prompt_tokens": usage.get("prompt_tokens"),
        "chars": len(content),
        "content": content,
    }


def main():
    results = []
    for name, port in LANES:
        for img, label in IMAGES:
            print(f"[bench] {name} on {label}...", flush=True)
            r = bench(port, name, img, label)
            results.append(r)
            if "error" in r:
                print(f"  ERROR: {r['error']}")
            else:
                print(f"  {r['seconds']}s | {r['completion_tokens']} tok | "
                      f"{r['chars']} chars")
                print("  --- first 400 chars ---")
                print("  " + r["content"][:400].replace("\n", "\n  "))
                print()
    out = "/Users/colerehbein/projects/free-model-bench/vision-bench-results.json"
    with open(out, "w") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(f"saved -> {out}")


if __name__ == "__main__":
    main()
