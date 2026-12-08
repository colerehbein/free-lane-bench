#!/usr/bin/env bash
# Qwen3.8-27B bench wave: NVFP4 quant + MTP heads on Metal.
# One file (cdiamond iMatrix-NVFP4-MTP), three configs:
#   1. baseline  — no MTP (the AR decode number)
#   2. mtp-d8    — MTP speculative, depth 8
#   3. vision    — mmproj page test
# One model at a time; kill between. Output: bench-wave2-results.txt

set -u
M=~/.lmstudio/models/bench-wave2
BIN=~/projects/llama.cpp/build/bin/llama-server
MODEL="$M/Qwen3.8-27B-iMatrix-NVFP4-MTP.gguf"
MMPROJ="$M/mmproj-Qwen3.8-27B-F16.gguf"
LOG=~/.hermes/logs/bench-wave2.log
OUT=~/projects/free-model-bench/bench-wave2-results.txt
ESSAY='{"messages":[{"role":"user","content":"Write a detailed 300-word essay about the history of cartography, including at least five specific historical details."}],"max_tokens":400,"temperature":0.7}'

wait_ready() { # $1 = port
  for i in $(seq 1 150); do
    curl -s --max-time 3 "http://127.0.0.1:$1/v1/models" 2>/dev/null | grep -q '"data":\[{"id"' && sleep 10 && return 0
    sleep 5
  done
  return 1
}

measure() { # $1 = label
  curl -s --max-time 240 http://127.0.0.1:8092/v1/chat/completions \
    -H "Content-Type: application/json" -d "$ESSAY" 2>/dev/null | python3 -c "
import json,sys
t = json.load(sys.stdin).get('timings', {})
acc = ''
if t.get('draft_n'):
    acc = f\" | acceptance: {round(100*t['draft_n_accepted']/t['draft_n'])}%\"
print(f\"  $1: {t.get('predicted_per_second',0):.1f} t/s decode | {t.get('prompt_per_second',0):.1f} t/s prefill | {t.get('predicted_n')} tokens{acc}\")
"
}

echo "=== Qwen3.8-27B iMatrix-NVFP4-MTP on Metal (base M5) ===" | tee $OUT
date | tee -a $OUT

# --- config 1: baseline, no MTP, no vision ---
echo "[1/3] baseline (no MTP)" | tee -a $OUT
pkill -f "llama-server.*8092" 2>/dev/null; sleep 3
$BIN --model "$MODEL" --host 127.0.0.1 --port 8092 --ctx-size 32768 -ngl 999 --jinja \
  --cache-type-k q8_0 --cache-type-v q8_0 >> $LOG 2>&1 &
wait_ready 8092 && measure "baseline" | tee -a $OUT || echo "  baseline FAILED to load" | tee -a $OUT
free -m 2>/dev/null | grep Mem | awk '{print "  memory: "$3"MB used"}' | tee -a $OUT || memory_pressure 2>/dev/null | grep "free percentage" | tee -a $OUT

# --- config 2: MTP depth 8 ---
echo "[2/3] MTP draft-mtp depth 8" | tee -a $OUT
pkill -f "llama-server.*8092" 2>/dev/null; sleep 3
$BIN --model "$MODEL" --host 127.0.0.1 --port 8092 --ctx-size 32768 -ngl 999 --jinja \
  --cache-type-k q8_0 --cache-type-v q8_0 \
  --spec-type draft-mtp --spec-draft-n-max 8 --spec-draft-type-k q8_0 --spec-draft-type-v q8_0 >> $LOG 2>&1 &
wait_ready 8092 && measure "mtp-d8" | tee -a $OUT || echo "  mtp FAILED to load" | tee -a $OUT

# --- config 3: vision smoke ---
echo "[3/3] vision smoke (mmproj)" | tee -a $OUT
pkill -f "llama-server.*8092" 2>/dev/null; sleep 3
$BIN --model "$MODEL" --mmproj "$MMPROJ" --host 127.0.0.1 --port 8092 --ctx-size 32768 -ngl 999 --jinja \
  --cache-type-k q8_0 --cache-type-v q8_0 >> $LOG 2>&1 &
wait_ready 8092 && python3 - << 'EOF' | tee -a ~/projects/free-model-bench/bench-wave2-results.txt
import base64, json, urllib.request, time
with open('/Users/colerehbein/.hermes/cache/scratch/bns-page-220.png','rb') as f:
    b64 = base64.b64encode(f.read()).decode()
payload = {"messages":[{"role":"user","content":[
    {"type":"image_url","image_url":{"url":f"data:image/png;base64,{b64}"}},
    {"type":"text","text":"What chapter is this page? Quote the Chinese header."}]}],
    "max_tokens":200,"temperature":0}
req = urllib.request.Request("http://127.0.0.1:8092/v1/chat/completions",
    data=json.dumps(payload).encode(), headers={"Content-Type":"application/json"})
t0=time.time()
try:
    with urllib.request.urlopen(req, timeout=300) as r:
        d = json.loads(r.read())
    print("  vision:", d["choices"][0]["message"]["content"][:150].replace("\n"," "))
    print(f"  vision time: {time.time()-t0:.0f}s")
except Exception as e:
    print("  vision FAILED:", str(e)[:100])
EOF
pkill -f "llama-server.*8092" 2>/dev/null
echo "=== WAVE2 DONE ===" | tee -a $OUT
