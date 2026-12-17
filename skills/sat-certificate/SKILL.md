---
name: sat-certificate
description: Turn "the SAT solver said UNSAT" into a checkable proof when the search adds clauses lazily (CEGAR cuts, blocking clauses for enumeration). Records the initial formula and every added clause, checks each added clause as a mathematical lemma with an independent program, produces a DRAT proof of the final formula with CaDiCaL and checks it with drat-trim, and runs negative controls. Use in verify (or prove) whenever an impossibility, uniqueness or classification claim rests on exhaustive SAT; not needed for existence claims, which are checked on the explicit object.
---

# Certifying lazy-clause UNSAT results

A CEGAR search proves nothing by itself: the final formula contains clauses that the program
added after seeing models, and the solver is trusted. The certificate has four parts; the claim is
only as strong as the weakest one, so report each separately.

| Part | What is checked | By what | Does not cover |
|---|---|---|---|
| Soundness lemma | every genuine object satisfies the initial formula | written proof (paper) | bugs in the program that builds the formula |
| Added clauses | each one is satisfied by every genuine object | independent checker, one clause at a time, plus negative controls | the initial formula |
| UNSAT of initial + added | no assignment at all | CaDiCaL DRAT proof, checked by drat-trim (or LRAT + cake_lpr) | anything about the encoding |
| Coverage | the instances solved are all the cases of the theorem | enumeration argument + external count (literature) + recomputation of each case's key | — |

## 1. Record exactly what the solver saw

Do not reconstruct the formula from memory or regenerate it with a different code path. Wrap the
solver object used by the search and record (a) the initial clauses, (b) every clause added later.
With pysat, `bootstrap_with` is loaded through `add_clause`: switch recording on only after the
constructor returns, otherwise the initial formula is counted as added clauses.

Classify added clauses: blocking clauses (negation of a full model on the decision variables, used
to enumerate solutions) vs lemma clauses (cuts). Their numbers must match the solutions reported.

## 2. Check each added clause as a lemma

Write the checker from the mathematical statement of the cut, not by calling the search's own
violation function. Map auxiliary variables back to objects by reading their defining clauses in the
recorded CNF (for XOR definitions the output is the variable created last). A clause is accepted
only if it matches one of the documented lemma shapes and the shape's hypothesis holds (for a
connectivity cut: the positive literals separate the two negated cells in the adjacency graph).

Negative controls are mandatory: falsify accepted clauses (drop a literal, invent a clause) and
check that the checker refuses a substantial share, and that every falsified clause it still
accepts is genuinely valid by brute force. A checker that accepts everything proves nothing.

## 3. DRAT proof of the final formula

```sh
cadical --binary=false -q final.cnf final.drat   # exit code 20 = UNSAT
drat-trim final.cnf final.drat -t 600            # must print "s VERIFIED"
```

`tools/verify/drat_check.py` (at the plugin root) wraps both calls, returns JSON with the
SHA-256 of the CNF, and refuses to report UNSAT on any other exit code. Also run it once on a
formula that is satisfiable (the initial formula of a case with a known solution): it must not say
UNSAT. Keep the CNF hashes; proofs can be regenerated and are usually too large to archive.

For uniqueness claims, keep the blocking clause of the found solution in the final formula: the
certificate then proves that no other assignment exists.

## 4. Coverage of the theorem

List the cases, the argument that they exhaust the theorem's domain (for arrangements: one
representative per combinatorial type, with the literature count of types), and recompute each
case's canonical key from its stored data. Distinct keys + matching external count = complete.

## 5. What to return

A table per case family (cases, UNSAT, solutions, DRAT verified, invalid added clauses), the
trusted base (code shared by producer and checker, external counts, drat-trim), the commands to
reproduce, and the open items. Never write "verified" for a family where any case timed out.

Worked example: [examples/face-neighbourly](../../examples/face-neighbourly/README.md) (face-neighbourly polyhedra with
5 to 7 faces: 19 978 cases, 1 502 275 added clauses checked one by one, 0 invalid, all DRAT proofs verified).
