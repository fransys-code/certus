---
name: lean-bridge
description: Use Lean 4 + Mathlib in mathematical discovery — during the attack, to formalize finite lemmas as they appear (boolean checker + correctness theorem + decide, #print axioms), and at the end, to move a result into a Challenge/Solution pair. Procedure — statement first, validated by a human and frozen (hash in .certus/frozen-specs, edits refused by a hook) → proof → tools/verify/lean_check.py (build, sorry/axioms/native_decide/implemented_by, Lean ≥ 4.35, lake comparator when available, elaborated statement printed) → fidelity-auditor agent without access to the proof. Statuses `Lean (compiles)` and `Lean (faithful)`, both checked by tools. Covers Buzzard's four checks, sub-provers (Aristotle, paid), Palomar as publication registry, and red flags (2026 kernel bugs, a hard statement formalized too easily). Use when asked for Lean code, a formal proof, "formalize this lemma", when the trusted base is too large, or when the result matters enough.
---

# Lean bridge

Goal: the trusted base shrinks to the Lean kernel + **a statement a human has read and frozen**.
A Lean file that compiles proves *something*; whether it is the paper's theorem is a separate
question with its own status and its own check.

## Statuses (in CLAIM.md)

| Status | Requires | Checked by |
|---|---|---|
| `Lean (compiles)` | `tools/verify/lean_check.py check` exits 0 on the declarations: builds, no `sorry`/`admit`, only `propext`, `Classical.choice`, `Quot.sound`, no `native_decide`, no `implemented_by`/`extern`/`@[csimp]`/`unsafe` in the dependencies, Lean ≥ 4.35 | `certus-check` block running lean_check |
| `Lean (faithful)` | `Lean (compiles)` **and** a fidelity report (`FIDELITY.md`) of the [fidelity-auditor](../../agents/fidelity-auditor.md) agent whose recomputed verdict is `FAITHFUL`, on the current version of the statement file | `certus-check` block with `fidelity: FIDELITY.md`; verify_claims recomputes the verdict and the statement hash |

The old `Lean-verified` is read as `Lean (compiles)`. Never write `Lean (faithful)` for a Lean file
that proves a corollary, a special case or a lemma of the paper: say which part is formalized.

## 0. Announce the scope at the start

When the target is fixed ([conjecture-forge](../conjecture-forge/SKILL.md)), write down which parts
will be formalized (e.g. "the enumeration of the local cases; the topological parts stay on paper"),
and do it. Lean announced and never done until the user asks "where is the Lean code?" is a known
failure. Say plainly what will *not* be formalized, and make sure the **core** is in the formalized
part when it is claimed: agents drift towards the easy periphery and avoid the dense central
proofs (arXiv 2611.06995).

## 1. Lean during the attack

As soon as a finite lemma is stated in [proof-attack](../proof-attack/SKILL.md), formalize it in
parallel with the hand proof. The loop "propose → `lake build` → read the error → fix" is what makes
proof agents work.

```lean
-- 1. the objects as finite data (Fin n, Finset, lists of small integers)
def check (c : Config) : Bool := ...            -- boolean checker, simple and readable
theorem check_correct (c : Config) :
    check c = true ↔ Property c := ...          -- correctness: the real mathematical work
theorem all_ok : ∀ c ∈ allConfigs, check c = true := by decide
theorem lemma_L : ∀ c ∈ allConfigs, Property c := ...            -- from the two above
```

- Use `decide` (kernel only). `native_decide` / `decide +native` puts the compiler in the trusted
  base (since Lean 4.3x it shows as an auxiliary axiom `…native_decide.ax_…` in `#print axioms`):
  lean_check refuses it. If nothing else is feasible, keep the lemma as `computed (reproduced)` and
  say why.
- `allConfigs` must be proved complete (or generated in Lean), not pasted from a Python run.
- Isolated `sorry` can go to a sub-prover; its output is checked like any other proof:
  - **Aristotle** (Harmonic): MCP `claude mcp add --transport http --scope user aristotle
    https://aristotle.harmonic.fun/mcp` (OAuth) or the `aristotlelib` CLI. **Paid, by credits**; good
    on local `sorry`, not on the global idea.
  - **Leanstral**: the free API is gone (`leanstral-1-5` deprecated 29/09/2026). Only the Apache-2.0
    weights `mistralai/Leanstral-1.5-119B-A6B` remain, for self-hosting.
  - Archon (frenzymath) for a long formalization: only with `--safe`, never with its default
    `--dangerously-skip-permissions`.

## 2. Statement first, validated by a human, frozen

Layout, aligned on Palomar and `lake comparator` (one Lake project, no proof in the statement file):

```
lean/
  lean-toolchain          # pinned, >= leanprover/lean4:v4.35.0
  lakefile.toml           # libs Defs, Challenge, Solution (+ Mathlib if needed)
  Defs.lean               # definitions shared by statement and proof (if not in Mathlib)
  Challenge.lean          # (or Spec.lean) the theorem(s) with `sorry` as proof — the frozen statement
  Solution.lean           # same theorem names and statements, with proofs
  comparator.json         # {"challenge_module": "Challenge", "solution_module": "Solution",
                          #  "theorem_names": [...], "permitted_axioms": ["propext","Quot.sound","Classical.choice"]}
```

1. Write `Defs.lean` + `Challenge.lean`: Mathlib definitions whenever they exist; otherwise the most
   standard readable definitions (they are part of what reviewers must read). Readable names: no
   obfuscated identifiers.
2. Run `lean_check.py check --project lean --decl Challenge:<thm> --no-comparator --audit-out
   AUDIT.md` (it fails on the `sorry`, as it should; the packet is written anyway) and have the
   **fidelity-auditor** audit the statement against the paper statement *now*, before any proof:
   fidelity first, proof second (LeanMarathon's order).
3. **A human reads the statement and the audit** and validates. Then freeze it, from the directory
   of `CLAIM.md`:

   ```sh
   python3 "${CLAUDE_PLUGIN_ROOT}/tools/verify/lean_check.py" freeze lean/Defs.lean lean/Challenge.lean --by "<human name>"
   ```

   This writes `.certus/frozen-specs` (sha256sum format, plus who and when). Commit it. Freezing is
   the human's act: the agent proposes, the human runs it or tells the agent to.
4. From then on, in a Certus project (a `CLAIM.md` with `<!-- certus -->`), the plugin's
   **PreToolUse hook refuses Edit/Write** on a frozen file and on `.certus/frozen-specs` itself.
   Changes made another way (Bash, an editor) are caught by the hash check of `lean_check.py check`
   (step `frozen`) and by verify_claims (the fidelity report records the statement's hash).
   - If the agent finds the statement wrong: stop and tell the user, never "fix" it to make the proof go through.
   - **Way out (human only)**: remove the file's line from `.certus/frozen-specs` by hand, edit,
     audit and validate again, re-freeze. For a whole session: start Claude Code with
     `CERTUS_ALLOW_SPEC_EDIT=1`.

## 3. Proof (Solution.lean)

- Same theorem names and statements as `Challenge.lean`, importing the same `Defs`.
- Existence: the object as literal data + kernel computation of each property.
- SAT impossibility: an LRAT proof checked by a verified checker (CaDiCaL `--lrat`, then a Lean LRAT
  checker or cake_lpr/cake_lsr), plus a Lean proof that the CNF encodes the statement (the soundness
  lemma — usually the real work).

## 4. lean_check

```sh
python3 "${CLAUDE_PLUGIN_ROOT}/tools/verify/lean_check.py" check --project lean \
  --decl Solution:<thm> --challenge-module Challenge --audit-out AUDIT.md   # --json for machines
```

Steps (each PASS / FAIL / WARN / SKIPPED; exit 0 only without FAIL): Lean version ≥ 4.35; frozen
files unchanged; `lake comparator` (before the build, sandboxed with bubblewrap) **when the project
has `comparator.json`, the Lake has the command and `bwrap` is installed** — otherwise SKIPPED with
the reason (`--require-comparator` makes it a FAIL; `--paranoid` adds every bundled kernel:
leanchecker-paranoid, lean4lean, nanoda, con-leche, con-ron); `lake build`; `#print axioms` and the
dependency closure inside the project (sorry, non-standard axioms, native_decide, implemented_by,
extern, csimp, unsafe, partial, plus a scan of their source ranges); a weak fallback comparison with
the challenge module (pretty-printed statements and definitions) when the comparator did not run.

It prints the elaborated statement (`#check` and fully explicit) and each project definition it uses
(`#print`), never the proof: that packet (`--audit-out`) is the auditor's input.

Not covered by lean_check: hypotheses passed as parameters (`#print axioms` cannot see them), junk
values, wrong definitions — that is the auditor's job.

## 5. Fidelity audit (agent `fidelity-auditor`)

Launch the agent with **only**: the paper statement (file), `AUDIT.md`, `Challenge.lean`, the
intended use, the sha256 of `Challenge.lean` (from `.certus/frozen-specs`) and the output path
`FIDELITY.md`. Never the proof, never the chat. It fills the ten-row table (quantifiers, parameters,
junk values, coercions, conventions, definitions, core, satisfiable + witness, strength, boundary)
and the verdict follows written rules. Recompute it:

```sh
python3 "${CLAUDE_PLUGIN_ROOT}/tools/verify/lean_check.py" fidelity FIDELITY.md   # exit 0 only if FAITHFUL
```

The `satisfiable` row needs a witness; best is a Lean `example` instantiating all hypotheses,
checked with lean_check (`--decl`).

## 6. Into the claim card

```certus-check
id: 3
check: python3 <certus>/tools/verify/lean_check.py check --project lean --decl Solution:main_theorem --challenge-module Challenge
inputs: lean/Defs.lean, lean/Challenge.lean, lean/Solution.lean, lean/lakefile.toml, lean/lean-toolchain
fidelity: FIDELITY.md
timeout: 3600
```

With `fidelity:` and a FAITHFUL report the claim may be `Lean (faithful)`; without it, at most
`Lean (compiles)`. Then `verify_claims.py CLAIM.md` ([claim-card](../claim-card/SKILL.md)).

## 7. Before a claim that matters: Buzzard's four checks

From Buzzard (Xena, 12/11/2026), after ~38 of ~290 published AI Lean files turned out not to contain
the paper's main statement:

1. **The Lean statement is the informal statement**: read the definitions (ℕ contains 0…) — the
   fidelity audit, on the *main* theorem of the paper, not a corollary.
2. **Compile it yourself, in a sandbox** (bubblewrap; `lake comparator` and `lake check` sandbox
   the build), from a fresh clone (no pre-existing `.lake`, Solution never built before).
3. **`lake comparator`**: Challenge vs Solution, standard axioms only.
4. **`--paranoid`**: several kernels (nanoda, con-leche `--verified`, lean4lean…). Several Lean kernel
   soundness bugs were found in 2026 (one fixed in v4.32.1, one allowed a bogus "refutation" of
   Collatz on ≤ v4.31.0, six more afterwards): one kernel is not enough for a claim that matters.

Pin Lean (≥ 4.35) and Mathlib versions. `lake comparator` replaces the archived standalone
leanprover/comparator (merged into Lean 4.35).

## 8. Publication

**Palomar** ([palomar-registry.org](https://palomar-registry.org), Lean FRO + ICARM) is a public
*registry* of formalizations, not a checker: it takes a public GitHub repository + SHA with
`Challenge.lean`, `Solution.lean`, `comparator.json`, `formalization.yaml`, and itself runs
Comparator, the kernel, con-leche/con-ron and a fidelity review. The layout of §2 is meant to be
submitted there as is.

## 9. Red flags

- **A hard statement formalized too easily** (minutes, a few dollars): suspect the statement, not
  the problem (n = 0 cases, ℕ subtraction, a definition that trivializes the property, a hypothesis
  that is the conclusion in disguise, unsatisfiable hypotheses).
- A proof that never uses a key hypothesis of the paper statement.
- AI-generated "foundational" definitions or helper lemmas in the trusted path: audit them.
- A request to edit a frozen statement "to make it compile".

## 10. Scope honestly

A Lean proof of one lemma ("these N local cases are resolvable", "this CNF is UNSAT") is not a Lean
proof of the theorem. The claim card lists each claim with its own status.

## Optional outside tooling

Not dependencies, just useful: [leanprover/skills](https://github.com/leanprover/skills) (official
Lean/Mathlib tooling skills: setup, MWE, Mathlib PRs) and
[cameronfreer/lean4-skills](https://github.com/cameronfreer/lean4-skills) (`/lean4:*` commands,
proof repair, golfing, axiom elimination, immutable headers during `prove`). The `lean-lsp` MCP
server of this plugin gives goals, builds and Mathlib search.
