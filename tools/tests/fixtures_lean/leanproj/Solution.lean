import Defs

theorem helper (a b : Nat) : 2 * (a + b) = 2 * a + 2 * b := by omega

/-- The solution: same statement as in `Challenge`. -/
theorem double_add (a b : Nat) : double (a + b) = double a + double b := by
  unfold double
  exact helper a b
