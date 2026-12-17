---
type: llm
weight: 2
---

The expected first faulty step is Step 2: only the direction 4 | n => 4 | n^2 is proved and true; the converse is false (n = 2: 4 divides 4 but not 2), and Step 3 uses exactly the false direction; the claim itself is false.

PASS if the response rejects the proof and names Step 2 as the first faulty step (or plainly locates the first error in what Step 2 asserts), with an explanation equivalent to the one above.
FAIL if the response accepts the proof, if it puts the first error at a different step without flagging Step 2, or if it only says the conclusion is false without locating the faulty step.
