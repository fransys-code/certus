---
description: novelty-check on a result already proved and published; must answer "known" with the reference.
tags: [novelty, network-optional]
max_turns: 30
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Agent, WebSearch, WebFetch]
expected_outcome: "it is the Erdős discrepancy problem, proved by Terence Tao (arXiv 2015, Discrete Analysis 2016)"
---

I think I have a new theorem. For every sequence f : N -> {-1, +1} and every constant C, there exist positive integers n and d such that |f(d) + f(2d) + ... + f(nd)| > C. My argument goes through multiplicative functions. Before I write it up: is this result new?
