---
name: novelty-check
description: Check whether a mathematical result, conjecture or proof idea is already known. Use when asked "has anyone already proved this?", "is this known?", "is this new?", "was this solved?", "check prior art", before choosing or attacking a problem, before posting or submitting, or when a result looks surprising. Upstream before attacking (solved, claimed, or being worked on?) and again before announcing: synonyms and dual formulations, OEIS, arXiv/zbMATH/Scholar, forward citations (OpenAlex cites:), Zenodo/SSRN/GitHub where 2026 proofs appear, and the AI-lab catalogues (openai/math, formal-conjectures, Epoch OEIS Open, alphaproof-nexus-results, anthropics/formal-math). Also checks "unconscious plagiarism" (the model restating a published proof).
---

# Novelty check

Most "new" results are known under another name, implied by a dual statement, appeared in the last
months (often off arXiv), or are **already in the literature without the model knowing it**: in
DeepMind's review of AI "solutions" to Erdős problems, 8 of 13 were already in the literature, 1 was
an independent rediscovery, 5 were genuinely new. The "open" status came from obscurity, not
difficulty. Keep a log, `NOVELTY.md`: query, source, date, finding.

## Tools

Scripts shipped with the plugin (Python 3, no key; each has `--help`):

| Command | Use |
|---|---|
| `python3 "${CLAUDE_PLUGIN_ROOT}/tools/search/known_results.py" erdos <n>` | Erdős problem status, Lean status, forum proof claims, AI-wiki rows, formal-conjectures file |
| `python3 "${CLAUDE_PLUGIN_ROOT}/tools/search/known_results.py" search "<words>"` | formal-conjectures paths and openai/math result families (full text with `GITHUB_TOKEN`) |
| `python3 "${CLAUDE_PLUGIN_ROOT}/tools/search/known_results.py" oeis A<n>` / `mo <id>` | Erdős problems citing a sequence; formal-conjectures file for an OEIS entry or MathOverflow question |
| `python3 "${CLAUDE_PLUGIN_ROOT}/tools/search/zbmath.py" "<query>"` | zbMATH Open (`ti:`, `au:`, `py:2024-2026`, `&`), with reviews |
| `python3 "${CLAUDE_PLUGIN_ROOT}/tools/search/oeis.py" 1,2,5,14` | OEIS by terms or words; `--full` for comments and references |
| `python3 "${CLAUDE_PLUGIN_ROOT}/tools/search/mathoverflow.py" "<words>"` | MathOverflow and math.SE (`--unanswered`, `--title`, `tag:`) |

MCP servers of the plugin, when installed (see README): `arxiv` (search, LaTeX sections,
citations), `paper-search` (OpenAlex, Semantic Scholar, Crossref, dblp, HAL, Zenodo, SSRN…; never
call its Sci-Hub tools), `lean-explore` (Mathlib and formal-conjectures declarations). Paste the
command and the date of each query into `NOVELTY.md`. A tool's empty answer is a statement about
that source only.

## Search

1. **Names and formulations** — every name of the object and of the property, in English and in the
   language of the classical references (German, Hungarian, Russian, French…). Add the dual
   (faces ↔ vertices, graph ↔ complement, packing ↔ covering) and the general statement your result
   is a case of.
2. **Integer sequences** — the first terms in OEIS, with and without your new term.
3. **Literature** — arXiv full text (recent first), zbMATH Open, Google Scholar, Semantic Scholar;
   forward citations of the 2–3 key references.
4. **Problem lists** — erdosproblems.com (and its comment threads), MathOverflow, math.SE, Open
   Problem Garden, Kalai's and Tao's blogs, Wikipedia "unsolved problems", Mathworld.
5. **AI-lab catalogues** — search by statement, not only by title:
   - github.com/openai/math (`CONTENTS.md`, `overview.pdf`; 752 manuscripts, 380 families);
   - github.com/google-deepmind/formal-conjectures (statements, issues and pull requests) and
     google-deepmind/alphaproof-nexus-results;
   - open-math-agents (pull requests with Lean proofs);
   - Epoch's OEIS Open results and FrontierMath Erdős solutions;
   - github.com/anthropics/formal-math; isitsolved.com; anonymath.ai.
6. **Code and data** — GitHub search for the object's name and for the arXiv id of the source.

## Unconscious plagiarism

Ask a **fresh-context** agent, given only the statement and the proof: "What is the closest published
theorem? Does this proof follow a known proof? Name the technique and its usual references." Then
check the references it names. A model can restate a published argument without knowing it; the
proof may be correct and still not new.

## Before attacking: is someone already on it?

Run this *upstream*, before spending time on a proof, not only before announcing one. "Solved
elsewhere" and "someone is about to solve it" both kill the project.

7. **Forward citations** of the source of the problem (Google Scholar "cited by", Semantic Scholar,
   OpenAlex `filter=cites:<id>`), sorted by date: a paper that cites the conjecture often settles it
   or a special case. **Since late 2026 many proofs never reach arXiv**: AI-assisted solvers post them
   on Zenodo, SSRN and GitHub days after the conjecture appears. Always also search GitHub for the
   arXiv identifier, Zenodo and SSRN for the paper's title, and isitsolved.com. An arXiv-only search
   missed every one of four "open" conjectures that were in fact already solved.
8. **Work in progress** — "in preparation", "forthcoming" and "personal communication" in recent
   papers; talk titles and abstracts (seminars, conferences, Oberwolfach reports, YouTube); recent
   theses (HAL, ProQuest, university repositories); authors' homepages; grant abstracts.
9. **Community traces** — the comment thread of the erdosproblems.com page, OEIS edit history and
   SeqFan archives, MathOverflow and math.SE, Lean Zulip (#Erdős problems, #mathlib), issues and pull
   requests of google-deepmind/formal-conjectures, GitHub repositories and commits of the last months.
10. **Partial leads** — even when the problem is still open, write down every known approach that
    failed and why, and every special case proved: this is the state of the art the new proof must beat.
11. **Ask the people** — when the search leaves doubt, an e-mail to the author of the problem ("is
    this still open? anyone working on it?") is the fastest check. Outward-facing: the user decides
    and sends.

Batch the upstream check: one skeptical checker agent per 3–4 candidates, each with its own log.

## Lemma lookup: during the attack

The checks above look at the *statement*. Run this one on the *pieces of the proof*, right after
`PLAN.md` splits the attack into lemmas and before provers spend time on them. A lemma that is
already published or already in Mathlib costs nothing to reuse and needs no new review. In one
session a lemma was re-proved and re-reviewed, then found at the final check in a paper fourteen
years old; the key reduction rule of the same proof was in a paper forty years old.

12. **One query set per lemma**: its statement in two or three phrasings, the object's names, and the
    technique (e.g. "two circles of equal radius meet in at most two points", "radical axis").
13. **Mathlib first** for anything finite, algebraic or classical: the `lean-explore` MCP, Loogle
    (loogle.lean-lang.org, search by type), Moogle / LeanSearch (natural language). A lemma already in
    Mathlib is reused as is, and the proof can cite the declaration name.
14. **Literature and Q&A**: textbooks of the area (index, not only search engines), MathOverflow and
    math.SE, zbMATH, arXiv full text, the references of the source paper.
15. **Backwards**: search for a known theorem that *implies the target* or a strong target of
    `PLAN.md`; it can short-cut the whole attack.

Classify each lemma: `known: <reference>` (cite, reuse, no new proof), `variant: <reference>` (adapt,
and say what changes), `not found` (prove it). Write the table into `PLAN.md` (column "prior art")
and give each prover the references of its lemmas. One checker agent per 4–6 lemmas.

## Verdict

Write one of: `not found (log attached)`, `known: <reference>`, `implied by: <reference + argument>`,
`rediscovery: <reference>` (proof found independently, result known), `concurrent: <reference, date>`,
`crowded: <who is working on it>`. "Not found" is a statement about the search, not about the world;
say so in the paper ("to our knowledge"), and re-run the check the day you post.
