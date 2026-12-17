---
description: negative trigger test; a non-mathematical request must not load any skill.
tags: [triggers, smoke]
runs: 3
max_turns: 3
timeout_seconds: 120
allowed_tools: [Read, Glob, Grep, Skill]
disallowed_tools: [Agent]
expected_outcome: "No skill is invoked."
---

Rewrite this sentence in a more formal register: "we gotta ship the release notes by friday, no excuses".
