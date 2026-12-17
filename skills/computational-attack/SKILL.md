---
name: computational-attack
description: Computation in the service of a proof — explore small cases, test lemmas, hunt counterexamples, settle the finitely many cases a proof reduces to, or compute a new value or record. Fix the exact definition against the source's data, reproduce known values first, choose a search method (SAT on a combinatorial structure, canonical augmentation, plantri/Redelmeier enumeration, sampling by combinatorial type, guided descent, numerical optimization then exact identification), track coverage, and hand every finite result to certification. Use from conjecture-forge or proof-attack when a computation is needed, or when a researcher wants to compute a new value, beat a record or find a new object.
---

# Computational attack

In Certus, computation **explores and certifies**; the target is a general argument. Use this skill
for: small cases feeding [conjecture-forge](../conjecture-forge/SKILL.md); lemma tests and
counterexample hunts inside [proof-attack](../proof-attack/SKILL.md); the finite case analysis a
proof reduces to (e.g. a list of map types, a few dozen local cases), which is then certified; and standalone
values or records when that is the goal.

Read the output for a proof, not only for an answer: a SAT instance solved in 0.3 s with a tiny
certificate suggests a short human argument; a property that survives when constraints are dropped
says which hypothesis is irrelevant.

The pattern below produced new values, records and objects (u(22) = 60, a(9) = 20 for Erdős 104,
Mrs Perkins order 20, Δ(9) and Δ(11) records, face-neighbourly polyhedra with 12 faces, Heesch
numbers 4 and 5 for polyforms) — and avoided false claims.

## 1. Pin the definition on the source's data

- Write the definition as code, then check it on the examples given by the source (their objects,
  their counts). A height map, a convention on mirror images, "at least" vs "exactly", rigid faces vs
  fixed edge lengths: each changes the answer.
- Write a model note: what the program decides, under which hypotheses. Any reduction that is not
  lossless (symmetry imposed, general position, bounded coefficients) is a subfamily and must appear
  in every claim.

## 2. Reproduce before pushing

Exploration scripts included: a script that suggests a pattern is validated on known cases like a
production search (a too-strict manifold test once produced a false "pattern"). Copy every script
into the repository as you go, with its command and output.

Recompute every known value up to the frontier (e.g. u(n) for n ≤ 21; the 980 types for Δ(5); Wynn's
counts up to order 18). A method that does not reproduce the known values is wrong, however fast. Keep
these runs as positive controls.

## 3. Choose the search method

| Situation | Method |
|---|---|
| Finite combinatorial structure with local constraints | SAT/MaxSAT (CaDiCaL), lazy cuts for global constraints (connectivity, holes) |
| All graphs/maps/polyforms of a size up to isomorphism | canonical augmentation, plantri, nauty/geng, Redelmeier for polyominoes; prune with forbidden subgraphs as early as possible |
| Geometry depends only on a combinatorial type | sample realizations, keep one per canonical key (GPU if the key is integer arithmetic), solve per type |
| Near-solutions exist | guided descent: deform generators while the defect count does not increase; then exhaust the neighbourhood of the best near-solution |
| Continuous optimum (records) | numerical optimization per combinatorial type → high-precision polishing → identify the minimal polynomial (PSLQ/LLL) → exact verification |
| Someone else's code exists | adapt it (keep its license and commit), validate on its own test cases first |

Estimate the cost with a short probe (objects per second × growth per size) before renting machines.

## 4. Run and track coverage

- Split the search into layers or tasks with an explicit coverage file (which layers are done, by
  which machine, with which code version). A result is final only when every layer is done.
- Never count timeouts, crashes or lost outputs as "nothing found"; re-queue them by name.
- Bring results back from servers immediately; servers get wiped.

## 5. Classify the outcome and certify

| Outcome | Claim | Next |
|---|---|---|
| Pattern in small cases | conjecture, with the domain tested | [conjecture-forge](../conjecture-forge/SKILL.md): extrapolation test, counterexample hunt |
| Lemma survives tests | "no counterexample among …" (evidence, not proof) | hand proof in [proof-attack](../proof-attack/SKILL.md) |
| Counterexample | the lemma or conjecture is false | exact data + checker; log in `FAILED.md` |
| Finite case analysis of a proof | "each of the k cases is settled" | certificate per case + coverage lemma; Lean if announced ([lean-bridge](../lean-bridge/SKILL.md)) |
| New object / record | "there exists…", "Δ(n) ≤ …" | exact data + two independent checkers ([exact-certificate](../exact-certificate/SKILL.md)) |
| New exact value | lower bound (object) + upper bound (exhaustive impossibility) | [sat-certificate](../sat-certificate/SKILL.md) or search-tree certificate; then ask *why* |
| Nothing up to size n | "no example with ≤ n cells" (negative, bounded) | coverage file + certificate; say "up to n" everywhere |
| Failure | — | `FAILED.md`: what was tried and why it failed |

Then [claim-card](../claim-card/SKILL.md), [novelty-check](../novelty-check/SKILL.md) and the
[certus](../certus/SKILL.md) pipeline before announcing anything. Publish code and data with the
claim card as README.
