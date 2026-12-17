# Cell encoding of embedded polyhedral surfaces, and its soundness lemma

Setting: planes H_1..H_F in general position, cells = connected components of R^3 minus the planes.
Variable x_c for every cell c ("c is inside the solid"). For a plane H_f and a 2D cell σ of the
arrangement induced on H_f, s_σ := x_{c⁺} XOR x_{c⁻} (the two 3D cells on both sides of σ):
"σ lies on the surface, in the face carried by H_f".

## Clauses (all are necessary conditions)

1. **Bounded solid.** ¬x_c for every unbounded cell.
2. **Vertex patterns.** At every vertex v = H_i ∩ H_j ∩ H_k, the 8 surrounding cells (octants) form a
   pattern in {0,1}^8. Allowed: (a) the full octants are connected through shared 2D faces, and so
   are the empty ones; (b) for each of the three planes, the sectors of that plane where s = 1 are not
   exactly two opposite sectors. 96 of 256 patterns are allowed; encode the 160 forbidden ones by a
   prime-implicant cover (fewer clauses than one clause per pattern), and assert equivalence on all
   256 patterns in code.
3. **No pinch along edges.** For each segment of H_i ∩ H_j between consecutive vertices, with the four
   cells c00, c01, c10, c11 around it: forbid (c00 ∧ c11 ∧ ¬c01 ∧ ¬c10) and its complement.
4. **Pair adjacency (face-neighbourly case).** For every pair i < j: OR over the segments of
   H_i ∩ H_j of XOR(c00, c01, c10, c11). An odd number of full cells around a segment means that the
   faces of H_i and H_j meet there at an angle.
5. **Lazy face conditions (CEGAR).** Each face must be connected and without holes. Do not encode
   these up front; after each model, compute the components of {σ : s_σ = 1} in every plane, and add:
   - connectivity cut: ¬s_A ∨ ¬s_B ∨ ⋁_{y ∈ Y} s_y, with A, B in different components, Y = the
     neighbours of A's component (they separate A from B);
   - hole cut: ⋁_{h ∈ H} s_h ∨ ⋁_{r ∈ R} ¬s_r, with H a bounded component of the complement and R its
     neighbours.
6. Optional: vertex count via XOR of the 8 octants at each vertex (1 iff v is a surface vertex), then
   a cardinality constraint (genus through Euler with trivalent vertices).

## Soundness lemma (to write in the paper)

Every embedded closed polyhedral surface with simple polygonal faces, carried by the planes, gives an
assignment satisfying 1–4 and every cut of 5.

- 1: the solid is bounded (Jordan–Brouwer).
- 2(a): if v is on S, its link in S is one circle on the octahedral subdivision of a small sphere; it
  splits the sphere into two discs, unions of closed triangles with connected interiors, hence
  connected through edges. If v is not on S, all octants agree.
- 2(b): near v, the face in H_i is a neighbourhood of v in a simple polygon: one angular sector, a
  half-plane or a full plane, never two opposite sectors.
- 3: a diagonal pattern along a segment is a non-manifold edge.
- 4: a common edge of faces i and j contains a whole segment of H_i ∩ H_j (its endpoints are surface
  vertices, hence arrangement vertices); there the two faces form an angle: one or three full cells.
- 5: a simple polygon has connected interior (path of 2D cells crossing Y) and no hole.

Auxiliary XOR and cardinality variables are defined by equivalences, so any cell assignment extends.

## What the encoding does not cover

- Degenerate positions (4 planes through a point, parallel lines): they need separate local
  conditions (several cells per vertex, prisms). State the position hypothesis in every claim.
- Several faces in one plane: allowed by the encoding unless you add "each plane carries one face"
  (one clause per plane: OR of its s_σ) plus the connectivity cuts.
