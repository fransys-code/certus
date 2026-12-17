---
name: exact-certificate
description: Certify computational claims that are not plain SAT — explicit constructions (exact data + independent checkers), exhaustive searches by custom programs (exported search trees, re-encoding), LP/SDP bounds (exact rational dual certificates), inequalities on continuous domains (interval arithmetic, box coverings), counts and classifications (canonical forms, orbit counting). Use for the existence and bound parts of a claim card, or when a custom search must become checkable.
---

# Exact certificates beyond SAT

The pattern is always the same: the search may be clever, fast, floating-point and unproved; the
certificate must be small, exact and checkable by a short independent program.

## Explicit object exists

- Store the object in exact form: integers, rationals, algebraic numbers with minimal polynomial
  and isolating interval. Never floats.
- Write at least two checkers that use different methods (e.g. polygon intersection face by face, and
  triangulation + triangle/triangle tests; or a library with an exact kernel such as CGAL Epeck).
- Positive controls: known objects of the same kind must pass. Negative controls: a corrupted copy and
  a known invalid object must fail.

## Exhaustive search by a custom program

Choose one:
1. **Re-encode in SAT** and use [sat-certificate](../sat-certificate/SKILL.md) — best when the
   constraints are local.
2. **Search tree certificate** — export every node with the reason it was closed (bound, symmetry,
   contradiction witness). A checker replays only the closing reasons, never the search heuristics.
   Symmetry-breaking steps need their own lemma (orbit representatives are complete).
3. **Double implementation** — two independent programs, different languages and algorithms, same
   output (counts per level, hashes of canonical forms). Weaker; say so in the trusted base.

## Non-existence by algebraic elimination (Gröbner bases)

"1 is in the ideal" proves that a polynomial system has no solution; it proves the *intended*
theorem only if the system is the intended one.

- **Positive control, at the same size**: run the same script on a structure known to be realisable
  (a known configuration, a sub-structure of one); it must *not* close. A pipeline that never once
  answered "not closed" on a realisable case of comparable size is not validated.
- **Scaling**: when coefficients are cleared to integers (multiply a form by the lcm `den` of its
  denominators), scale the right-hand side too (`(den·e)(den·e′) = den²`, not 1). A script that
  wrote 1 solved the wrong system for every equation with `den > 1`, and the error went unnoticed
  because the theorem happened to stay true; an independent formulation caught it.
- **Non-degeneracy depends on the field**: over ℝ with conjugate coordinates, `Δs ≠ 0` means
  "distinct points"; over ℂ² with independent coordinates (s, t), distinct means `(Δs, Δt) ≠ (0, 0)`:
  saturate by the ideal, not by one form. Re-derive every WLOG normalisation for the new field
  (isotropic directions cannot be rotated to (1, 0)).
- Independent formulations (other variables, Rabinowitsch trick, another engine when possible) for
  each verdict; record the engine, since a shared engine is a shared trusted base.

## Bounds from LP / SDP

- Solve in floating point, then round the dual solution to rationals and check feasibility and the
  bound in exact arithmetic. For SDP, round to a rational PSD matrix (e.g. exact LDLᵀ) and absorb the
  residual with an explicit margin.
- The certificate is the rational dual vector/matrix; the solver is not trusted.
- Stop iterating once improvements are below the rounding residual.

## Inequalities on continuous domains

- Cover the domain by boxes; on each box prove the inequality with interval arithmetic (directed
  rounding: mpmath `iv`, Arb/FLINT, MPFI) or exact algebraic evaluation.
- Tangencies and equality points need exact local arguments (Bernstein expansion, Taylor model with
  rigorous remainder, or a symbolic lemma).
- The certificate is the list of boxes + method per box; the checker recomputes each box.

## Counts and classifications

- Canonical form under the exact equivalence of the statement (check that mirror images, relabelling
  and reorientation are or are not identified, as the statement says).
- Completeness from an external count, or from orbit counting (Burnside) computed independently.
- Recompute every stored item's canonical key from its data and check pairwise distinctness.
