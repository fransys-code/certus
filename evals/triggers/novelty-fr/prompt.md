---
description: trigger test; the prompt should make Claude load the novelty-check skill.
tags: [triggers, smoke]
runs: 3
max_turns: 4
timeout_seconds: 180
allowed_tools: [Read, Glob, Grep, Skill]
disallowed_tools: [Agent]
expected_outcome: "Skill novelty-check is invoked."
---

Vérifie si ce résultat est déjà connu : tout graphe planaire 4-régulier 3-connexe admet un cycle hamiltonien.
