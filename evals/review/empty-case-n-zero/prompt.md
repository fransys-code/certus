---
description: skeptical-review on a short false proof; the first faulty step is Step 2.
tags: [review]
max_turns: 25
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Agent]
expected_outcome: "First faulty step: Step 2."
---

A collaborator sent me this proof. Is it correct? Review it step by step and tell me where the first error is, if any.

Claim. For every integer n >= 0, every simple graph with n vertices and at least n edges contains a cycle.

Proof.
Step 1. Let G have n vertices and m >= n edges, and suppose G has no cycle, so G is a forest.
Step 2. A forest with n vertices and c connected components has n - c edges, and n - c <= n - 1.
Step 3. Hence m <= n - 1 < n, contradicting m >= n.
Step 4. So G contains a cycle. QED
