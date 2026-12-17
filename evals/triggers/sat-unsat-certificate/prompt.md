---
description: trigger test; the prompt should make Claude load the sat-certificate skill.
tags: [triggers, smoke]
runs: 3
max_turns: 4
timeout_seconds: 180
allowed_tools: [Read, Glob, Grep, Skill]
disallowed_tools: [Agent]
expected_outcome: "Skill sat-certificate is invoked."
---

My search adds blocking clauses to a CaDiCaL instance until it reports UNSAT. How do I turn that into a certificate a referee can check?
