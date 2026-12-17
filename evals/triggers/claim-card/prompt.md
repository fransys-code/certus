---
description: trigger test; the prompt should make Claude load the claim-card skill.
tags: [triggers, smoke]
runs: 3
max_turns: 4
timeout_seconds: 180
allowed_tools: [Read, Glob, Grep, Skill]
disallowed_tools: [Agent]
expected_outcome: "Skill claim-card is invoked."
---

I'm about to post a result on arXiv: part of it is proved by hand, part by an exhaustive SAT search. Help me write down exactly what is proved and how, before I announce it.
