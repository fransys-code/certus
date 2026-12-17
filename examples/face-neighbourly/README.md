# Knowledge: face-neighbourly polyhedra (case study, Nov–Dec 2026)

A polyhedron is face-neighbourly if every two faces share an edge. Known: tetrahedron (only convex
one), Szilassi 1977 (7 faces, torus), Mizhaev and Röst–Vígh 2026 (8 faces, genus 3, some pairs share
two collinear edges), Guerlez 2026 (two examples with 12 faces, genus 11, D2-symmetric). Open: 12 faces,
genus 6, every pair sharing exactly one edge (dual to the 59 neighbourly triangulations of the genus-6
surface with 12 vertices; Schewe 2010 showed those triangulations are not realizable, which does not
transfer to the dual problem).

Source repository (code, data, note, verifiers):
<https://github.com/fransys-code/face-neighborly-polyhedra>.

## Result certified with this plugin

**Proposition.** For face planes pairwise distinct and in general position, there is no
face-neighbourly polyhedron with 5 or 6 faces, and every one with 7 faces is combinatorially the
Szilassi polyhedron.

| Faces | Affine types | UNSAT | Unique solution | DRAT verified | Invalid added clauses |
|---|---|---|---|---|---|
| 5 | 1 | 1 | 0 | 1 | 0 |
| 6 | 43 | 43 | 0 | 43 | 0 |
| 7 | 19 934 | 19 919 | 15 (genus 1) | 19 934 | 0 |

- Coverage: 1, 11 and 2604 realizable uniform rank-4 oriented matroids on 6, 7, 8 elements
  (Fukuda–Miyata–Moriyama 2013); the 2604 stored arrangements are uniform with pairwise distinct
  canonical keys, and give exactly the 19 934 affine types, each realized by its stored planes.
- Seven faces: genus 1 forces E = 21, one edge per pair, so the dual map is K7 on the torus, which
  embeds uniquely: Szilassi. No classification of solutions is needed.
- Added clauses checked one by one: 1 502 275 (1 489 218 connectivity cuts, 13 057 hole cuts), 0 invalid.
- Runtime: 8 minutes on 14 cores for all certificates (CaDiCaL 2.x + drat-trim).
- Trusted base: the soundness lemma (encoding.md), the exact arrangement builder shared by solver and
  cut checker, the canonical-form code shared by enumeration and coverage check, the literature count,
  drat-trim.

Files in the source repository: `verification/certificats_petits/` (`certify_small.py`,
`controles.py`, `chaine_types.py`, `PREUVE.md`, `sorties/`).

## Open directions where the plugin applies

- 8 faces: 2604 projective classes give the 7-plane case; 8 planes need the 9-element classes
  (not enumerated; sampling only).
- Removing the general-position hypothesis (several planes through a vertex, parallel lines).
- Human proofs for 5 and 6 faces (formulas under 250 variables).
- The exactly-one-edge problem with 12 faces.
