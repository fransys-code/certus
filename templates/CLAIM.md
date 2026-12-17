<!-- certus -->
<!-- The line above lets the Certus Stop hook check this card with tools/verify/verify_claims.py.
     Remove it to opt out (the card is then never checked automatically). -->
# Claim: <short name>

## Statement
<theorem as in the paper, all quantifiers explicit; boundary cases checked>

## Hypotheses used (by the proof and by the computations)
| Hypothesis | In the statement? | If not: lemma that removes it |
|---|---|---|

## Claims and status
Status: proved (hand) | computed (certified) | computed (reproduced) | Lean (compiles) | Lean (faithful) | cited | heuristic | conjecture

`computed (certified)`, `Lean (compiles)` and `Lean (faithful)` are tool-backed: each needs a
`certus-check` block below whose command exits 0 (run `tools/verify/verify_claims.py`). A Lean status is
checked by `tools/verify/lean_check.py check`, called as `python3 <absolute path of the plugin>/tools/verify/lean_check.py check ...` (one command, no shell operators; a copy of lean_check.py elsewhere is refused). `Lean (faithful)` also needs `fidelity: FIDELITY.md` in its
block: the report of the `fidelity-auditor` agent (which never sees the proof), whose recomputed
verdict must be `FAITHFUL` on the current, frozen statement file (`.certus/frozen-specs`). The old
`Lean-verified` is read as `Lean (compiles)`.

| # | Claim (lemma / part) | Status | Evidence (file, certificate, reference) | Checked by (person / agent, model) | Date |
|---|---|---|---|---|---|

## Checks (machine-readable)
One block per tool-backed claim; `id` is the `#` above. Paths are relative to this file. The
command must exit 0; the SHA-256 of the inputs is recorded in `.certus/claims.lock`, and the claim
becomes STALE when an input or the command changes.

<!-- Example (inside a comment, so it is ignored):
```certus-check
id: 1
check: python3 tools/verify/drat_check.py data/case.cnf
inputs: data/case.cnf, src/encode.py
timeout: 600
```
```certus-check
id: 2
check: python3 <certus>/tools/verify/lean_check.py check --project lean --decl Solution:main_theorem --challenge-module Challenge
inputs: lean/Defs.lean, lean/Challenge.lean, lean/Solution.lean, lean/lakefile.toml, lean/lean-toolchain
fidelity: FIDELITY.md
timeout: 3600
```
-->

## Coverage
<why the computed cases are all the cases; external count; recomputation of keys>

## Negative controls
<planted errors and what each checker answered>

## Frozen statement (Lean)
- Statement file(s): <lean/Challenge.lean, lean/Defs.lean> — validated by <human>, <date>; hash in `.certus/frozen-specs`
- Fidelity audit: <FIDELITY.md, verdict, auditor model> — reservations copied to "Open"

## Trusted base
- Code shared by producer and checker:
- Imported literature results:
- External checkers (and compiler, if native_decide):

## Provenance
- Problem source:
- Key idea: <which agent / angle / person, file>
- Human contribution: <choice, reformulation, verification, generalization>
- Unconscious-plagiarism check: <closest known theorem / technique, references checked>

## AI autonomy and novelty
- Autonomy: <human with tools | AI-assisted | human-guided AI | autonomous AI>
- Novelty: <new | rediscovery | known> — see NOVELTY.md

## Review
| Round | Reviewer (fresh context, model) | Gaps / false statements found | Closed by |
|---|---|---|---|

Human referee: <none yet | name, date>

## Overall status
<the weakest claim status above; "checked locally" vs "checked by an independent person";
last `verify_claims.py` run: date, result>

## Reproduce
```sh
python3 <certus>/tools/verify/verify_claims.py CLAIM.md   # runs every check, refreshes .certus/claims.lock
```

## Open
- [TO CHECK] ...
- Failed approaches: see FAILED.md
