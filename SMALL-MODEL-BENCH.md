# Small-Model Benchmark — the always-on slot (extraction + vision + local inference)

Date: 2026-10-14. Goal: replace/augment gemma-4-E2B (hindsight extractor model,
vision proxy target, local inference) with the best current small models.
Cole's directive: "let's fucking optimize this shit. document everything."

## Context

Current always-on footprint (post-unification):
- gemma-4-E2B-it-qat-UD-Q4_K_XL on :8095 — extraction + vision + local inference
- whisper (STT), kokoro (TTS) — architecturally required, separate
- 35B lanes (MiniCPM/Qwen) — on-demand only

gemma-4-E2B is old. This benchmark finds its replacement(s) using only
models released in the last 30 days (mid-Sep → mid-Oct 2026) plus
battle-tested incumbents for comparison.

## Candidates

### Vision / document OCR role

| Model | Released | Size | GGUF | Notes |
|---|---|---|---|---|
| gemma-4-E2B (incumbent) | old | 3.5GB Q4 | local | generalist VLM, current vision proxy target |
| GLM-OCR | battle-tested | ~1GB Q8 | ggml-org/GLM-OCR-GGUF | document specialist, CJK-first, llama.cpp-native, community consensus winner |
| LightOnOCR-3-1B | **Oct 7, 2026 (7d old)** | ~0.7GB Q4 | prithivMLmods/LightOnOCR-3-1B-GGUF | OCR-specialist v3, llama.cpp-supported family, brand new |

### Extraction / instruct role

| Model | Released | Size | GGUF | Notes |
|---|---|---|---|---|
| gemma-4-E2B (incumbent) | old | 3.5GB Q4 | local | current hindsight extractor model |
| Qwen3.8-4B-Distill-Heretic-Abliterated | Qwen3.8 gen | ~2.5GB Q4 | yachen4ever/...-GGUF | **uncensored** (Cole's requirement), distilled from new Qwen3.8-27B, 547K dl on base, same tokenizer family as the 35B |
| Wald-4B | Sep 27, 2026 | ~2.8GB Q4 | org2ai/Wald-4B-GGUF | DECISION model (typed decisions, calibrated probabilities, Jev-compatible) — competes for the decision/routing role, NOT extraction |

## Test plan

### Vision head-to-head (LightOnOCR-3 vs GLM-OCR vs gemma-E2B)
Test images (rendered 150dpi from Cole's actual book):
- `bns-page-220.png` — Diamond Sutra interlinear page (CJK stacked over English,
  small CJK type, diacritics, numbered headers 法界通化分第十九) — represents
  the real book layout
- `cjk-dense-003.png` — pure CJK commentary page (zhijie.pdf p.3) — dense-CJK stress

Metrics: CJK character accuracy, reading order, English interlinear fidelity,
terminology preservation (輕垢罪-style compounds), speed (tok/s), VRAM.

### Extraction head-to-head (Qwen3.8-4B vs gemma-E2B)
Input: real conversation chunk (hindsight-style fact extraction).
Metrics: fact accuracy, completeness, hallucination rate, structure quality,
speed, VRAM.

## Results

### Vision round (2026-10-14)

**LightOnOCR-3-1B — NOT RUNNABLE (vision).** All community GGUFs
(prithivMLmods, NANI-Nithin, Prathat) are text-only — the vision encoder
was dropped in conversion and no mmproj exists. The model is 7 days old;
llama.cpp's v3 vision arch support lags (our master build doesn't know
`lightonocr3`). Path exists via MLX (prithivMLmods ships MLX conversions)
but that's a runtime lift. Documented honestly: too new to bench today.

**GLM-OCR vs gemma-E2B** (results below; gemma queued on the extractor).

| Test | GLM-OCR | gemma-E2B |
|---|---|---|
| Interlinear (Diamond Sutra p.216) | 25.3s, 1433 chars — CJK+「」+EN+diacritics, reading order perfect | 3708s (queued behind extraction), 1370 chars — **wrong chapter number (第十七 vs 第十九)**, 於悉云何, dropped 千/不, no diacritics |
| Dense CJK (zhijie commentary) | 26.7s, 216 chars — 編輯說明 notes, 悉曇字, CBETA, accurate | 2339s, 212 chars — 悉曼墨, 羅馬字母, 佛集成, 星現, 營利用 — pervasive char errors |

**VISION VERDICT: GLM-OCR, decisively.** gemma-E2B's CJK OCR is
transcription-hostile (wrong chapter number, dropped/substituted hanzi,
no diacritics) and it ran ~140x slower because it queues behind live
extraction on the shared :8095 lane. GLM-OCR is accurate, fast, and
dedicated. gemma should never see a book page again.

### Extraction round (2026-10-14)

Qwen3.8-4B-uncensored vs gemma-E2B on a real session chunk
(hindsight-style fact extraction):

| Model | Facts | Time | Quality |
|---|---|---|---|
| **Qwen3.8-4B-uncensored** | **12** | 126.9s | clean JSON, context+tags, one fact per atomic item, zero hallucination, every fact traceable to source |
| gemma-E2B (incumbent) | 8 | 84.0s | **comprehension error**: fact #2 claims the Hermes runtime autoloads "LFM2.5-VL-3B, a whisper-server for STT, and kokoro for TTS" — those are SEPARATE services, a conflation not present in the source. Missed: oblit-lane state, presets backup, bench candidates, test images, swap/reboot lesson |

**EXTRACTION VERDICT: Qwen3.8-4B-uncensored.** More complete (12 vs 8
atomic facts), no conflation errors, better granularity, and it's the
uncensored build Cole required. gemma's fewer facts partly reflect its
run-on compression — it merged distinct services into one wrong fact.

## Verdict

**The new always-on stack:**

| Slot | Model | Size | Replaces |
|---|---|---|---|
| Vision / document OCR | **GLM-OCR-Q8_0** (+mmproj) | ~1.4GB | gemma-E2B's vision duty |
| Extraction + local inference | **Qwen3.8-4B-Distill-Heretic-Abliterated-Q4_K_M** | ~2.6GB | gemma-E2B's extraction duty |
| STT / TTS | whisper / kokoro | ~0.9GB | unchanged (architecturally required) |

gemma-E2B retires from the always-on slot — this also ENDS the
extraction/vision contention that made gemma's vision runs take 40-60
minutes (vision queued behind live extraction on the shared :8095 lane).

Wald-4B (Jev-compatible decision model) is NOT an extraction candidate —
it competes for the routing/decision role. Separate future test if Cole
wants to localize Jev's lane.

LightOnOCR-3-1B (7 days old) is too new for llama.cpp vision (no
vision-inclusive GGUF exists; MLX path available but deferred).

## Implementation notes

- Bench scripts: `vision_bench.py`, `extraction_bench.py` (re-runnable)
- Results: `vision-bench-results.json`, `extraction-bench-results.json`
- Lanes used: :8094 Qwen3.8, :8096 GLM-OCR, :8097 LightOnOCR, :8095 gemma
- Models live in `~/.lmstudio/models/small-bench/`

### Wired in 2026-10-14 (durable, launchd)

| Component | File | Change |
|---|---|---|
| Qwen3.8 lane | `com.cole.qwen38-lane.plist` | :8094, ctx 32768, `enable_thinking: false` |
| GLM-OCR lane | `com.cole.glm-ocr-lane.plist` | :8096 + mmproj, ctx 16384 |
| hindsight | `~/.hermes/hindsight/config.json` + `~/.hindsight/profiles/hermes.env` | → :8094 / Qwen3.8 (NOTE: the profile .env OVERRIDES config.json — the daemon reads .env first) |
| vision proxy | `vision_guardrail_proxy.py` LM_BASE | → :8096 |
| inbox-sorter | `inbox_sorter.py` | LM Studio :1234 → :8094 (was volatile) |
| gemma-E2B | `com.cole.hindsight-extractor` | RETIRED (booted out; plist still on disk, re-enable via bootstrap) |
| pg0 postgres | `~/.pg0/instances/hindsight-embed-hermes` | no pg0 CLI on PATH — start via `pg_ctl -D <data> -o "-p 5433" start`; daemon health = db connected |

Verified: retain → daemon → Qwen3.8 extraction → pg0 → recall, all green.
Vision through proxy (:8799) → GLM-OCR correct on 法界通化分第十九 in 5s.

## Wave 2: Wald-4B decision bench (2026-10-14/15)

Wald-4B v2 (Qwen3.5-4B finetune, decision model) served locally via
`wald-serve-native --llamacpp :8090 --tokenizer-dir` (bridge over
llama-server; needs jinja2 + the repo's temperature.json/serving.json
copied next to the tokenizer). Benched against cloud Jev
(typesafe/jev-1.13 via OpenRouter) on 6 real decision points:

| Case | WALD (local) | JEV (cloud) | Agree |
|---|---|---|---|
| skill-select: sutra translation | translation-publishing 0.40 | translation-publishing 0.88 | ✅ |
| skill-select: code review | github-code-review 0.60 | github-code-review 0.52 | ✅ |
| routing: CJK translation | **local-qwen-35b** 0.40 | cloud-kimi-k3 0.50 | ⚡ Wald matches the rewired local strategy |
| routing: quick classification | **local-qwen-35b** 0.43 | cloud-deepseek-flash 0.26 | ⚡ same |
| gate: glossary rewrite | destructive 0.69 | destructive 0.99 | ✅ |
| gate: read-only query | safe-auto 0.99 | safe-auto 1.0 | ✅ |

**VERDICT: Wald-4B replaces the cloud Jev lane for skill-select + gates.**
Same latency (~0.3-0.4s), free, local, private. 4/6 agreement; both
disagreements are Wald preferring local lanes (correct post-rewire).
Jev is more confident (0.88-1.0 vs 0.40-0.69) — matters only for
threshold escalation, tunable via Wald's confidence gate.

Setup: `~/projects/wald-4b` (clone of org2AI/wald-4b) + `.venv`
(uv, transformers+jinja2+pydantic) + `tokenizer/` (release files +
temperature.json + serving.json). Serve recipe in the RUNBOOK there.

## Wave 2b: Qwen3.8-27B NVFP4+MTP on Metal (2026-10-14/15) — DEAD END

Tested the tweet's ingredient list (NVFP4 W4A4 + MTP) with cdiamond's
`Qwen3.8-27B-iMatrix-NVFP4-MTP.gguf` (bench_wave2.sh, 3 configs:
baseline / MTP depth-8 / vision).

**RESULT: NVFP4 does not work on base M5.**
- Baseline prefill: **2.07-2.45 t/s** (cold Metal kernels) — the IQ4_XS
  35B does 24-42 t/s prefill; even the 4B lane is far faster
- MTP config: 1.47-2.37 t/s — slower still; prompts didn't finish in
  the measurement window (verify overhead on top of slow NVFP4)
- Vision (warm kernels): 8.83 t/s prefill — unusable

Mechanism: NVFP4 W4A4 needs CUDA-style tensor cores for the 4-bit
activation math. Base M5 has no tensor path — every forward pays
dequant-per-forward in software. The tweet's "compatible hardware"
caveat, empirically confirmed. The 367.9 t/s aggregate number is
RTX 3090 territory (~936 GB/s + tensor cores); nothing about it
transfers to a ~100 GB/s M5 without them.

MTP-on-Metal remains untested on a FAST quant (Q4_K_M) — but the 35B's
MTP heads already lost on Metal (28% acceptance + graph churn), so the
prior is poor. If ever tested: needs a non-NVFP4 Qwen3.8-27B-MTP GGUF.

**Files:** ~/.lmstudio/models/bench-wave2/ (27B NVFP4 16GB + mmproj —
deletable; Wald-4B 2.7GB — keep, it works).

## Wave 2c: Wald wired in (2026-10-15)

- `com.cole.wald-lane.plist` (KeepAlive) → `wald-lane.sh` (llama-server
  :8090 + wald-serve-native bridge :8093, one-pass mode)
- `jev.py` patched local-first: tries :8093, falls back to cloud Jev.
  Verified end-to-end (sutra translation → translation-publishing via 04701-c22).
- All Jev consumers (KEV, skill-select, routing) now route local-first.

## Wave 2d: Voice stack bench (2026-10-15)

**STT — whisper-small (current) vs Parakeet TDT 0.6B v3 (MLX), live on the M5:**

| Metric | whisper-small (current) | Parakeet TDT 0.6B v3 MLX |
|---|---|---|
| Clean synthetic WER (kokoro clip) | 0.0% | 2.5% (one slip: "Zhazen") |
| Natural sample (jo.wav) | "Nophonic" ✗, truncated mid-word | "Neuphonic" ✓, full text |
| Generation time | 3.3s | **0.8s (4x)** |
| Leaderboard WER | small < large-v3's 7.44 | **6.32 — best in class** (vs large-v3 7.44) |
| Languages | 99 (incl CJK) | 25 European only |
| Silence handling | hallucinates | emits nothing |
| Streaming | no (30s chunks) | native transducer |
| Mac path | brew whisper-server :8766 | MLX (mlx-community, 2.4GB) / MacParakeet app (GPL, diarization) |

Verdict: Parakeet is the better ENGINE (4x faster, better on real audio,
no hallucination) but European-only — whisper stays for CJK audio.
Practical split: Parakeet/MacParakeet for English dictation, whisper for CJK.

**TTS — kokoro 82M (current) vs Step Audio EditX 3B (research; MLX 8-bit
exists at appautomaton/step-audio-editx-8bit-mlx, not live-benched):**

| Metric | Kokoro 82M | Step Audio EditX 3B |
|---|---|---|
| Arena Elo | 1,060 | 1,102 |
| License | Apache 2.0 | Apache 2.0 (shippable) |
| Footprint | CPU, ~2GB | ~6-8GB (8-bit MLX ~4GB) |
| Voice cloning | no | yes (3s reference) |
| Emotion editing | no | 14+ emotions, token-space |
| Languages | English-centric fixed bank | en/zh/ja/ko |

Also on the board (not benched): Qwen3-TTS 0.6B (Apache, ~2-3GB,
unscored), VoxCPM2 (Apache, CPU via llama.cpp-omni, 30 languages),
Magpie 357M (NVIDIA license). Breeze TTS 2 leads at 1,215 but is
research-only (non-commercial).

**LIVE BENCH (2026-10-15, completed):** Step-Audio-EditX ran via
`appautomaton/mlx-speech` (pip install -e, Python 3.14 venv; weights at
~/.lmstudio/models/small-bench/step-audio-editx, local load; result attr
is `.waveform`). Cloned-voice generation of the same 12s passage kokoro
produced:

| Metric | Kokoro (af_heart) | Step-Audio-EditX (cloned jo.wav voice) |
|---|---|---|
| Gen time | 4.5s | 61.7s |
| RTF | 0.4x realtime | 4.9x slower-than-realtime |
| Audio | bench-kokoro-v2.wav | bench-step-audio.wav |

VERDICT: Kokoro stays for all interactive/agent speech (14x faster).
Step-Audio is the quality/cloning tool — voice clone + emotion editing
when latency doesn't matter. Both Apache 2.0, both local.

## Wave 2e: Qwen-Image-2.1 (2026-10-15)

`Qwen-Image-2.1-Turbo-Uncensored-AD-Q4_K.gguf` (AtomicChat, 4.9GB) downloaded
to `~/projects/ComfyUI/models/diffusion_models/` — needs ComfyUI-GGUF node
to load; first test gen pending.

## Model recon: Aug 14 → Oct 14 2026 (surfaced for Cole)

Notable with traction: LFM2.5-24B-A2B (2d old, 2B active — Liquid's
edge-native; Cole's ruling: Qwen MoE stays, coding isn't its strength),
Underdog-Saluki-27B (Apache, 311K dl in 6 days), Qwen3.8-Flash-Next
(2.2M dl, uncensored GGUF via orcarouter), embeddinggemma-2 (Google,
135K dl — hindsight's embed-side upgrade path from nomic),
nerkyor's Qwen3.8-27B-Q4LynnStyle-MTP (the untested MTP-fast-quant file).

## Wave 2f: embedding swap attempt (2026-10-15) — reverted

Goal: replace hindsight's English-only `BAAI/bge-small-en-v1.5` (384-dim)
with a multilingual embedder for CJK recall quality.

- `embeddinggemma-2` (Google, Sep 14, 135K dl): BLOCKED — arch
  `embedding_gemma2` is newer than the daemon's pinned transformers 5.15.1;
  v1 (300m) is gated behind Google auth.
- Fallback chosen: `intfloat/multilingual-e5-small` (384-dim, same
  dimension = no schema change, works with the pin). Loaded + verified
  in the daemon's archive python (13s, CJK encodes cleanly).
- Migration path: `hindsight-admin export-bank` (needs explicit
  HINDSIGHT_API_DATABASE_URL=postgresql://hindsight:hindsight@127.0.0.1:5433/hindsight
  + HINDSIGHT_API_LLM_API_KEY — the profile .env has neither; a backup
  WITHOUT them silently exports 0 facts) → env swap → `import-bank
  --archive ... --target-bank` (re-embeds on import).
- RESULT: import crashed natively at ~52% (hermes-ml: 4,866 of ~9,300
  units; segfault-style dump) and took pg0 postgres down with it.
  Recovered: daemon healthy, hermes bank intact (9,310 and growing).
- DECISION: reverted to bge-small-en-v1.5. Rationale: baseline CJK recall
  already WORKS via hindsight's hybrid retrieval (keyword + graph carry
  CJK even with the English-only embedder — verified before the swap);
  the multilingual upgrade was ranking quality, not a fix, and the
  import crash made it a stability risk. multilingual-e5-small stays
  cached; hermes-ml (4,866 units, all multilingual vectors) sits inert.
  Backup: ~/.hermes/backups/hindsight-bank-export-20261015.zip (5.1MB).
- Lesson: don't manually start pg0 postgres (pg_ctl) — the daemon's
  pg0 wrapper owns it and fails with "Instance already running".
