---
name: conjecture-forge
description: Turn small cases into a general statement worth proving — compute the object exactly for n = 1..N, look for the pattern (sequence fitting, guessing recurrences, PSLQ, OEIS, inequalities between invariants, structure of the solutions), state a general conjecture, test it on unseen sizes and hunt counterexamples BEFORE any proof attempt. Validates exploration scripts on known cases. Use when a researcher says "find the pattern", "what is the general statement?", "guess a formula", "is this true for all n?", "explore small cases", "generate conjectures", "look for a counterexample", or when a computation succeeded and the question becomes why.
---

# Conjecture forge

Pattern behind most 2025–2026 discoveries: **small cases → pattern → general statement → proof**.
(AlphaEvolve found good permutations for small n; humans recognized "dyadically well distributed"
permutations and proved the statement for all n = 2^m.) A statement deserves a proof attempt only
after it survived a serious counterexample hunt and a prior-art search.

## 1. Compute small cases exactly

- Exact arithmetic (integers, `Fraction`, algebraic numbers). Floats only as a filter that is proved
  conservative.
- **Validate every exploration script on known cases first**, exactly like a production search:
  recompute published values, the classical examples, one known positive and one known negative.
  Real failure: a manifold test that also required a particular face shape rejected valid surfaces;
  the "pattern" it suggested was an artifact.
- Copy scripts into the repository as you go, with the command and the output; scratch directories
  disappear and the final document must replay them.

## 2. Look at the data, not only the counts

Ask *why* before *how many*:

- **Fast solver, tiny certificate** (SAT in 0.3 s, a few hundred clauses) → a short human proof
  probably exists. Slow, huge certificates → the truth may be "accidental".
- **Drop constraints and recount.** If the property survives when a hypothesis is removed, the
  hypothesis is not the reason. Example from a real session: the question was about
  polyhedra with few faces. Enumerating *all* candidate configurations without the face constraint
  still found no counterexample, so the reason was topological, not about faces: the target became
  a stronger topological statement, proved by hand later, which also explained exactly where the
  threshold lies.
- **Structure of the solutions**: symmetry groups, which constraints are tight, which local
  configurations occur, what the extremal objects share.

## 3. Generate candidate statements (several generators, in parallel)

| Generator | Tools |
|---|---|
| Sequence fitting | OEIS and superseeker, guessing (gfun, `FindLinearRecurrence`, holonomic guessing), generating functions, PSLQ/LLL for constants |
| Inequalities between invariants | database of small objects (nauty/geng, plantri) × invariants, LP for tight bounds (TxGraffiti style); keep only bounds attained by an infinite family |
| Programmable rule | ask the model for a *program* that builds the object for every n, not a list of objects |
| Variation of a known theorem | [variation](../variation/SKILL.md) |
| Program evolution (optional) | OpenEvolve or ShinkaEvolve with an exact evaluator, for extremal constructions and counterexamples; every record is re-checked in exact arithmetic (tolerances of 10⁻⁷ have produced false records) |

## 4. Kill the candidates

- **Extrapolation test**: check the statement on sizes N+1..N+k that the generator never saw.
- **Counterexample hunt** on every candidate and every intended lemma: exhaustive on small sizes,
  then random, local search or evolution on larger ones; degenerate cases on purpose (parallel,
  concurrent, coplanar, symmetric).
- **Boundary cases**: n = 0, 1, the smallest objects. A corollary written too fast ("every
  X has ≥ k faces") was false for the smallest example.
- Data that "looks linear" is compatible with o(n): demand a structural reason.

## 5. Output: `CONJECTURES.md`

For each statement: exact formulation, data and domain tested (sizes, generic or degenerate),
scripts with commands, counterexample attempts and their results, the suspected reason, a
"surprise × plausibility" score, and a strong / weak version (see
[proof-attack](../proof-attack/SKILL.md)). Dead statements go to `FAILED.md` with their
counterexample. Survivors go to [novelty-check](../novelty-check/SKILL.md), then to proof-attack.
State already here which finite parts you intend to formalize in Lean.
