---
name: claim-card
description: Write the claim card of a mathematical result before certifying, assembling or announcing it — exact statement with quantifiers and hypotheses, decomposition into parts, a status per claim (proved by hand / computed and certified / Lean compiles / Lean faithful to the paper / cited / heuristic / conjecture), tool-backed statuses checked by tools/verify/verify_claims.py, where the proof came from and the level of AI autonomy, coverage, trusted base, reproduction commands, and the FAILED.md log of abandoned approaches. Use at the start of any certification, when assembling a final theorem document, when reviewing a "proved by computer" or AI-written result, or when a result is about to be posted, published or added to a paper.
---

# Claim card

One file per result, `CLAIM.md` next to the evidence, from [the template](../../templates/CLAIM.md),
plus `FAILED.md` from [its template](../../templates/FAILED.md). Fill them from the code, the data
and the proof files, not from memory: open the program and check what it really decides (position
hypotheses, symmetry imposed, "at least one" vs "exactly one", bounds, time limits).

## Fields

1. **Statement** — the theorem as it will appear in the paper. Every quantifier explicit. Boundary
   cases checked (n = 0, the smallest object): a corollary "every X has ≥ k faces" was false for the
   smallest example.
2. **Hypotheses actually used** — by the proof and by the computations. If a program assumes general
   position, a symmetry group, bounded coefficients…, the statement carries it or a lemma removes it.
3. **Claims and status** — one line per lemma or part, with exactly one status:

   | Status | Meaning | Who decides |
   |---|---|---|
   | `proved (hand)` | written proof, passed a fresh [skeptical-review](../skeptical-review/SKILL.md) round with zero gap | review log |
   | `computed (certified)` | finite computation with a certificate checked by an independent checker (DRAT, exact data + 2 checkers) | **tool**: `certus-check` block |
   | `computed (reproduced)` | two independent implementations agree; no certificate — say so | agent, block optional |
   | `Lean (compiles)` | `tools/verify/lean_check.py check` passes: builds, no `sorry`, standard axioms only, no `native_decide`/`implemented_by`/`extern`/`csimp`, Lean ≥ 4.35 ([lean-bridge](../lean-bridge/SKILL.md)) | **tool**: `certus-check` block running lean_check |
   | `Lean (faithful)` | `Lean (compiles)` **and** the Lean statement is the statement of the paper: frozen statement validated by a human, report `FIDELITY.md` of the [fidelity-auditor](../../agents/fidelity-auditor.md) agent (no access to the proof) with verdict `FAITHFUL` | **tool**: `certus-check` block running lean_check, with `fidelity: FIDELITY.md` |
   | `cited` | imported from the literature; reference read (otherwise `[TO CHECK]`) | agent |
   | `heuristic` | argument with known gaps, or numerical evidence | agent |
   | `conjecture` | tested on stated cases, no proof | agent |

   The result is only as strong as its weakest line. "Lean compiles" is not "the paper is
   formalized": a Lean file can prove a corollary or a weakened statement. The old status
   `Lean-verified` is read as `Lean (compiles)`.

   **Tool-backed statuses are not written by the agent alone.** For each of them add a
   `certus-check` block (format in [the template](../../templates/CLAIM.md)): `check:` a command
   that exits 0 only if the certificate verifies, `inputs:` every file the verdict depends on
   (statement, data, proof, checker). Then run

   ```sh
   python3 "${CLAUDE_PLUGIN_ROOT}/tools/verify/verify_claims.py" CLAIM.md
   ```

   It runs each check (timeout per block, a timeout is never a pass), records the SHA-256 of the
   inputs in `.certus/claims.lock`, and reports `OK`, `FAILED`, `TIMEOUT`, `MISSING_CHECK`,
   `MISSING_INPUT` or `STALE` (an input or the command changed since the last pass). For
   `Lean (faithful)` it also requires a `check:` running `lean_check.py` and a `fidelity:` report:
   it recomputes the report's verdict from its table and checks that the audited statement file
   still has the audited hash (`MISSING_FIDELITY`, `NOT_FAITHFUL` otherwise); the report and the
   statement file are hashed with the inputs. Exit code 0
   only if every tool-backed claim is `OK`. If a check fails, lower the status (e.g. to
   `computed (reproduced)` or `heuristic`) or fix the evidence; never keep the status and explain.
   Commit `.certus/claims.lock` with the evidence.

   **Stop hook.** When the working directory holds a `CLAIM.md` with the line `<!-- certus -->`
   (the template has it), the plugin's Stop hook runs `verify_claims.py --no-run` (it executes
   nothing from the card: structure and hashes only) and refuses once to end the turn if a
   tool-backed claim is not `OK`. Starting Claude Code with `CERTUS_SKIP_VERIFY=1` disables it.

   **Frozen statements.** Once a human has validated a Lean statement file (`Challenge.lean`,
   `Spec.lean`), `lean_check.py freeze FILE --by NAME` records its hash in `.certus/frozen-specs`;
   in the same Certus project a PreToolUse hook then refuses Edit/Write on it. Only the human
   unfreezes (procedure in [lean-bridge](../lean-bridge/SKILL.md) §2).
4. **Evidence per claim** — file, checker, result, date, who ran it (person, agent, model).
5. **Coverage** — why the computed cases are all the cases (lemma + external count + recomputation).
6. **Trusted base** — code shared by producer and checker, literature imported, external checkers
   (drat-trim, CGAL, Lean kernel, compiler if `native_decide`), floats anywhere?
7. **Provenance** — where the proof came from: which idea from which agent or angle, what the human
   did (choice of problem, reformulation, verification, generalization). Result of the
   unconscious-plagiarism check ([novelty-check](../novelty-check/SKILL.md)).
8. **AI autonomy** — one level: `human with tools` (computation only), `AI-assisted` (AI proposed
   lemmas, human proved/selected), `human-guided AI` (human chose and reformulated, AI found the key
   argument), `autonomous AI` (AI chose and proved, human checked). Plus novelty: `new`,
   `rediscovery`, `known`.
9. **Review** — rounds of skeptical review, reviewer models, gaps found and how closed; human
   referees (or "none yet").
10. **Reproduce** — commands and runtime, re-run before writing; `verify_claims.py` last, with its
    date and result in "Overall status".
11. **Open** — what is not covered, references marked `[TO CHECK]`, what is paper-only.

## FAILED.md

The log of every approach abandoned, conjecture killed or lemma found false: what was tried, why it
failed (counterexample, obstruction lemma, competing paper), date, file. It is read by every new
attack agent before starting, and gives the "paths not taken" section of the write-up — the part
readers value most in an AI-assisted result. Publish failure rates, not only successes.

## Common mismatches to look for

- The program allows several faces/components per object, the statement says one (or the reverse).
- Timeouts silently counted as "none".
- A floating-point filter before an exact step that can lose cases.
- "All types" established by sampling until the count stopped growing, without an external count.
- Canonical forms that identify objects the statement distinguishes (mirror images, relabellings).
- A lemma marked `proved` whose proof was only read by the agent that wrote it.
- A `certus-check` whose command cannot fail (`true`, a script that only prints), or whose
  `inputs:` omit the statement or the checker: STALE detection then misses the change that matters.
  Plant an error and watch the check fail once.
