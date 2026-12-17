# Diagnostics from real runs (face-neighbourly polyhedra, Nov–Dec 2026)

| Observation | Wrong reading | Right reading / what to do |
|---|---|---|
| Solver TIMEOUT on some types | "no surface there" | Unknown. Report the types separately, rerun with a longer limit or the native solver, never merge into UNSAT. |
| UNSAT under a symmetry group G | "no such polyhedron with these planes" | Only "no G-invariant one". Rerun without symmetry before any general claim. |
| 12 planes in one orbit of the tetrahedral rotation group: 5·10^6 samples, 1104 types, no solution | "the tetrahedral family is dead" | Sampled types only; the family has many more types. |
| No genus 4, 5, 6 found with 12 faces | evidence the classical (exactly-one-edge, genus 6) problem is impossible | Non-exhaustive. The exactly-one-edge problem is dual to realizing a neighbourly triangulation and remains open; Schewe's non-realizability for the triangulations does not transfer to the dual. |
| Count of sampled projective classes stops growing | complete list | Compare with the literature count; for 8 elements the last class appeared after 82 rounds. |
| Solver reports a solution | a polyhedron exists | Only after extraction and two independent exact checks (embedding, simplicity of faces, closed orientable manifold, all pairs adjacent). |
| Recording the CEGAR loop through pysat | cuts recorded = clauses added after the solver was created | pysat loads bootstrap clauses through add_clause: start recording only after construction. |
| Recovering XOR definitions from CNF | any of the three variables can be the output | The 4 clauses of a⊕b⊕c=0 are symmetric; the output is the variable created last (largest index). |
| An independent cut checker accepts every cut | it works | Run negative controls: falsified cuts must be refused (here 457 of 647), and any accepted falsified cut must be re-checked by brute force (0 wrong). |
