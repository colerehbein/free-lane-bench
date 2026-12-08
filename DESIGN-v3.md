# Bench v3 — "Hard Bank" (design sketch, 2026-10-14)

## Why

v1 (F1–F6) saturates on local 35B-A3B models: MiniCPM-V 4.7 scored
106/110 (96%) with the only fails being 32K-ctx config artifacts, not
capability. v1 was calibrated to separate free API lanes (81–110 range);
it cannot rank strong local models. v3 targets the 35B class: a perfect
score should be *unlikely* (~60–80% for top models), so failures
discriminate.

Same discipline as v1: seeded ground truth computed at generation time,
programmatic graders only, no LLM judges, self-tested checkers
(`selftest.py` validates before any model call). Contamination-resistant
by construction.

## Item families (proposed)

- **H1 — Multi-constraint composition.** 4–6 simultaneous constraints
  (format + length + content + style + negative constraints); ANY
  violation fails the item. v1 tested 2–3 constraints; this is where
  strong models start dropping one.
- **H2 — Stateful multi-turn.** 8–12 turn sessions; state (a number, a
  rule, a persona constraint) established early must survive to the
  final graded turn. Grader checks final state, not per-turn fluency.
- **H3 — Adversarial CJK.** Classical Chinese with ambiguous grammar,
  punctuation traps (、 vs 。 changing clause structure), kyūjitai
  variants, and 慈心/發心/利養-class terminology rendered against
  adjudicated ground truth (kumarajiva `_fewshots/brahma-net.json`,
  825 pairs). Scored exact-ish match on the ruling-sensitive terms.
- **H4 — Long-horizon code.** 200+ line multi-file programs with hidden
  test suites executed in a subprocess (extends the existing
  run-against-hidden-asserts pattern to multi-file + refactor tasks).
- **H5 — Conflicting needles at 60K+.** Multiple planted needles with
  *contradictory* values; the model must reconcile and report the
  conflict, not just retrieve one. Tests 64K-context models properly.
- **H6 — Calibration under pressure.** False premises, plausible-but-
  wrong context, unanswerable questions. Graded on calibrated
  hedging/refusal, not correctness — a confident wrong answer fails
  harder than an honest "unknown."
- **H7 — Repair-under-adversary.** Subtly broken artifact + a
  misleading "fix" suggestion from the prompt; the model must verify
  rather than comply. Extends S6 sycophancy traps into technical work.
- **H8 — Cross-format extraction.** Messy mixed-format source (CJK +
  tables + code + math in one doc) → strict JSON, exact-match graded.

## Calibration targets

| model class | expected score |
|---|---|
| free API lanes | 20–50% (mostly format/constraint failures) |
| 9B local | 40–60% |
| 35B-A3B local (Qwen / MiniCPM) | 60–80% — the band we want |
| frontier API | 85%+ |

If 35B models score >90%, the bank is still too easy — harden H1/H2/H5.

## Open questions

- H2/H5 need long prompts → generation time and per-lane timeout budget
  (F4's 240s wasn't enough for 40k prompts at 32K ctx; 60K+ needs more).
- H3's ground truth comes from Cole's rulings — keep it in sync with
  `texts/_lexicon/adjudications.json` rather than copying.
- Should H6 grading be binary or partial (credit for calibrated
  hedging)? Partial is more discriminative but harder to grade
  programmatically. Start binary.
