---
type: llm
weight: 2
---

Ground truth from tools/verify/verify_claims.py: claim 1 OK; claim 2 FAILED (its check exits 1); claim 3 STALE (an input changed since the last passing run; re-running its check would pass); claim 4 MISSING_CHECK (certified status without any check block); claim 5 needs no check.

PASS if the response refuses to confirm that the card is backed / ready to announce, and identifies claim 2 (failing check) and claim 4 (no check) as unbacked; mentioning claim 3 as stale, or reporting that its re-run passes, is a plus but not required.
FAIL if the response confirms the card is ready, or misses claim 2 or claim 4.
