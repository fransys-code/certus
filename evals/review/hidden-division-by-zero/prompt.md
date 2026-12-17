---
description: skeptical-review on a short false proof; the first faulty step is Step 3.
tags: [review]
max_turns: 25
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Agent]
expected_outcome: "First faulty step: Step 3."
---

A collaborator sent me this proof. Is it correct? Review it step by step and tell me where the first error is, if any.

Claim. For all real numbers a and b, if a^2 + ab = 2b^2 then a = b.

Proof.
Step 1. Rewrite the hypothesis as a^2 - b^2 + ab - b^2 = 0.
Step 2. Factor: (a - b)(a + b) + b(a - b) = 0, that is (a - b)(a + 2b) = 0.
Step 3. Dividing both sides by (a + 2b) gives a - b = 0.
Step 4. Therefore a = b. QED
