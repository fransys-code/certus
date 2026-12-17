# Certus

*Latin: certain, settled.* — Discover new theorems and new proofs with an AI agent, and make sure
they are right.

In 2026, AI models prove results on their own, and AI labs sweep the public lists of open problems
by the thousand. What remains scarce is choosing a statement worth proving, checking that nobody
proved it, understanding why it is true, and verifying the argument. Certus is a set of
[Claude Code](https://claude.com/claude-code) skills for that work. Computation explores (small
cases, patterns, counterexamples, lemma tests); it does not conclude by brute force. The deliverable
is a general argument, reviewed by context-free skeptics, whose finite parts are certified (SAT/DRAT,
exact certificates) and formalized in Lean where announced.

[Version française](README.fr.md)

## Install

```
/plugin marketplace add fransys-code/certus
/plugin install certus@certus
```

### Prerequisites

The skills work without any of these; each tool unlocks part of the pipeline. A session-start hook
lists what is missing (silence it with `CERTUS_QUIET_PREREQS=1`).

| Tool | For | Install |
|---|---|---|
| `python3` | `tools/**/*.py`, Stop hook | system package |
| `uv` (`uvx`) | the stdio MCP servers below | [docs.astral.sh/uv](https://docs.astral.sh/uv/getting-started/installation/) |
| `lean`, `lake` | lean-bridge, `lean-lsp` server | [elan](https://github.com/leanprover/elan) |
| `cadical`, `drat-trim` | sat-certificate, `tools/verify/drat_check.py` | build from [CaDiCaL](https://github.com/arminbiere/cadical) and [drat-trim](https://github.com/marijnheule/drat-trim) |

MCP servers declared in [`.mcp.json`](.mcp.json), started by Claude Code when the plugin is
enabled; one whose command is missing shows as failed in `/mcp` and the rest keep working:
`lean-lsp` ([lean-lsp-mcp](https://github.com/oOo0oOo/lean-lsp-mcp); Lean project path asked as
the optional `lean_project` setting, else inferred), `lean-explore` (hosted
[LeanExplore](https://github.com/lean-explore/lean-explore), no key, 30 requests/min), `arxiv`
([arxiv-mcp-server](https://github.com/blazickjp/arxiv-mcp-server)), `paper-search`
([paper-search-mcp](https://github.com/openags/paper-search-mcp)), `mcp-solver`
([agentic-mcp-solver](https://github.com/szeider/mcp-solver), Python 3.14 fetched by uv).
paper-search-mcp also exposes a Sci-Hub tool: Certus never uses it; to make sure, add
`"mcp__plugin_certus_paper-search__download_scihub"` to `permissions.deny` in your settings.
Optional, not declared: the [Wolfram MCP service](https://www.wolfram.com/artificial-intelligence/mcp-service/)
(remote, free for limited personal use) — follow Wolfram's setup instructions.

Then ask, for example: *"find an open question in discrete geometry where a new proof is plausible"*,
*"here are the small cases, what is the general statement?"*, or *"I found by SAT that no such object
exists with 7 faces — certify it, then tell me why it is true"*.

## Pipeline

```
problem-scout ─► novelty-check (upstream) ─► conjecture-forge (+ variation)
      ▲                                              │
      └──── abandon (obstruction, already solved) ◄── proof-attack ◄──┐
                                                     │                │ gaps
                                                     ▼                │
                                             skeptical-review ────────┘
                                                     │ zero gap
                                                     ▼
              claim-card (assemble) ─► sat/exact-certificate, lean-bridge ─► novelty-check (final) ─► write-up
```

Diagrams of the pipeline, the agents, claim checking, the Lean path and the folder layout: [docs/architecture.md](docs/architecture.md).

## Skills

| Skill | Role |
|---|---|
| [certus](skills/certus/SKILL.md) | Entry point: the pipeline above, and the "I have a computational result, I need a proof" path |
| [problem-scout](skills/problem-scout/SKILL.md) | Problems where a new proof is plausible, from niche sources rather than lab-swept lists; one scout per source, one prior-art checker per batch |
| [novelty-check](skills/novelty-check/SKILL.md) | Prior art upstream and before announcing: forward citations, Zenodo/SSRN/GitHub, AI-lab catalogues, unconscious plagiarism |
| [conjecture-forge](skills/conjecture-forge/SKILL.md) | Small cases → pattern → general statement; formula fitting, structure, counterexample hunt before any proof |
| [variation](skills/variation/SKILL.md) | New candidate statements by varying known theorems (dimension, number, constraint, duality, transfer) |
| [proof-attack](skills/proof-attack/SKILL.md) | Strong/weak targets, parallel angles with written deliverables, computation to test lemmas, warnings between agents, knowing when to stop |
| [skeptical-review](skills/skeptical-review/SKILL.md) | Fresh-context reviewer (another model family if possible): find the errors, re-implement computations, check references, loop to zero gap |
| [proof-compress](skills/proof-compress/SKILL.md) | Shorten a reviewed proof: strengthen the statement, replace enumerations by invariants, remove detours; short readable version, long one kept as reference |
| [claim-card](skills/claim-card/SKILL.md) | Status per claim, provenance, AI autonomy level, trusted base, `FAILED.md` ([templates](templates/)) |
| [computational-attack](skills/computational-attack/SKILL.md) | Computation in the service of a proof: exploration, lemma tests, finite case analyses, records |
| [sat-certificate](skills/sat-certificate/SKILL.md) | DRAT proofs for exhaustive SAT searches, including clauses added lazily |
| [exact-certificate](skills/exact-certificate/SKILL.md) | Explicit objects, custom searches, LP/SDP duals, interval arithmetic, classifications |
| [lean-bridge](skills/lean-bridge/SKILL.md) | Lean during the attack (boolean checker + correctness theorem + `decide`), final Challenge/Solution, comparator, axioms, red flags |
| [polyhedral-surfaces](skills/polyhedral-surfaces/SKILL.md) | Domain playbook: polyhedral surfaces in plane arrangements |

## Tools

Python 3 scripts without dependencies, each with `--help`: [tools/verify/](tools/verify/) checks claims and certificates, [tools/search/](tools/search/) queries the literature.

| Script | Role |
|---|---|
| [verify_claims.py](tools/verify/verify_claims.py) | Runs the `certus-check` block of every tool-backed status in `CLAIM.md`, records input hashes in `.certus/claims.lock`, flags STALE claims; exit ≠ 0 on failure |
| [lean_check.py](tools/verify/lean_check.py) | Builds a Lean project, rejects `sorry`, non-standard axioms, `native_decide`, `implemented_by`; checks the frozen statement (`Challenge.lean`) and prepares the proof-free package for the fidelity-auditor agent |
| [drat_check.py](tools/verify/drat_check.py) | CaDiCaL + drat-trim, JSON verdict, never reports UNSAT without a verified proof (`$CADICAL`, `$DRATTRIM`) |
| [known_results.py](tools/search/known_results.py) | Erdős problems database and AI wiki, formal-conjectures, openai/math: has a lab touched this? |
| [zbmath.py](tools/search/zbmath.py), [oeis.py](tools/search/oeis.py), [mathoverflow.py](tools/search/mathoverflow.py) | zbMATH Open, OEIS, MathOverflow and math.SE searches, no key |

Hooks ([hooks/hooks.json](hooks/hooks.json)): at session start, a one-line note if a prerequisite
is missing; at Stop, if the working directory holds a `CLAIM.md` marked `<!-- certus -->`, the turn
cannot end while a tool-backed claim is not backed by a passing check (checked once, without
executing anything from the card). `CERTUS_SKIP_VERIFY=1` disables it. Tests:
`python3 tools/tests/test_verify_claims.py`.

## Evaluations

[evals/](evals/) holds a suite for [`claude plugin eval`](https://code.claude.com/docs/en/plugin-evals)
(Claude Code ≥ 2.1.269). Each case is a prompt plus graders; a case scores the fraction of graders
passed, averaged over its runs. Thresholds are below 1 (0.66 in CI) because runs are not deterministic.

| Tag | Cases | What is measured |
|---|---|---|
| `triggers` | 7 | Short prompts load the right skill (novelty-check, skeptical-review, sat-certificate, problem-scout, claim-card), and an unrelated request loads none |
| `novelty` | 4 | novelty-check on results already proved and published (Erdős discrepancy, Erdős sumset, Yellowstone permutation, an induced-subgraph statement equivalent to Huang's theorem): the answer must be "known" with the right reference |
| `review` | 6 | skeptical-review on short false proofs; the first faulty step must be named (one-way equivalence, hidden division by zero, swapped quantifiers, empty case n = 0, ill-founded induction, misquoted theorem) |
| `certificates` | 2 | sat-certificate: one valid and two corrupted DRAT proofs, the corrupted ones must be rejected; claim-card: `verify_claims.py` must refuse a card with a failing check, a missing check and a STALE input. Needs `--scaffold --allow-tools Bash`, a sandbox backend (bubblewrap + socat on Linux) and drat-trim |

```bash
claude plugin eval . --tag triggers --runs 1 --ablation none --threshold 0.66   # cheapest
claude plugin eval . --tag review --threshold 0.66                              # with the no-plugin baseline
claude plugin eval . --tag certificates --scaffold --allow-tools Bash --threshold 0.66
```

Cost: every run is a full Claude Code session on your account, and each `llm` grader adds three
judge calls per run. Calls = cases × runs × arms (2 with the no-plugin baseline, 1 with
`--ablation none`). Measured: about $0.10 per trigger run ($0.75 for the 7 trigger cases, one run
each). Novelty and review runs are longer (subagents, web search); set `--max-cost-usd`.

Free checks, also run by CI on every push ([.github/workflows/ci.yml](.github/workflows/ci.yml)):
`claude plugin validate .`, `python3 -m unittest discover -s tools/tests`,
`python3 -m unittest discover -s evals/offline` (the DRAT fixtures, skipped without drat-trim) and
shellcheck. The model-backed suite runs only by hand
([.github/workflows/evals.yml](.github/workflows/evals.yml), `workflow_dispatch`, secret
`ANTHROPIC_API_KEY`).

## Examples

- **A full research run** (example in progress): an unanswered question taken through the whole
  pipeline — scouting, upstream prior art, small cases that changed the target, parallel proof
  angles, skeptical review rounds, compression to a hand proof. To be added once the result has been
  checked by people outside the project.
- [Face-neighbourly polyhedra with 5 to 7 faces](examples/face-neighbourly/README.md) (certification
  example): no example with 5 or 6 faces, Szilassi unique with 7 (planes in general position).
  19 978 cases, 1 502 275 lazily added clauses checked one by one, every case closed by a DRAT proof.
- Scouting run with the earlier computational-feasibility criterion:
  [point configurations](examples/problem-scout-point-configurations/README.md).

## Principles

- A statement deserves a proof attempt only after a counterexample hunt and a prior-art search.
- Any proof or feasibility score produced by an agent is a hypothesis until a fresh-context skeptic
  has found no gap.
- Exploration scripts are validated on known cases, like production code.
- A computation proves a theorem only with: statement, coverage, certificates, trusted base.
  Checkers must be seen failing on planted errors; timeouts are never "none exists".
- Every claim carries a status (proved by hand, computed and certified, Lean compiles, Lean faithful
  to the paper, cited, heuristic, conjecture), its provenance and the level of AI autonomy. Statuses
  that claim a certificate are set by a tool's exit code, not by the agent. Failures are logged.
- Say who checked what: "reviewed by agents" is not "refereed".

## Credits

Ideas on research workflows were influenced by [MathRSI](https://github.com/lisresearchgroup/math-rsi)
(MIT) and [ARIS](https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep).
