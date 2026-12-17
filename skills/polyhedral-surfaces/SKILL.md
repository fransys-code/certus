---
name: polyhedral-surfaces
description: Domain entry for polyhedral surfaces carried by plane arrangements in R^3 (face-neighbourly / Szilassi-type polyhedra, Császár-type realizations, toroidal polyhedra, minimal face counts per genus, non-convex polyhedral shapes). Explains how to turn "does a polyhedron with these properties exist" into an exact SAT instance on the cells of an arrangement, how to enumerate arrangements by combinatorial type (uniform oriented matroids), which reductions are lossless and which only search a subfamily, and how results go back to the original question. Impossibility and classification claims are then certified with sat-certificate.
---

# Polyhedral surfaces in plane arrangements

Read this when the task asks whether an embedded polyhedral surface with prescribed combinatorics
exists (all faces pairwise adjacent, given genus, given face count, every vertex on three faces…),
or asks for a classification of such surfaces with few faces. Do not use it for convex polytopes
(use linear programming / Steinitz-type tools) or for realizability of a fixed triangulation by
vertex coordinates (that is the dual, vertex-based problem: oriented matroid / Schewe-style
methods).

## 1. Write the task as an arrangement question

A closed embedded polyhedral surface whose faces lie in planes H_1..H_F is the boundary of a union
of closed bounded cells of the arrangement {H_i} (Jordan–Brouwer: every open cell avoids the
surface, so it is entirely inside or outside). Hence, for a FIXED arrangement, existence is a finite
Boolean question with one variable per bounded cell. Write down, before searching:

- the planes: exact rationals or integers, never floats;
- the position hypothesis: general position (every 3 planes meet in one point, no 4 concurrent, no
  parallel lines/planes) or an explicit list of allowed degeneracies;
- one face per plane or several; "share an edge" as at least one or exactly one;
- the symmetry group imposed, if any. A symmetric search only decides symmetric surfaces: say so
  in every claim it produces.

The encoding and the proof that every valid surface satisfies it are in
[references/encoding.md](references/encoding.md). Use it as the soundness lemma of any
impossibility claim; it has to be part of the written proof, not left implicit in code.

## 2. From one arrangement to all arrangements

The cell complex (cells, adjacencies, order of vertices on each line, bounded/unbounded) depends
only on the affine oriented matroid of the arrangement: the uniform rank-4 chirotope of the planes
plus the plane at infinity, with that element distinguished. Consequences:

- One exact representative per affine type suffices. Canonicalize chirotopes under relabelling,
  reorientation and global sign (affine: relabelling fixes the infinity element).
- Completeness of a list of types needs an external count. Known counts of uniform realizable
  rank-4 oriented matroids up to isomorphism: 1 (5 or 6 elements), 11 (7), 2604 of 2628 (8)
  [Fukuda–Miyata–Moriyama 2013]. Nine elements: not realistically enumerable this way; use sampling
  and state the claim as "among sampled types".
- Sampling random small-integer arrangements and keeping one representative per canonical key
  recovers these counts quickly (minutes for 8 elements with local replacement moves); stop only
  when the count matches the literature, otherwise the claim is "sampled", not "all".
- Each projective class gives N affine types (choice of the plane at infinity); deduplicate by the
  affine canonical key, then verify each stored realization against its key.

## 3. Strategies that worked, and when

| Goal | Method | Scope of the conclusion |
|---|---|---|
| Classify all surfaces with F ≤ 7 faces | all affine types (section 2) × SAT, enumerate all solutions | complete for general position |
| Find a large example (F = 12) | symmetric arrangements (orbits of a group acting freely on planes), GPU sampling of combinatorial types, SAT per type, then local search on generators minimizing missing adjacencies (MaxSAT) | existence only; certificate = exact data + independent checkers |
| Show "no example in this neighbourhood" | exhaustive types around the generators + UNSAT | only those types, only that symmetry |
| Bound the genus | add a cardinality constraint on the vertex XORs (V = 2E/3 for trivalent vertices, Euler) | same scope as the arrangement set |

Existence results need no solver trust: publish planes, vertices as triples of planes, face walks,
and verify with at least two independent exact checkers (face-by-face polygon intersection,
triangulation + triangle/triangle tests, CGAL exact kernel). Include known positive controls
(Szilassi, published 8-face examples) and negative controls (a self-intersecting realization, a
corrupted copy).

Impossibility results need the verify obligation of
[sat-certificate](../sat-certificate/SKILL.md): the solver's UNSAT is not a
proof, especially when connectivity and simple-connectedness of faces are added lazily.

## 4. Diagnostics from real runs

Read [references/failures.md](references/failures.md) before relaunching a large search. Short
version: timeouts are not UNSAT; a symmetric UNSAT says nothing about asymmetric surfaces; the
"exactly one common edge" version is a different (and much harder) problem from "at least one";
sampling counts of combinatorial types grow slowly, which is not evidence of completeness.

## 5. Reporting the result

Return the exact statement with its quantifiers (which arrangements, which symmetry, which
position hypothesis), the files that support it, the trusted base (code that both produced and
checked the data), and what remains open. A count of solved types is not progress unless it
closes a stated subfamily of the original question.

Worked example (complete, reproducible): the classification "no face-neighbourly polyhedron with
5 or 6 faces, Szilassi unique with 7, for planes in general position", with DRAT certificates for
all 19 978 affine types: see [examples/face-neighbourly](../../examples/face-neighbourly/README.md).
