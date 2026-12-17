---
name: proof-compress
description: Shorten a correct but long proof — find the core argument, replace case analyses and computer enumerations by a structural lemma, strengthen the statement so that the induction or the reduction disappears, remove detours (perturbations, general position, re-proofs of standard facts), and produce a short version that a graduate student can read, with the long verified version kept as reference. Use after the proof has passed skeptical review and before writing up, or when asked to "shorten the proof", "simplify", "make it readable", "remove the computer part", "find a slicker argument", "write the short version", "proof for math.SE / for a note".
---

# Proof compression

A first correct proof is usually long: it follows the order of discovery, keeps every case the
attack met, and leans on computation where no idea was found yet. A short proof is easier to check,
to believe, to publish and to formalize. Compress only a proof that has **already passed**
[skeptical-review](../skeptical-review/SKILL.md): the long version is the reference that every short
version must imply.

## 1. Map the proof

Write `PROOF-MAP.md`: one line per lemma with its length, what it consumes, what consumes it, and its
status (hand / computer / Lean). Mark:
- **the core**: the one or two lemmas that carry the idea (the rest is set-up and bookkeeping);
- **the heavy parts**: case analyses, enumerations, perturbation and general-position reductions,
  re-proofs of standard facts;
- **dead weight**: lemmas proved but no longer used after later changes.

## 2. Compression moves (try in this order)

1. **Delete dead weight** and replace re-proved standard facts by a precise reference.
2. **Strengthen the statement.** A stronger or more symmetric statement often has a shorter proof
   (the induction hypothesis carries more; the case split disappears). Example: a statement about the
   faces of a polyhedron became shorter as a topological statement about the pieces cut out by
   their planes, which no longer cares about the shape of the faces.
3. **Make the core do more.** Can the key argument be run directly in the degenerate cases, so that
   the reduction to general position (perturbation, its local lemma, its computer check) disappears?
4. **Replace an enumeration by an invariant.** Look at the surviving cases of a computer enumeration:
   orbit counts, the quantity that rules each of them out, a common pattern. A few dozen objects in a handful of orbits
   usually hide a 1-line reason; a parity or counting invariant can replace a list.
5. **Change the language.** Topological ↔ combinatorial ↔ linear-algebraic (duality, Gale diagrams,
   Farkas). The right dictionary turns a case analysis into a one-line contradiction.
6. **Push details to an appendix**: keep in the main text only what a reader needs to believe the
   result; technical cases go to an appendix with the long proof.

## 3. How to run it

- Several agents in parallel, **one move each**, each with the target "same theorem, fewer pages, no
  new computer part", and the long proof as reference. Ask for the length and for the list of lemmas
  of the long version that the short one no longer needs.
- Every short version goes through [skeptical-review](../skeptical-review/SKILL.md) again: shortening
  is where gaps come back ("clearly", "by symmetry", "the other cases are similar").
- Check that the short version **implies** the long version's statement (same quantifiers, same
  generality); a short proof of a weaker statement is not a compression.
- Lean: a compressed lemma is a good formalization target; a lemma that leaves the main text but
  stays in the appendix keeps its Lean proof.

## 4. Output

- `PROOF-SHORT.md`: target 2–4 pages for the main argument, readable by a graduate student, with one
  worked example or figure for the key idea; appendix for the technical parts.
- Update [claim-card](../claim-card/SKILL.md): which claims changed status (e.g. "computer" →
  "hand").
- Record failed compressions in `FAILED.md` (what was tried, why it did not shorten).
- Keep the long version: it stays the reference for reviewers and for Lean.
