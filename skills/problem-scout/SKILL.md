---
name: problem-scout
description: Find research problems where a NEW PROOF is plausible for one researcher with an AI agent — unanswered math.SE/MathOverflow questions, questions at the end of papers, domain problems, claims made without proof, cases excluded by recent work — while avoiding the public lists that AI labs sweep in bulk (Erdős problems, OEIS conjectures, recent arXiv conjectures, formal-conjectures). One scout agent per source, then one skeptical prior-art checker per batch of candidates. Use when looking for a research topic, a problem to prove, a new theorem to aim for, a backlog of open questions, or choosing the next problem to attack.
---

# Problem scout

Goal: a short ranked list of problems where **a new general argument** (theorem, bound for all n,
explicit construction) is plausible within days, and where nobody else is already on it. Not
"the computation is feasible": a computation that cannot lead to a proof is a record, not a theorem.

## 1. Where not to look first (2026)

The public, formalized lists are swept by AI labs, repeatedly:

- OpenAI posed ~4 000 open problems to an internal model and published 752 manuscripts in 380
  families (github.com/openai/math).
- DeepMind's AlphaProof Nexus attacked the 353 formalized Erdős problems and the 492 OEIS
  conjectures of google-deepmind/formal-conjectures (1 642 open conjectures in all).
- Epoch's OEIS Open: general models with minimal tools solved 147/492 OEIS conjectures at ~50 $ per
  attempt. FrontierMath Erdős runs every model on the same list.
- Conjectures in new arXiv papers are often settled within days, frequently off arXiv (Zenodo, SSRN,
  GitHub, pull requests to formal-conjectures or open-math-agents).

A real run (5 scouts, 19 candidates checked): about half already solved or claimed, several others
open but crowded, 5 free. A scout "proved" a Sun conjecture: correct, but published three weeks
earlier by someone else, with Lean. Use these lists only for problems excluded by their
formalization, or for variations ([variation](../variation/SKILL.md)).

## 2. Niche sources (better yield)

| Source | What to look for |
|---|---|
| math.SE / MathOverflow | precise questions without accepted answer, a few months old, with partial progress in comments: `python3 "${CLAUDE_PLUGIN_ROOT}/tools/search/mathoverflow.py" "tag:<tag>" --site mo --unanswered --sort votes` |
| Ends of papers | "we leave open", "it would be interesting", cases excluded "for lack of a method" |
| Claims without proof | "it is known that…" with no reference, a bound asserted in an old paper (e.g. a minimal face count stated without proof) |
| Domain problems | open cases in a field you can read: polyhedra, arrangements, tilings, small extremal graph questions |
| Proofs under extra hypotheses | a theorem proved under general position, symmetry, convexity: remove the hypothesis |
| Your own results | a computational result in hand: *why* is it true? ([certus](../certus/SKILL.md), second entry) |
| Popular videos and blogs | problems shown as open to a general audience: precise, visual, under-explored |

## 3. Criteria (0–10, two independent passes)

- **Proof plausibility**: a structural reason is visible (small cases fast, tiny certificates,
  a pattern, a known technique nearby). Not "the search space is small".
- **Freedom**: no recent activity on the exact statement (checked, not assumed).
- **Explorability**: small cases computable to test lemmas and hunt counterexamples.
- **Interest**: someone asked, cited, or would care; a positive or negative answer both count.
- **Formalizability**: which finite parts could be certified or stated in Lean.

## 4. Procedure

1. **One scout agent per source**, in parallel, each with a written report: exact statement, source
   link, current status, what "new" would mean, a first concrete step, a plausibility score.
2. **One skeptical prior-art checker per batch of 3–4 candidates** (fresh context), running the
   "Before attacking" part of [novelty-check](../novelty-check/SKILL.md): forward citations
   (OpenAlex `cites:`), GitHub search for the arXiv id, Zenodo/SSRN, isitsolved.com, lab catalogues.
   An arXiv-only search missed 4 out of 4 conjectures that were already solved.
   First pass, one call per candidate: `python3 "${CLAUDE_PLUGIN_ROOT}/tools/search/known_results.py"`
   (`erdos <n>`, `oeis A<n>`, `mo <id>`, `search "<words>"`) flags problems already in the lab
   catalogues — de-prioritize them. Then `zbmath.py` and the `arxiv` / `paper-search` MCP servers
   for the literature ([novelty-check](../novelty-check/SKILL.md), Tools).
3. Write `CANDIDATES.md`: ranking table (problem, target result, plausibility, interest, Lean, checker
   verdict: free / crowded / solved), then one section per free problem with its state of the art,
   traps and people to contact (the user decides and sends).
4. Re-check prior art **the day you start**: conjectures fall in days.

## 5. Traps

- **A scout's plausibility score is a hypothesis.** The first topic chosen in the real run (no four
  coplanar points) was abandoned after an hour of honest exploration: an obstruction lemma (modular
  constructions cap at n + O(1)) and the competing paper showed the score was inflated. Budget one
  hour of exploration before committing, and come back to the list without regret.
- **A scout's proof sketch is a hypothesis.** One had an inequality reversed.
- Data that "looks linear" proves nothing (o(n) functions look the same on small n).
- A definition that hides a choice ("share an edge": at least one vs exactly one): check it on the
  source's own examples.
- A problem "open" on Wikipedia but solved in a preprint last month.

Older example, computational feasibility criterion:
[point configurations](../../examples/problem-scout-point-configurations/README.md).
