---
name: variation
description: Generate candidate statements by analogy and variation of known theorems — change the dimension, the number, the constraint, the space or the quantifier, dualize, remove a hypothesis, strengthen the conclusion, transfer an argument that just worked to other open problems. Each candidate is then tested by conjecture-forge and checked by novelty-check. Use when asked "what else could be true?", "generalize this", "what is the 3D version?", "find new statements", "variants of this theorem", or right after a proof succeeds.
---

# Variation

New theorems often come from moving a known one by a single step. Start from a seed: a theorem
from a paper, or the result Certus just obtained.

## Moves

| Move | Example |
|---|---|
| Dimension | a planar statement → its 3D analogue (lines in the plane → planes in space) |
| Number | the threshold where the statement changes (true up to k, false at k + 1) — what happens at k + 2, or with a second parameter added? |
| Constraint | remove a hypothesis (general position → arbitrary; convex → non-convex; "exactly one" → "at least one") or add one |
| Space | ℤ → ℝ, grid → torus, graphs → hypergraphs, R³ → other manifolds |
| Conclusion | existence → count, bound → exact value, "for some n" → "for infinitely many n" |
| Duality | faces ↔ vertices, packing ↔ covering, graph ↔ complement |
| Transfer | the argument that just worked: which other open problems does it settle? (in 2026 one Erdős proof extended to two more problems this way) |

Also follow the citation graph of the seed (OpenAlex or Semantic Scholar, forward and backward):
note how each theorem was derived from an earlier one (hypothesis changed, conclusion strengthened,
scope extended) and apply the same step once more.

## Filter

For each variant: is it trivially true, trivially false, or known? Compute small cases and hunt
counterexamples with [conjecture-forge](../conjecture-forge/SKILL.md), then run
[novelty-check](../novelty-check/SKILL.md). Variants generated this way are more ambitious and less
often true: expect most to die, and log them in `FAILED.md`.
