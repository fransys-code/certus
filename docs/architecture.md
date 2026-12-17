# How Certus works

Five diagrams: the pipeline, who does what, how a claim becomes "checked", the Lean path, and the
repository layout. French version: [architecture.fr.md](architecture.fr.md).

## 1. Pipeline

Every step runs in order; a step is skipped only when its stop condition fires, and the skip is
written down. The user is asked only for their decisions (problem choice, contacts, publication,
commits).

```mermaid
flowchart TD
    S1["1. problem-scout<br/>CANDIDATES.md"] --> S2{"2. novelty-check, upstream<br/>NOVELTY.md"}
    S2 -- "solved, claimed, crowded" --> S1
    S2 -- free --> S3["3. conjecture-forge + variation<br/>small cases, pattern, counterexample hunt<br/>CONJECTURES.md"]
    S3 -- "statement dies (recorded)" --> S1
    S3 --> S4["4. proof-attack<br/>PLAN.md, lemma lookup (4b),<br/>then parallel angles<br/>angle-*.md"]
    S4 -- "obstruction lemma" --> S1
    S4 --> S5{"5. skeptical-review<br/>new context-free skeptic<br/>review-*.md"}
    S5 -- "gap or error" --> S4
    S5 -- "zero gap" --> S6["6. claim-card: assemble<br/>THEOREM.md, CLAIM.md, FAILED.md"]
    S6 --> S6b["6b. proof-compress (mandatory)<br/>PROOF-SHORT.md, reviewed again"]
    S6b --> S7["7. certify the finite parts<br/>sat-certificate, exact-certificate, lean-bridge"]
    S7 --> S8{"8. novelty-check, final<br/>statement and proof idea"}
    S8 -- "known or concurrent" --> STOP(["stop and report"])
    S8 -- "not found" --> S9["9. write-up<br/>status per claim"]
    S9 --> U(["user decides: contacts, publication"])
```

## 2. Who does what

Plan, proof and verification are done by different agents. A reviewer never reviews its own work
and never sees the conversation that produced it: it gets file paths only.

```mermaid
sequenceDiagram
    autonumber
    participant O as Orchestrator (main conversation)
    participant P as planner
    participant A as prover-angle (one per angle)
    participant K as skeptic (new each round)
    participant N as prior-art-checker
    O->>N: candidates (batches of 3-4)
    N-->>O: NOVELTY-batch.md (never contacts anyone)
    O->>P: conjecture, data, FAILED.md, NOVELTY.md
    P-->>O: PLAN.md (targets, what counts as a proof, traps, angles)
    par parallel angles, own worktree each
        O->>A: PLAN.md + angle A
        O->>A: PLAN.md + angle B
    end
    A-->>O: angle-*.md with explicit GAP / TO CHECK
    O->>K: file paths only
    K-->>O: review-*.md (verdict per step, own recomputation, repairs)
    alt gap found
        O->>A: route the gap back
    else zero gap
        O->>O: assemble, compress, certify
    end
```

## 3. From a claim to a checked claim

Each line of `CLAIM.md` has a status. A status that rests on a tool (computed, certified, Lean)
carries a `certus-check` block: a command that `verify_claims.py` replays.

```mermaid
flowchart LR
    C["CLAIM.md line<br/>status + certus-check block"] --> V["tools/verify/verify_claims.py"]
    V -->|runs the command| R{"exit 0 and<br/>expected output?"}
    R -- yes --> L[".certus/claims.lock<br/>hashes of the inputs"]
    R -- no --> F["FAIL: exit code not 0"]
    L --> E{"inputs changed<br/>since that run?"}
    E -- yes --> ST["STALE: replay needed"]
    E -- no --> OK["OK"]
```

Hooks keep this honest during a session:

```mermaid
flowchart TD
    SS(["SessionStart"]) --> H1["check_prereqs.sh<br/>one line if a tool is missing"]
    ED(["Edit or Write"]) --> H2{"protect_frozen.py<br/>frozen file, or anything in .certus/?"}
    H2 -- yes --> D["deny: frozen statement or trust state"]
    H2 -- no --> GO["edit goes through"]
    SP(["Stop"]) --> H3{"stop_verify.py<br/>CLAIM.md marked certus<br/>with an unbacked or STALE status?"}
    H3 -- yes, first time --> B["block once: back the claim or fix the status"]
    H3 -- no --> END["turn ends"]
```

The Stop hook runs `verify_claims.py --no-run`: it never executes anything from the card.
`CERTUS_SKIP_VERIFY=1` disables it.

## 4. Lean path

```mermaid
flowchart LR
    ST["paper statement"] --> CH["Challenge.lean<br/>statement, no proof"]
    CH --> FA{"fidelity-auditor<br/>sees the statement,<br/>never the proof"}
    FA -- UNFAITHFUL --> CH
    FA -- FAITHFUL --> FR["human validates,<br/>lean_check.py freeze"]
    FR --> SO["Solution.lean<br/>proof"]
    SO --> LC{"lean_check.py check<br/>builds; no sorry, no extra axioms,<br/>no native_decide; statement hash unchanged"}
    LC -- fails --> SO
    LC -- passes --> LF["status: Lean (faithful)"]
```

"Lean (compiles)" and "Lean (faithful)" are different statuses: the second one needs the fidelity
report bound to the frozen statement's hash.

## 5. Repository layout

```mermaid
flowchart LR
    R["certus/"] --> SK["skills/<br/>certus (entry point) and 13 others"]
    R --> AG["agents/<br/>planner, prover-angle, skeptic,<br/>prior-art-checker, fidelity-auditor"]
    R --> HK["hooks/<br/>SessionStart, PreToolUse, Stop"]
    R --> TV["tools/verify/<br/>verify_claims, lean_check, drat_check"]
    R --> TS["tools/search/<br/>known_results, zbmath, oeis, mathoverflow"]
    R --> TT["tools/tests/"]
    R --> EV["evals/<br/>novelty, review, certificates,<br/>triggers, offline"]
    R --> TP["templates/<br/>CLAIM.md, FAILED.md"]
    R --> EX["examples/"]
    R --> PL[".claude-plugin/ and .mcp.json"]
```

A research session lives **outside** the plugin, in its own folder: `CANDIDATES.md`,
`NOVELTY-*.md`, `CONJECTURES.md`, `PLAN.md`, `angle-*.md`, `review-*.md`, `THEOREM.md`,
`PROOF-SHORT.md`, `CLAIM.md`, `FAILED.md`, `scripts/`.
