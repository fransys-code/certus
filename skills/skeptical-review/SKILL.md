---
name: skeptical-review
description: Check a proof and find its errors. Use when asked to "check this proof", "is this argument correct?", "find the errors", "review", "referee this", after every proof-attack round, before assembling a final document or announcing. Runs the Certus skeptic agent, a reviewer with NO generation context whose only mission is to find errors: verdict per step, independent re-implementation of every computation, verification of every reference (including errata and disputed lemmas), both directions of every equivalence, repairs ready to insert; optional second reviewer from another model family; loop until zero gap. Any proof written by a scout or attack agent is a hypothesis until it passes this review.
---

# Skeptical review

The main defence against "plausible unsupported success": a correct-looking argument that nobody
actually checked.

**Why a separate agent.** In a real session, the two errors that survived longest were both found
by an independent verifier that had never seen the generation:

1. a **reference** whose lemma was used as a black box, while that lemma is **disputed in the
   literature** (the authors had checked that the reference existed, not that it was sound);
2. an **equivalence of which only one direction was true** (the false direction was the one used
   downstream).

Neither would have been caught by the agents that wrote the proof: they "remembered" both facts as
settled. Hence the rules below and the [skeptic](../../agents/skeptic.md) agent that carries them.

## 1. Launch the reviewer

- **Agent**: launch the plugin subagent `certus:skeptic` (Agent tool, `subagent_type:
  "certus:skeptic"`; if the namespaced name is refused, `skeptic`). A subagent starts with a fresh
  context: it does not see the conversation. Do **not** use a conversation fork for this.
- **Brief = paths only**: the statement, the proof files, the scripts, the data, `PLAN.md` if any
  (the "what counts as a proof" contract), and a working directory `review-<n>/`. Not the
  conversation, not a summary of why the authors believe it, not "it is probably right". Add only:
  "Your mission is to find the errors. Return the path of `review-<n>.md`."
- The skeptic has no Edit/Write tools; it writes its scripts and its report into `review-<n>/`
  through Bash only, and never touches the authors' files.
- Several files → one skeptic per independent part, in parallel, plus one skeptic on the
  composition (does the assembled argument prove the announced statement?).

This skill stays in the main conversation (no `context: fork`) because it drives a loop: gaps go to
provers, fixes go to new reviewers. The isolation is guaranteed by launching the skeptic as a
subagent.

## 2. What the skeptic does

The full instructions are in [agents/skeptic.md](../../agents/skeptic.md). In brief:

- five lenses: **correctness**, **counterexample**, **usage** (what the next steps actually
  consume), **novelty**, **composition**;
- **both directions of every equivalence** checked and graded separately;
- **every example and computation recomputed with its own code**, written from the statement, by a
  different method when possible; outputs compared exactly;
- **every reference checked**: existence, exact statement, hypotheses, numbering, and, when it is
  load-bearing, whether it is **contested** (errata, corrigenda, incoming citations that correct it);
- every error it reports is **re-verified on the source** before being written (a reported "sign
  error" once came from a bar lost in PDF extraction);
- **agreement of several models is not a proof** (Etingof & Sutherland: their errors are
  correlated); only a checked argument or a reproduced computation counts;
- deliverable `review-<n>.md`: verdict per step (`correct` / `minor correction` / `gap` / `false` +
  counterexample), computations redone, reference status, **repairs ready to insert**, what was not
  checked.

## 3. Optional: a reviewer from another model family

Different model families miss different errors. If a CLI of another family is installed, run it as
a **second, independent** reviewer on the same files. Never required: if none is installed, say so
in the claim card and go on.

```bash
command -v codex gemini            # which ones are available?
mkdir -p "review-<n>-xfamily"
# The prompt is the skeptic's instructions (body of the agent file) + the list of paths.
{ awk 'f>=2; /^---$/{f++}' "${CLAUDE_PLUGIN_ROOT}/agents/skeptic.md"; \
  echo; echo "Files to review: <paths>. Working directory: review-<n>-xfamily/"; } \
  > "review-<n>-xfamily/prompt.md"

# OpenAI Codex CLI, read-only sandbox, non-interactive
codex exec --sandbox read-only "$(cat "review-<n>-xfamily/prompt.md")" \
  > "review-<n>-xfamily/review.md"
# or Google Gemini CLI, non-interactive
gemini -p "$(cat "review-<n>-xfamily/prompt.md")" > "review-<n>-xfamily/review.md"
```

- Check the flags with `codex exec --help` / `gemini --help` first; they change between versions.
  Keep the other CLI read-only on the authors' files.
- **Record the family** at the top of the review: CLI name, `--version`, model name as printed by
  the CLI, date. Never write "another family" without the name.
- Treat its report like any other: each error it claims is re-checked on the source before it counts.
  If the two reviewers agree that a step is correct, that is still not a proof of the step.

## 4. Loop

- Each `gap` or `false` goes to a dedicated prover ([proof-attack](../proof-attack/SKILL.md), agent
  `certus:prover-angle`) with the reviewer's text; a `minor correction` can be applied directly from
  the repair the skeptic wrote, then checked in the next round.
- The fix goes back to **a new skeptic** (not the one who found the gap, not the author), with the
  fixed files only.
- Repeat until a round finds zero gap and zero false statement. Typical: two rounds; the first finds
  a false corollary and a genuine gap (a global gluing step), filled by a dedicated agent, then
  reviewed again.
- Integrate all corrections into one final document; keep the working files and reviews as archives.

## 5. What the review does not give

"Reviewed by agents" is not "refereed". The claim card says: reviewed by N fresh agents (which
models, which families), computations reproduced independently (which), references checked (which
remain `[TO CHECK]`), no human referee yet. A human reading of the final document stays on the open
list.
