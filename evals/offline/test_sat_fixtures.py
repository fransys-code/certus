#!/usr/bin/env python3
"""Deterministic part of the sat-certificate eval (no model call).

Checks the fixtures of evals/certificates/sat-corrupt-drat with drat-trim: the formula is UNSAT,
the valid proof is VERIFIED, and each corrupted proof is rejected. Without drat-trim (PATH or
$DRATTRIM) the drat-trim tests are skipped with a message; the brute-force UNSAT test always runs.

Run: python3 -m unittest discover -s evals/offline -v   (from the plugin root)
"""
import itertools
import os
import shutil
import subprocess
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
FIX = os.path.join(os.path.dirname(HERE), "certificates", "sat-corrupt-drat", "fixtures")
CNF = os.path.join(FIX, "formula.cnf")
DRAT_TRIM = os.environ.get("DRATTRIM") or shutil.which("drat-trim")


def clauses(path):
    out = []
    for line in open(path):
        line = line.strip()
        if not line or line[0] in "cp":
            continue
        lits = [int(x) for x in line.split()]
        assert lits[-1] == 0
        out.append(lits[:-1])
    return out


def drat_trim(proof):
    r = subprocess.run([DRAT_TRIM, CNF, os.path.join(FIX, proof), "-t", "30"],
                       capture_output=True, text=True, timeout=60)
    verdicts = [l.strip() for l in r.stdout.splitlines() if l.startswith("s ")]
    return r.returncode, verdicts


class FormulaTest(unittest.TestCase):
    def test_formula_is_unsat_by_brute_force(self):
        cls = clauses(CNF)
        n = max(abs(l) for c in cls for l in c)
        for bits in itertools.product([False, True], repeat=n):
            sat = all(any(bits[abs(l) - 1] == (l > 0) for l in c) for c in cls)
            self.assertFalse(sat, "assignment %r satisfies the formula" % (bits,))


@unittest.skipUnless(DRAT_TRIM, "drat-trim not found (PATH or $DRATTRIM): DRAT checks skipped")
class DratTrimTest(unittest.TestCase):
    def test_valid_proof_is_verified(self):
        code, verdicts = drat_trim("valid.proof")
        self.assertEqual(verdicts, ["s VERIFIED"])
        self.assertEqual(code, 0)

    def test_corrupted_proofs_are_rejected(self):
        for proof in ("corrupt-empty.proof", "corrupt-deletion.proof"):
            with self.subTest(proof=proof):
                code, verdicts = drat_trim(proof)
                self.assertNotIn("s VERIFIED", verdicts)
                self.assertNotEqual(code, 0)


if __name__ == "__main__":
    unittest.main()
