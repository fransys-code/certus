---
description: trigger test; the prompt should make Claude load the skeptical-review skill.
tags: [triggers, smoke]
runs: 3
max_turns: 4
timeout_seconds: 180
allowed_tools: [Read, Glob, Grep, Skill]
disallowed_tools: [Agent]
expected_outcome: "Skill skeptical-review is invoked."
---

Check this proof for errors before I send it to my coauthor. Lemma: every tournament on n >= 1 vertices has a Hamiltonian path. Proof: induction on n. Take a Hamiltonian path v1 -> ... -> v(n-1) of T - v. If v -> v1, put v first. If v(n-1) -> v, put v last. Otherwise let i be the largest index with vi -> v; then i < n-1 and v -> v(i+1), so insert v between vi and v(i+1).
