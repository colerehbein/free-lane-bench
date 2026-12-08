# NEW-MODEL RECON — 60-DAY SWEEP (2026-10-15)

Window: models created ≥ 2026-08-14, filter = must fit a base M5 (32GB unified).
Method: HF API sweeps across every pipeline (text-generation,
image-text-to-text, text-to-image, image-to-image, text-to-video,
image-to-video, text-to-audio, feature-extraction, audio-to-text,
audio-text-to-text) sorted by createdAt + downloads, model-card reads
for identity/license/arch, LocalLLaMA community threads for verdicts,
plus the wave-2b/2d/voice research from earlier in the week.

Result: 120 text/VLM/embedding models with traction, 47 audio/image/video
models with traction, 9 identified in detail. Already-benched models from
this window (GLM-OCR, Qwen3.8-4B, Wald-4B, Step-Audio-EditX,
Qwen-Image-2.1) are excluded from the candidate list — see tie-out.

---

## 1. The big local story: Ornith-1.5 (MIT, 2026-08-19)

The first model family in months that's a genuine challenger to the
Qwen3.6-35B daily driver.

- **Sizes**: 9B (dense) / 35B-A3B (MoE, ~3B active) / 397B-A3B
- **License**: MIT — the whole family
- **Lineage**: self-improving foundation model ("Ornith-1.0 was built on
  Qwen3.5 and Gemma4 with continued pretraining, mid-training,
  post-training"; 1.5 extends the loop to jointly optimizing task
  generation, scaffolds, and rollouts)
- **Traction**: 5.0M dl (9B GGUF), 3.7M dl (35B-A3B GGUF) in 8 weeks
- **Community verdict** (LocalLLaMA, M3 Ultra bench): "actually pretty
  good"; **4.6× faster than Qwen3.8-27B** on the same hardware; "solid
  improvements in agentic workflows, much better autonomy and context
  retention"; "I prefer the voice to Qwen 3.6"
- **Spec-decode**: Tiel-Coder-35B-A3B-GGUF-MTP (coding finetune + MTP
  speculative decoding built in, 1.8M dl) and Ornith-1.5-35B-A3B-NVFP4
- **Footprint**: 35B-A3B Q4 ≈ 18-20GB — same class as the current daily
  driver; 9B Q4 ≈ 5-6GB

VERDICT: **the one to test first.** MIT + MoE speed + community
enthusiasm + same-size Q4 footprint. If it holds up on Cole's bench
battery (v1/stress/F4), it's the first real upgrade path in two months.

## 2. Other LLMs

| Model | Date | Size | License | Fits? | Note |
|---|---|---|---|---|---|
| Ornith-1.5-35B-A3B | 08-19 | 35B-A3B | MIT | YES (Q4) | The pick — see §1 |
| GLM-5.3-Flash | 08-25 | 320B-A18B | MIT | NO | Natively multimodal, "approaching Opus 4.8 on coding" — cloud only |
| MiniCPM5-2B | 09-06 | 2B | Apache | YES | Edge successor: long-context, tool-calling, en/zh, DSpark companion (09-06). Replaces the aging MiniCPM lane |
| Qwen3.8-Flash-Next | 08-24 | VLM (Qwen4Exp) | community-1.0 | YES | Official Qwen Flash-Next, vision; 2.2M dl; untested locally |
| Qwen3.8-35B-A3B-Distill | 09-16 | 35B-A3B | ? | YES | Distilled variant of the current family; unclear what it distills |
| JEV-27B-VL | 09-30 | 27B VLM | Apache | YES (Q4) | **Vision-Jev**: typed decisions + vision (system-one/two, 1.57M dl). Interesting for the vision-routing stack |
| Ornith-1.5-9B | 08-19 | 9B | MIT | YES | 5M dl; potential 4B-class replacement |

## 3. Vision / OCR

Nothing new dethrones GLM-OCR (wave 2d). LightOnOCR-3-1B-Q4_K_M did run
locally but is 8x slower and dropped words (frustration→frustratio).

- **WeMM-Embedding-2B** (tencent, 08-25, Apache): multimodal embedding on
  a Qwen3.5-2B base — the second new embedder this window
  (see §5 for why the embeddinggemma-2 attempt matters)

## 4. Speech

- **STT**: nothing new with traction in 60 days — Parakeet TDT 0.6B
  stands (3.2% WER, 4x faster than whisper)
- **TTS**: nothing new dethrones kokoro (your ear, 10-15). Step-Audio-
  EditX now live-benched (61.7s/RTF 4.9x — cloning tool only).
  Breeze-TTS-2 leads the arena at 1,215 Elo but is research-only
  (non-commercial). Qwen3-TTS / VoxCPM2 / Magpie remain unbenched
- **omniASR-LLM-300M** (08-31): 300M ASR — too small to matter against
  Parakeet

## 5. Embeddings (open question from this week)

- **embeddinggemma-2** (google, 09-14, 135K dl + official GGUF 38K):
  still blocked by the transformers 5.15.1 pin (arch too new). The
  import crash this week was in the hindsight admin importer, NOT
  transformers — **the e5-small path works; embeddinggemma-2 might too
  now that we know the failure was the importer**. Revisit candidate.
- **WeMM-Embedding-2B**: newer, Apache, multimodal

## 6. Music / audio gen — the genuinely new modality

Cole has never run music generation locally. Three arrivals in 6 weeks:

- **ACE-Step1.5-sft-MLX-8bit** (09-26): MLX-native — runs directly on
  the M5 with zero conversion. First thing to try for music gen.
- **YuE2** (m-a-p, 09-09): YuE2-3B + Vae decoder, 48kHz stereo song
  generation with lyrics, full-song decoding. **CC-BY-NC — non-commercial
  only.** Cole doesn't sell music, so fine for personal use.
- **MOSS-Music-8B-Instruct-GGUF** (08-16, 761K dl): music LLM
  (lm + codec GGUFs). Inferior positioning to YuE2/ACE-Step.

Also: **MERT-v2-FullSong** + **SheetSage2** (09-09/09-13) — music
understanding (tagging/structure), not generation.

VERDICT: ACE-Step1.5-MLX is the runnable pick (MLX-native, no license
issue). YuE2 is the quality pick if a non-commercial license is fine.

## 7. Image gen / edit

- **Qwen-Image-Edit-2511-mflux** (10-10, Q4/Q8 MLX quants): Qwen image
  *editing* in the mflux MLX stack. ComfyUI already handles Qwen-Image
  (we benched 2.1-Turbo-Uncensored as the fastest with best prompt
  adherence) — this is an MLX-native alternative, not a new capability.
- Qwen-Image-2.1-Turbo-Uncensored-AD (wave 2b) remains the image pick
- FLUX.1-dev-Kontext-mflux-q4 (10-10): another editing option

## 8. Video gen — the uncensored find

New modality for the box. Two viable options:

- **Wan2.2-TI2V-5B-Turbo-GGUF** (10-05): 5B, Q2/Q3 ≈ 2-4GB. "Turbo" =
  few-step fast generation. **Fits easily, first thing to try.**
- **LTX-2.5-uncensored-v1.1** (10-07, FP8 + Q4_K_M GGUF): 22B distilled,
  Q4 ≈ 13-14GB — fits at aggressive quant with ComfyUI's GGUF loader.
  **Uncensored** (Artemio567), which is exactly Cole's preference
  pattern. Quality play if the footprint holds.
- MiniMax-H3 (NVFP4 consumer quants, 09-30+): too new, too heavy
  (23K-dl VAE + distills suggest big metal requirements)

VERDICT: Wan2.2-5B-Turbo at Q3 first (~3GB, new modality for ~nothing);
LTX-2.5-uncensored Q4 if video quality is wanted and it fits.

## 9. Shortlist for Cole's box

TEST (in order):
1. **Ornith-1.5-35B-A3B Q4** (~20GB) — daily-driver challenger, MIT
2. **Wan2.2-TI2V-5B-Turbo Q3** (~3GB) — first local video gen
3. **ACE-Step1.5-sft-MLX-8bit** — music gen, MLX-native
4. **MiniCPM5-2B** — edge lane successor, Apache
5. **JEV-27B-VL** — vision decisions (wiring question: does it fit the
   existing vision proxy architecture?)

WATCH:
- embeddinggemma-2 — the importer crash was the real blocker, not the
  arch pin; worth one retry with the e5-small lesson learned
- LTX-2.5-uncensored Q4 — video if Wan-5B proves the modality
- Ornith-1.5-9B — if the 35B disappoints, a 5-6GB fallback

SKIP (for this box):
- GLM-5.3-Flash (320B — cloud only)
- Ornith-1.5-397B (absurd)
- MiniMax-H3 video (too heavy)
- MOSS-Music-8B (YuE2/ACE-Step are better)
- Breeze-TTS-2 (research-only license, and kokoro won your ear anyway)

## 10. Tie-out: models from this window already benched

- GLM-OCR (vision, wave 2d) — installed on :8096
- Qwen3.8-4B-uncensored (extraction, wave 2d) — installed on :8094
- Wald-4B (decisions, wave 2d) — wired into jev.py local-first
- Step-Audio-EditX (voice bench) — cloning tool, documented
- Qwen-Image-2.1-Turbo-Uncensored (wave 2b) — image pick
- Parakeet TDT (STT) — engine pick

## 11. Disk math

Ornith-1.5-35B-A3B Q4 (~20GB) + Wan2.2-5B Q3 (~3GB) + ACE-Step MLX
(~5GB) + MiniCPM5-2B Q4 (~1.5GB) = ~30GB. Box has 119GB free — no
conflict. Video gen needs ComfyUI's GGUF nodes (already present for the
Qwen-Image bench).
