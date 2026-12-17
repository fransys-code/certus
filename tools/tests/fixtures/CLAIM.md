<!-- certus -->
# Claim: test fixture for verify_claims

## Statement
Toy statement used by tools/tests/test_verify_claims.py.

## Claims and status
| # | Claim (lemma / part) | Status | Evidence | Checked by | Date |
|---|---|---|---|---|---|
| 1 | The data file has the expected checksum line | computed (certified) | data/good.txt | test | 2026-12-17 |
| 2 | A check that fails | computed (certified) | data/bad.txt | test | 2026-12-17 |
| 3 | A check whose input will change | Lean (compiles) | data/stale.txt | test | 2026-12-17 |
| 4 | Certified without any check block | computed (certified) | — | test | 2026-12-17 |
| 5 | Proved by hand, no machine check needed | proved (hand) | PROOF.md | test | 2026-12-17 |

## Checks (machine-readable)

```certus-check
id: 1
check: python3 check_contains.py data/good.txt VALID
inputs: data/good.txt, check_contains.py
timeout: 30
```

```certus-check
id: 2
check: python3 check_contains.py data/bad.txt VALID
inputs: data/bad.txt, check_contains.py
```

```certus-check
id: 3
check: python3 check_contains.py data/stale.txt VALID
inputs: data/stale.txt, check_contains.py
```
