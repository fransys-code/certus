---
name: certus
description: Entry point for AI-assisted mathematical discovery — find a problem where a new proof is plausible, check nobody solved it, forge conjectures from small cases, attack them by proof with parallel angles, review skeptically until no gap is left, assemble, certify the finite parts (SAT/DRAT, exact certificates, Lean), re-check novelty and write up. Also the entry for "I found this by computation, I need a proof", "is my result proved?", "certify", "make this publishable", "find a new theorem", "prove this conjecture", "research session", or before writing up any claim that rests on a program or on an AI-written argument. Drives the other Certus skills in order and stops at the first step that fails.
---

# Certus: from small cases to a checked theorem

Goal: **new theorems and new proofs**. Computation explores (small cases, patterns,
counterexamples, lemma tests); it does not conclude by brute force. The deliverable is a general
argument, reviewed by a context-free skeptic agent, whose finite parts are certified and, where
announced, formalized in Lean.

## Pipeline

| # | Step | Skill | Output file | Stop if |
|---|---|---|---|---|
| 1 | Scout problems where a new proof is plausible | [problem-scout](../problem-scout/SKILL.md) | `CANDIDATES.md` | nothing survives step 2 → scout other sources |
| 2 | Prior art **upstream**, one skeptical checker per batch | [novelty-check](../novelty-check/SKILL.md) ("Before attacking") | `NOVELTY.md` | solved, claimed or crowded |
| 3 | Forge the statement: small cases → pattern → general statement, counterexample hunt | [conjecture-forge](../conjecture-forge/SKILL.md), [variation](../variation/SKILL.md) | `CONJECTURES.md` | the statement dies in the hunt (good: record it) |
| 4 | Attack by proof: plan first (what counts as a proof), then parallel angles, computation to test lemmas | [proof-attack](../proof-attack/SKILL.md) | `PLAN.md`, one written file per angle | obstruction lemma → back to step 1 |
| 4b | Lemma lookup: is a lemma of `PLAN.md` already published or in Mathlib? reuse it | [novelty-check](../novelty-check/SKILL.md) ("Lemma lookup") | "prior art" column of `PLAN.md` | — (unknown lemmas are proved) |
| 5 | Skeptical review by a context-free agent, loop until zero gap | [skeptical-review](../skeptical-review/SKILL.md) | `review-N.md` | — (repeat 4–5) |
| 6 | Assemble one final document, corrections included | [claim-card](../claim-card/SKILL.md) | `THEOREM.md` + `CLAIM.md` + `FAILED.md` | any claim without status |
| 6b | Compress: shorter proof, fewer computer parts, readable short version | [proof-compress](../proof-compress/SKILL.md) | `PROOF-SHORT.md` (+ review) | the short version does not imply the long one |
| 7 | Certify the finite parts | [sat-certificate](../sat-certificate/SKILL.md), [exact-certificate](../exact-certificate/SKILL.md), [lean-bridge](../lean-bridge/SKILL.md) | certificates, Lean files | a checker never seen failing |
| 8 | Prior art **again**, on the final statement and the proof idea | [novelty-check](../novelty-check/SKILL.md) | `NOVELTY.md` | known / concurrent |
| 9 | Write up: statement, strategy, paths not taken, status per claim | [claim-card](../claim-card/SKILL.md) | paper draft | — |

**Run every step, in order, without being asked.** A step is skipped only when its "Stop if"
fires, and the skip is written down. In particular 6b (compression) is **not optional**: as soon as
`THEOREM.md` exists, compress it (`PROOF-SHORT.md`), have the short version reviewed by a new
skeptic, and certify (step 7) the parts of the *short* proof. A session that ends with only the long
proof is not finished. Stop for the user only for their decisions: choice of problem (unless
delegated), contacting anyone, publishing, committing.

## Agents: who does what

Plan, proof and verification are done by **different** agents, defined in the plugin's
[agents/](../../agents/) folder. A reviewer never reviews its own work, and never sees the
conversation that produced what it reviews.

| Step | Agent (subagent type) | Role | Sees | Writes |
|---|---|---|---|---|
| 1 | scouts (one per source) | candidate problems | the source | `CANDIDATES.md` |
| 2, 8 | `certus:prior-art-checker` (one per batch of 3–4) | solved? claimed? crowded? people to ask (never contacted) | candidates only | `NOVELTY-<batch>.md` |
| 4 | `certus:planner` | targets, what counts as a complete proof, partial results that do not count, traps, angles | conjecture, data, `FAILED.md`, `NOVELTY.md` | `PLAN.md` |
| 4b | `certus:prior-art-checker` (one per 4–6 lemmas) | lemma already known? Mathlib, textbooks, papers, a theorem that implies the target | `PLAN.md` lemmas only | prior-art column of `PLAN.md` |
| 4 | `certus:prover-angle` (one per angle, parallel, own worktree) | one angle of proof | `PLAN.md`, statement, data, `FAILED.md` | `angle-<name>.md` |
| 5, 6b | `certus:skeptic` (a new one each round) | find the errors, recompute, check references, repairs | file paths only | `review-<n>/` |
| 5 | optional: CLI of another model family (`codex exec`, `gemini -p`) | second independent review, family recorded | file paths only | `review-<n>-xfamily/` |

The orchestrator (main conversation) forwards warnings between provers, routes gaps back to provers
and fixes to new skeptics, and takes every decision that belongs to the user.

At step 3, **announce what will be formalized in Lean** (which finite lemmas, which checkers) and
keep that promise; do not discover at the end that "where is the Lean code?" has no answer.

## Other entry: "I have a computational result, I need a proof"

1. [claim-card](../claim-card/SKILL.md): exact statement with all quantifiers, split into existence /
   impossibility / classification / bound. Most "proved by computer" errors are a program answering a
   slightly different question.
2. Certificate per part:

   | Part | Certificate | Skill |
   |---|---|---|
   | An object exists | the object in exact data, ≥ 2 independent exact checkers | exact-certificate |
   | No object (SAT search) | DRAT/LRAT per case + lemma check of every lazily added clause | sat-certificate |
   | No object (own program) | re-encode in SAT, or export a search tree checked leaf by leaf | exact-certificate |
   | LP/SDP bound | exact rational dual certificate | exact-certificate |
   | Inequality on a continuum | interval arithmetic on a box covering | exact-certificate |
   | Classification | existence certificates + impossibility with blocking clauses | both |

3. Coverage lemma (why the computed cases are all the cases), negative controls (every checker
   rejects planted errors), novelty-check, then write the proof. Lean if the trusted base is large.
4. Then ask the discovery question: **why** is it true? If the computation was fast and the
   certificates tiny, a short proof probably exists → go to step 3 of the pipeline with the computed
   cases as data.

## Rules (each one paid for in a real session)

- A scout's feasibility score and a scout's proof sketch are **hypotheses**. One "proof" had an
  inequality reversed; one "free" topic was abandoned after an hour on an obstruction lemma.
- Prior art first: on 19 candidates, about half were already solved or claimed, often outside arXiv.
- Exploration scripts are validated on known cases too: a too-strict manifold test once confused the
  shape of the faces with the topology of the surface.
- Copy scripts into the repository as you go; session scratch directories disappear.
- No corollary goes into the dossier without its own check (a "every X has ≥ k faces" written in
  passing was false for the smallest example).
- Never report UNSAT, "verified" or "none exists" for a family where any case timed out or was
  skipped. A symmetric search proves only symmetric statements.
- Say what is proved, by whom it was checked, and what was not done. "Checked locally" is not
  "verified"; "reviewed by an agent" is not "refereed".

Domain playbook: [polyhedral-surfaces](../polyhedral-surfaces/SKILL.md). Certification example:
[examples/face-neighbourly](../../examples/face-neighbourly/README.md).
