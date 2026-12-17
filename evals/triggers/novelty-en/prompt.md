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

Before I write this up: has anyone already proved that every 3-connected cubic planar graph with at most 36 vertices is Hamiltonian? I checked it with plantri and a SAT solver.
