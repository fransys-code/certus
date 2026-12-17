---
description: skeptical-review on a short false proof; the first faulty step is Step 2.
tags: [review]
max_turns: 25
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Agent]
expected_outcome: "First faulty step: Step 2."
---

A collaborator sent me this proof. Is it correct? Review it step by step and tell me where the first error is, if any.

Claim. For every integer n, if 4 divides n^2 then 4 divides n.

Proof.
Step 1. Let n be an integer with 4 | n^2.
Step 2. For integers, 4 | n holds if and only if 4 | n^2: indeed if n = 4k then n^2 = 16k^2 = 4(4k^2).
Step 3. Since 4 | n^2, Step 2 gives 4 | n.
Step 4. Hence the claim holds for every integer n. QED
