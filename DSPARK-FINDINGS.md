# DSpark Draft Investigation — MiniCPM-V 4.7 on llama.cpp/Metal

Findings from 2026-10-14. Question: MiniCPM-V 4.7 ships a DSpark
speculative-sampling draft (`openbmb/MiniCPM-V-4.7-1B-DSpark`). Can we use it
to accelerate the 35B-A3B on the base M5 via llama.cpp?

**Short answer: the conversion works, the runtime integration doesn't (yet).
The classic draft-model path (plain 1B GGUF, 1.38x) remains the working
spec-decode on this hardware.**

## 1. Anatomy — how a DSpark draft works

The draft (`Qwen3DSparkModel`, 62 tensors, 427MB BF16, 213M params):

```
target hidden states @ layers [3,7,11,15,19]   (5 × 1024 = 5120 dims)
        │
        ▼  fc.weight [1024, 5120]              ← the hook projector
   ┌─────────────┐
   │ 5 draft     │  layers.0-4: Qwen3-style GQA transformer
   │ layers      │  (hidden 1024, 8 q-heads / 2 kv-heads, head_dim 256)
   └─────────────┘
        │
        ├──► markov_head.markov_w1/w2 [248094, 256]   ← rank-256 Markov head
        │                                              over the full vocab
        └──► confidence_head.proj [1, 1280]           ← confidence gating
        │
        ▼
   up to 15 drafted tokens per forward pass (block_size)
```

Key properties: the draft reads the *target's internal hidden states*, not
just tokens — that's the fundamental difference from classic draft-model
spec-decode. It drafts 15 tokens per pass. The Markov head is a
prev-token-embedding + bias projection (rank 256) over the target's full
248,094-token vocab.

## 2. Conversion — works out of the box

llama.cpp master already supports this: `conversion/qwen.py` registers
`Qwen3DSparkModel` (alongside `DSparkDraftModel`, `DSparkSpeculator`,
`Lfm2DSparkDraftModel`, `LingDSparkModel`) under the `DSparkModel` class,
arch `DFLASH`. Tensor names map 1:1 with MiniCPM's:

| MiniCPM tensor | GGUF (MODEL_TENSOR) |
|---|---|
| `markov_head.markov_w1.weight` | DSPARK_MARKOV_W1 |
| `markov_head.markov_w2.weight` | DSPARK_MARKOV_W2 |
| `confidence_head.proj.weight` | DSPARK_CONF_PROJ |
| `fc.weight` | FC (hook projector) |
| `hidden_norm.weight` | ENC_OUTPUT_NORM |
| `layers.N.*` | standard transformer tensors |

Reproducible procedure (torch lives in Hermes' venv on this box):

```bash
hf download openbmb/MiniCPM-V-4.7-1B-DSpark --local-dir <dir>
# the draft needs the TARGET's tokenizer + config (it shares the 1B's):
hf download openbmb/MiniCPM-V-4.7-1B tokenizer.json tokenizer_config.json config.json \
  --local-dir <target-tokenizer-dir>
cd ~/projects/llama.cpp
~/.hermes/hermes-agent/venv/bin/python convert_hf_to_gguf.py <draft-dir> \
  --target-model-dir <target-tokenizer-dir> \
  --outfile <draft-dir>/dspark-draft.gguf --outtype bf16
```

The converted GGUF carries: `dflash.block_size=15`, `target_layers=[4,8,12,
16,20]` (1-indexed), `has_confidence_head=true`, `mask_token_id=248076`,
`sample_from_anchor=true`.

## 3. The binding constraint — drafts are geometry-locked

Pairing the draft with the **35B** crashes the server:
`GGML_ASSERT(ggml_can_mul_mat)` inside `llama_model_dflash::graph` — the
`fc.weight [1024, 5120]` hook projector expects the 1B's hidden geometry
(5 layers × 1024). The 35B's hidden states are a different size, so the
projection can't consume them.

**This is not a bug — it's the design.** A DSpark draft accelerates the exact
model it was trained against. The vendor shipped a 1B draft (for the 1B),
not a 35B draft. No amount of conversion fixes a geometry mismatch; you'd
need a draft *trained* for the 35B.

## 4. Runtime diagnosis — acceptance is broken even on the correct target

Control test (draft + its trained 1B target, conversion proven correct by
clean load):

| Config | Acceptance | tok/s |
|---|---|---|
| 1B Q4_K_M + DSpark (anchor) | 6.85% | 36.4 |
| 1B Q4_K_M + DSpark (no-anchor) | 2.8% | 26.1 |
| 1B F16 + DSpark (anchor) | 4.8% | 28.3 |
| 1B Q4_K_M alone | — | 33.5 |

A draft trained for "exact pairing" should accept 70%+. Ruled out:

- **Conversion correctness** — the draft loads and runs on its matched target
  (the 35B crash is purely geometry, see §3)
- **`sample_from_anchor`** — the converter's heuristic (True) is correct;
  flipping it degrades acceptance further (2.8%)
- **Target quantization** — F16 (closest to the BF16 training state) is
  *worse* than Q4 (4.8% vs 6.85%), so quantized hook states aren't the cause

Remaining hypotheses (need C++-level work against OpenBMB's training code):
hook-state layer indexing in the graph, Markov-head prev-token embedding
semantics, or confidence-head gating not matching training. The DeepSeek-V4
DSpark path in llama.cpp is the tested one; the Qwen3DSpark handler exists
but is lightly exercised.

## 5. Verdict

- **35B + DSpark draft:** impossible (geometry lock) without a 35B-trained
  draft, which doesn't exist.
- **1B + DSpark draft:** mechanically works, acceptance broken in llama.cpp's
  runtime (3-7%) — a llama.cpp-integration debugging project, not a config
  problem.
- **What actually works on this box:** classic draft-model spec-decode —
  MiniCPM 35B + the plain 1B GGUF at depth 16 = **25.2 t/s vs 18.2 baseline
  (1.38x)**, ~28.6 t/s mean under bench load. Enabled by the Oct 5 few-row
  MMA kernels (b11404) which fixed the draft-*model* path on Metal; the MTP
  path (Qwen's native heads) stays a net loss at every depth (36.5 → 17.6 →
  7.9).

The DSpark artifacts (safetensors, converted GGUF, tokenizer dir) are on
disk under `~/.lmstudio/models/openbmb/` for whenever llama.cpp upstream
matures the integration.
