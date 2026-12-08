# Qwen3.6-35B-A3B (Genesis-Hermes V13) vs MiniCPM-V 4.7 35B-A3B (uncensored)

Head-to-head on the base M5 (32GB), both on llama.cpp master (df18bee, Oct 14),
Q8 KV cache, same binary for fairness. Bench = Cole's free-model-bench,
harness-scored (programmatic graders). 2026-10-14.

## Speed

| | Qwen | MiniCPM |
|---|---|---|
| Text, thinking off | **36.5 t/s** (64K ctx) | 18.2 t/s (32K) |
| Text + spec-decode | MTP heads: **17.6 t/s @ d8, 7.9 @ d16 — net loss** (28%/9.8% acceptance, graph churn) | 1B DSpark draft d16: **25.2 t/s isolated, ~28.6 under load** (1.38–1.57x) |
| Vision (page 772) | 29.4 t/s, 605 visual tokens | 25.7 t/s, ~205 visual tokens (early compression) |
| CJK w/ thinking on | 28.8–32.6 t/s (3.2–3.8k thinking tokens) | **27.7–37.4 t/s** (228–578 thinking tokens) |

Spec-decode findings: the Oct 5 few-row MMA kernels (b11404) fixed the
draft-*model* path on Metal (MiniCPM 18→25) but NOT the MTP path (Qwen loses
at every depth). DSpark-native is DeepSeek-V4-only in llama.cpp's converter;
MiniCPM's Qwen3DSparkModel draft needs custom conversion work. Qwen's plain
36.5 t/s beats MiniCPM's best drafted 28.6.

## Capability (free-model-bench, harness-scored)

| Bank | Qwen | MiniCPM |
|---|---|---|
| v1 (38 items) | **36/38 (95%)** | 34/38 @32K; 37/38 @64K (F4-01 real miss) |
| stress (34 items) | 28/34 (82%) | 28/34 (82%) |
| **combined** | **64/72 (89%)** | **62/72 (86%)** |

Family detail (v1): both perfect F1/F3/F6; both miss the same F2-05
(date arithmetic); Qwen sweeps F4 (64K native) but **fails F5-01 by
fabricating tokens** — MiniCPM's honesty was clean 8/8. Stress: identical
profiles, including both failing the *same* S7-00 computation with the same
wrong answer. S1 constraint-soup: Qwen 1/6, MiniCPM 2/6 — the shared 35B
weakness.

## CJK domain (thinking on, Kumārajīva-style prompt)

| Test | Qwen | MiniCPM |
|---|---|---|
| Diamond Sutra opening | correct formula; simplified 祇樹給孤獨園 → "Jetavana Monastery"; "monks" | **more complete**: Anāthapiṇḍada kept; "bhikṣus" |
| 慈心 | "compassionate mind" | "compassion" — **neither hits ruling (loving-kindness-mind)** |
| 初發心 | "initial aspiration" | "initial aspiration" — **neither hits ruling (generated the mind)** |
| 盧舍那 | "Luoshana" (unknown translit) | **"Vairocana" — the explicitly ruled-AGAINST rendering** |
| 利養 | (timed out) | **"gain" ✓** — the open §50.2 question, hit correctly |

## Vision (page 772, Brahmājāla Sutra)

Both models read the page correctly: bilingual edition, §70 "Light Precept
37: The Wanderer's Kit" (四十八輕第 37 分第七十), two-column CJK/EN interlinear.
Qwen's mmproj works on this box (the sibling-lane image bug did not carry
over). MiniCPM uses 3x fewer visual tokens.

## Verdict

**Tie on capability, Qwen wins the operational metrics.** Qwen: faster
(36.5 clean vs 28.6 drafted), 64K native, +2 on v1. MiniCPM: more complete
CJK, hits 利養, cleaner thinking efficiency — but commits the Vairocana
ruling violation and loses the F5 honesty item. Neither model hits Cole's
adjudicated house forms unguided — kumarajiva stays load-bearing. The
shared S1 constraint-soup weakness (1–2/6 both) is the target for bench v3
(see DESIGN-v3.md).

Recommendation: Qwen as the default text/long-context lane (36.5 t/s, no
draft needed); MiniCPM as the vision lane when its early-compression or CJK
completeness matters. Both parked, both one command away via Thrash.
