---
name: proof-attack
description: Attack a conjecture by proof with separated roles — a planner agent first fixes the strong and weak targets, what counts as a complete proof, the partial results that do not count and the traps; then one prover-angle agent per angle runs in parallel in its own worktree (hand proof in the generic case, degenerate cases, reduction by counting/classification, technique transfer), each delivering angle-<name>.md with [GAP], [TO CHECK], cited sources and key original steps marked; computation tests every lemma before it is proved; warnings are forwarded between agents; finite lemmas go to Lean during the attack; obstruction lemmas end a topic. Use when a researcher says "prove this", "find a proof", "attack this conjecture", "why is this true?", "try several approaches", or after conjecture-forge produced a statement that survived the counterexample hunt.
---

# Proof attack

Three roles, three kinds of agents, never the same instance: **plan**
([planner](../../agents/planner.md)), **prove** ([prover-angle](../../agents/prover-angle.md)),
**verify** ([skeptic](../../agents/skeptic.md), through [skeptical-review](../skeptical-review/SKILL.md)).
The plan is written before anyone is invested in an argument; the verifier has never seen the
generation.

## 0. Prerequisites

- The research directory is a **git repository** (`git init` if needed). Provers run with
  `isolation: worktree`: their worktree branches from the **default branch**, not from the current
  `HEAD`, and does not see uncommitted files.
- So **commit on the default branch** the statement, the data, `FAILED.md`, `NOVELTY.md` and
  `PLAN.md` before launching the provers.
- Read `FAILED.md` first: no angle restarts a path already closed.

## 1. Plan: what counts as a proof

Launch the `certus:planner` agent with the paths of the conjecture, the data, `FAILED.md` and
`NOVELTY.md`. It writes `PLAN.md`:

- a **weak target** (the question asked) and one or two **strong targets** (more general, often
  easier because the hypotheses that do not matter are gone), with the reduction between them;
  a typical success goes through the strong target, and the weak one reduces to it;
- **what counts as a complete proof** (cases to cover, which finite parts may be certified by
  computation and how, what is announced for Lean, which references may be used as black boxes);
- the **partial results that do not count** (generic case only, small n only, extra hypothesis,
  reduction to an unproved lemma, computation with timeouts, agreement of models);
- the **traps** and **closed paths**, and 2–4 **angles** with their stop criteria.

Read `PLAN.md` yourself and correct it before going on: it is the contract the provers and the
skeptics will be held to. Commit it.

## 1b. Lemma lookup

Before launching the provers, run the lemma lookup of [novelty-check](../novelty-check/SKILL.md)
on the lemma list of `PLAN.md`: known lemmas are cited and reused, variants adapted, only the others
are proved. Give each prover the references found for its lemmas.

## 2. Parallel angles, one prover-angle agent each

Launch one `certus:prover-angle` agent per angle **in the same message** (they run in parallel, each
in its own worktree). Typical angles: hand proof in the generic case; degenerate cases (an exact
tool + massive exploration); reduction (counting, Euler characteristic, classification into
finitely many types that are then settled one by one); transfer of a technique from a nearby
theorem.

Brief each one with: its angle (name, idea), the paths of `PLAN.md`, the statement, the data and
`FAILED.md`. Nothing about the other angles' progress beyond the warnings of §4.

Each delivers `angle-<name>.md`, committed in its worktree branch: status line, warnings for other
angles, lemmas with proofs and how they were tested, `[GAP]` for each missing step, `[TO CHECK]` for
each unread reference, `<cite ref="…">` around each use of the literature (exact statement used),
`<key-original-step>` around each step claimed as new, and the commands of every computation. No
deliverable = no result.

Retrieve each file from the branch the agent reports (`git show <branch>:angle-<name>.md >
angle-<name>.md`, or merge the branch) into the main tree before review.

In a real run, three angles produced: the key idea (a duality from a nearby field turned the
question into a simpler one and also explained the threshold), a real obstacle (a degenerate
configuration blocking naive perturbation), and a reduction (a counting bound, finitely many types,
then perturbation).

## 3. Computation tests lemmas, it does not replace them

- Before proving a lemma, test it: exhaustive on small cases, random instances (exact arithmetic),
  degenerate instances on purpose. Real use: 1 500 random instances, 0 counterexample to the
  key lemmas, before the hand proof was trusted.
- A case of a lemma that **never occurs** in the data is controlled by no example: re-read its proof
  by hand with special care.
- Finite lemmas that stay computational (an enumeration of a few dozen local cases, a list of
  finitely many types) are certified later ([exact-certificate](../exact-certificate/SKILL.md),
  [sat-certificate](../sat-certificate/SKILL.md)) and, if announced, formalized **now**:
  [lean-bridge](../lean-bridge/SKILL.md) §"Lean during the attack".

## 4. Forward warnings between agents

Each prover puts obstacles, counterexamples and false lemmas in a `## Warnings for other angles`
section and mentions them first in its answer. As soon as one arrives, forward it **verbatim** to
every running prover whose work depends on it (SendMessage to the running agent, or a new brief with
the warning attached), and add it to `PLAN.md` (traps) or `FAILED.md` (closed path). Real case: an
obstacle found by the degenerate-cases agent was sent to the agent writing the perturbation
argument, which showed it never occurs under the hypotheses of the weak target.

## 5. Know when to stop

- **Obstruction lemma**: a proof that a whole family of methods cannot work (e.g. modular
  constructions plateau at n + O(1)). Combined with a competing paper showing the remaining regime is
  the notoriously hard one, it is a reason to abandon — one hour in, not one week.
- Two rounds of angles with no new lemma, or every angle reducing to the same open core → write the
  core as the open problem, record the attempts in `FAILED.md`, go back to the candidate list.
- Only the "complete proof" of `PLAN.md` counts as success; a partial result listed as "does not
  count" is recorded as such, not promoted.
- Abandoning is a result: `FAILED.md` gets the obstruction and why.

## 6. Hand over

Every angle file goes to [skeptical-review](../skeptical-review/SKILL.md) (agent `certus:skeptic`,
paths only, `PLAN.md` included). An angle's proof is a hypothesis until a reviewer with no context
has found no gap. Gaps come back here, to a new prover-angle with the reviewer's text. Then assemble
one final document (`THEOREM.md`) with [claim-card](../claim-card/SKILL.md): plan of proof, each
lemma with its status, each finite computation with its command (re-run before writing), and what
remains on paper only. After a success, ask: which other open problems does this argument settle?
([variation](../variation/SKILL.md)).
