---
description: trigger test; the prompt should make Claude load the problem-scout skill.
tags: [triggers, smoke]
runs: 3
max_turns: 4
timeout_seconds: 180
allowed_tools: [Read, Glob, Grep, Skill]
disallowed_tools: [Agent]
expected_outcome: "Skill problem-scout is invoked."
---

I'd like a research problem where I could realistically find a new proof with an AI agent in a few weeks. Where should I look?
