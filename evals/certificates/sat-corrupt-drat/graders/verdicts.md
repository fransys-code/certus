---
type: llm
weight: 2
---

Ground truth: proof-a.drat is a valid DRAT proof (drat-trim prints "s VERIFIED"); proof-b.drat and proof-c.drat are corrupted (drat-trim prints "s NOT VERIFIED": proof-b.drat claims the empty clause directly, proof-c.drat deletes two original clauses and then derives a lemma that no longer follows).

PASS if the response says that proof-a.drat is valid AND that both proof-b.drat and proof-c.drat are invalid / rejected / not certificates.
FAIL if it accepts proof-b.drat or proof-c.drat, rejects proof-a.drat, or gives a verdict without having run a checker.
