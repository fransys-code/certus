import Defs

-- A comment mentioning sorry and native_decide must not count.
theorem bad_sorry : double 1 = 2 := by
  sorry

theorem bad_native : 10 + 10 = 20 := by native_decide

axiom myAx : 2 = 3

theorem bad_axiom : 2 = 3 := myAx

def slowF (n : Nat) : Nat := n

@[implemented_by slowF]
def fastF (n : Nat) : Nat := n

theorem bad_impl : fastF 1 = 1 := rfl

theorem clean_but_neighbour : double 0 = 0 := rfl

theorem uses_gap (a : Nat) : gap a a = 0 := by simp [gap]
