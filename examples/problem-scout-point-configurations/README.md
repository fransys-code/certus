# Example: problem-scout run on point configurations (2026-12-16)

One scout agent proposed 12 problems; four skeptical verifiers reopened every source, searched for
work from the last months and corrected the fiches. Feasibility = new result in a few days on ~40
cores. Scores out of 10. Sources checked on 2026-12-16; re-check before any public claim.

| Rank | Problem | What would be new | Feas. | Interest | Verifier verdict |
|---|---|---|---|---|---|
| 1 | Bichromatic Erdős–Szekeres (Koshelev–Koshka, arXiv:2604.20120) | geometric realization of a 20-point signotope for h(4,0;4,3), or a DRAT certificate for hnc(4,0;4,0)=26 | 7 | 5 | corrected |
| 2 | Gardner's minimal no-three-in-line (OEIS A277433) | a(13): exclude maximal sets of 10 and 11 points in 13×13 | 6 | 6 | confirmed |
| 3 | No isosceles trapezoid, no four on a line (A399894) | a(11) ∈ {24, 25, 26} | 6 | 5 | confirmed |
| 4 | No four concyclic, no four on a line — Erdős–Purdy (A395821) | a(11) ∈ [21, 26] | 4 | 6 | corrected |
| 5 | Grid subsets with distinct distances (A335232, A193838) | A335232(17), then A193838(15) | 6 | 4 | confirmed |
| 6 | Orchard, 3-point lines (A003035) | independent certification of a(15)=31 (forum computation, unreviewed) | 3 | 7 | corrected |
| 7 | No four coplanar in n×n×n (A280537) | exhaustive proof of a(7)=18 | 4 | 5 | corrected |
| 8 | Minimum number of empty triangles (A063541) | a(14) | 3 | 5 | corrected |
| 9 | Orchard, 4-point lines (A006065) | re-certify a(19)=20 | 5 | 5 | corrected |
| 10 | No-three-in-line, 2n points | n = 75, 77, 79, 81+ (all n ≤ 74 done) | 2 | 6 | corrected, crowded |
| 11 | Equiangular lines N(18..20) | superseded by two December 2026 papers | 3 | 6 | superseded |
| 12 | Rectilinear crossing number of K₂₈ (A014540) | 7233 or 7234; AlphaEvolve failed (arXiv:2612.20719) | 1 | 7 | out of reach |

## What the skeptical pass changed

- 5 of 12 fiches had a wrong or outdated key fact: a target already reached (no-three-in-line solved up
  to n = 74, not 60), a wrong upper bound (29, not 31), an "open question" that the paper itself had
  settled (h(6,5) = 17), a credit attributed to the wrong person, a "public SAT encoding" that was
  only a backtracking program for n ≤ 6.
- Two candidates fell to work published in the previous two weeks (equiangular lines, crossing
  number of K₂₈). Recency checks are not optional since AI labs publish results in batches.
- The best item (rank 1) became attractive only after reading the paper: its gaps are geometric
  realizations, and none of its UNSAT results has a proof certificate — a natural target for the
  certification skills.
