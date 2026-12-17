#!/usr/bin/env python3
"""Tests for tools/verify/lean_check.py, hooks/protect_frozen.py and the `Lean (faithful)` rules of
tools/verify/verify_claims.py.

Run: python3 -m unittest discover -s tools/tests   (from the plugin root)

The Lean tests build a tiny dependency-free Lake project (fixtures_lean/leanproj, no Mathlib) and are
skipped when `lake` or the leanprover/lean4:v4.37.0 toolchain is not installed.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
TOOL = os.path.join(ROOT, "tools", "verify", "lean_check.py")
HOOK = os.path.join(ROOT, "hooks", "protect_frozen.py")
LEANPROJ = os.path.join(HERE, "fixtures_lean", "leanproj")
sys.path.insert(0, os.path.join(ROOT, "tools", "verify"))
import lean_check  # noqa: E402
import verify_claims  # noqa: E402


def write(p, text):
    os.makedirs(os.path.dirname(p) or ".", exist_ok=True)
    with open(p, "w") as f:
        f.write(text)


def read(p):
    with open(p) as f:
        return f.read()


ROWS_OK = {
    "quantifiers": ("OK", "same"),
    "parameters": ("OK", "no extra hypothesis"),
    "junk-values": ("N/A", "no division, no ℕ subtraction"),
    "coercions": ("N/A", "none"),
    "conventions": ("OK", "ℕ contains 0 in both"),
    "definitions": ("OK", "double n = 2n as in the paper"),
    "core": ("OK", "main theorem"),
    "satisfiable": ("OK", "witness: a = b = 0"),
    "strength": ("OK", "equality, as used"),
    "boundary": ("OK", "a = 0 checked"),
}


def fidelity_report(rows=None, verdict="FAITHFUL", stmt="Challenge.lean", sha=None):
    rows = dict(ROWS_OK, **(rows or {}))
    lines = ["# Fidelity audit: test", "", "Verdict: %s" % verdict,
             "Lean statement file: %s" % stmt, "Lean statement sha256: %s" % (sha or "MISSING"),
             "Declarations: double_add", "",
             "| Item | Paper | Lean | Result | Note |", "|---|---|---|---|---|"]
    for k, (r, note) in rows.items():
        if r is None:
            continue
        lines.append("| %s | p | l | %s | %s |" % (k, r, note))
    return "\n".join(lines) + "\n"


class PureFunctions(unittest.TestCase):
    def test_parse_version(self):
        self.assertEqual(lean_check.parse_version(
            "Lean (version 4.37.0, x86_64-unknown-linux-gnu, commit 8ace68f, Release)"), (4, 37, 0))
        self.assertEqual(lean_check.parse_version("leanprover/lean4:v4.32.1"), (4, 32, 1))
        self.assertEqual(lean_check.parse_version("v4.35.0-rc2"), (4, 35, 0))
        self.assertIsNone(lean_check.parse_version("no version here"))
        self.assertLess(lean_check.parse_version("v4.32.1"), lean_check.parse_version(lean_check.MIN_LEAN))

    def test_strip_comments_and_strings(self):
        src = 'theorem t : True := by\n  -- sorry here\n  /- nested /- sorry -/ still -/ trivial\n#eval "sorry"\n'
        clean = lean_check.strip_lean_comments(src)
        self.assertNotIn("sorry", clean)
        self.assertEqual(clean.count("\n"), src.count("\n"))
        self.assertIn("trivial", clean)

    def test_scan_source(self):
        src = ("theorem a : 1 = 1 := by sorry\n"
               "theorem b : 2 = 2 := by native_decide\n"
               "axiom bad : False\n"
               "@[implemented_by f] def g := 1\n"
               "@[extern \"c_fn\"] opaque h : Nat\n"
               "theorem c : 3 = 3 := by decide +native\n"
               "-- admit in a comment\n"
               "theorem axioms_ok : True := trivial\n"
               "set_option debug.skipKernelTC true\n")
        labels = [(l, lab) for l, lab, _ in lean_check.scan_source(src)]
        self.assertIn((1, "sorry"), labels)
        self.assertIn((2, "native_decide"), labels)
        self.assertIn((3, "axiom"), labels)
        self.assertIn((4, "implemented_by"), labels)
        self.assertIn((5, "extern"), labels)
        self.assertIn((6, "decide +native"), labels)
        self.assertIn((9, "skipKernelTC"), labels)
        self.assertFalse([x for x in labels if x[0] in (7, 8)])
        self.assertEqual([l for l, _, _ in lean_check.scan_source(src, lines=(2, 3))], [2, 3])

    def test_analyse_decl(self):
        allowed = set(lean_check.STANDARD_AXIOMS)
        d = {"name": "t", "axioms": ["propext", "sorryAx", "t._native.native_decide.ax_1_1", "myAx"],
             "dependencies": [{"name": "f", "module": "M", "line": 1, "end_line": 1, "kind": "def",
                               "implemented_by": "g", "extern": False, "csimp": True}]}
        probs = lean_check.analyse_decl(d, allowed, {"M": "def f := 1\n"})
        text = " ".join(probs)
        for word in ("sorry", "native_decide", "myAx", "implemented_by", "csimp"):
            self.assertIn(word, text)
        clean = {"name": "u", "axioms": ["propext", "Quot.sound"], "dependencies": []}
        self.assertEqual(lean_check.analyse_decl(clean, allowed, {}), [])

    def test_forbidden_axioms_even_if_allowed(self):
        for ax in ("sorryAx", "Lean.ofReduceBool", "Lean.ofReduceNat", "Foo._native_decide_ax_1"):
            d = {"name": "t", "axioms": [ax], "dependencies": []}
            self.assertTrue(lean_check.analyse_decl(d, set(lean_check.STANDARD_AXIOMS) | {ax}, {}), ax)

    def test_meta_file_quotes_names(self):
        text = lean_check.build_meta(["Solution"], ["Foo.bar", "weird-name"], ["Solution"])
        self.assertIn("import Solution", text)
        self.assertIn("`Foo.bar", text)
        self.assertIn("`«weird-name»", text)

    def test_unsafe_names_refused(self):
        for bad in ("a»\n#eval 1", "x`y", "a b", "a..b", ""):
            with self.assertRaises(ValueError):
                lean_check.build_meta(["Solution"], [bad], ["Solution"])

    def test_forged_json_block_refused(self):
        good = "CERTUS-JSON-BEGIN-n1\n[]\nCERTUS-JSON-END-n1\n"
        self.assertEqual(lean_check.parse_meta_output(good, "n1"), [])
        self.assertIsNone(lean_check.parse_meta_output(good + good, "n1"))
        self.assertIsNone(lean_check.parse_meta_output(good, "other"))


class FidelityRules(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="certus-fid-")
        self.stmt = os.path.join(self.dir, "Challenge.lean")
        write(self.stmt, "theorem double_add : True := sorry\n")
        self.sha = lean_check.sha256_file(self.stmt)
        self.report = os.path.join(self.dir, "FIDELITY.md")

    def tearDown(self):
        shutil.rmtree(self.dir)

    def run_report(self, **kw):
        kw.setdefault("sha", self.sha)
        write(self.report, fidelity_report(**kw))
        return lean_check.check_fidelity_file(self.report)

    def test_faithful(self):
        r = self.run_report()
        self.assertEqual(r["verdict"], "FAITHFUL")
        self.assertTrue(r["ok"], r["problems"])

    def test_reservation_on_minor_item(self):
        r = self.run_report(rows={"conventions": ("RESERVATION", "Lean indexes from 0, paper from 1")},
                            verdict="FAITHFUL_WITH_RESERVATIONS")
        self.assertEqual(r["verdict"], "FAITHFUL_WITH_RESERVATIONS")
        self.assertFalse(r["ok"])  # only FAITHFUL backs `Lean (faithful)`

    def test_reservation_on_critical_item_is_fail(self):
        r = self.run_report(rows={"core": ("RESERVATION", "corollary only")}, verdict="UNFAITHFUL")
        self.assertEqual(r["verdict"], "UNFAITHFUL")

    def test_missing_row_and_bad_na(self):
        self.assertEqual(self.run_report(rows={"boundary": (None, "")})["verdict"], "UNFAITHFUL")
        self.assertEqual(self.run_report(rows={"core": ("N/A", "n/a")})["verdict"], "UNFAITHFUL")

    def test_satisfiable_needs_witness(self):
        r = self.run_report(rows={"satisfiable": ("OK", "clearly satisfiable")})
        self.assertEqual(r["verdict"], "UNFAITHFUL")
        self.assertFalse(r["ok"])

    def test_stated_verdict_must_match(self):
        r = self.run_report(rows={"strength": ("FAIL", "∃ instead of ∃!")}, verdict="FAITHFUL")
        self.assertEqual(r["verdict"], "UNFAITHFUL")
        self.assertFalse(r["ok"])
        self.assertTrue(any("stated verdict" in p for p in r["problems"]))

    def test_statement_changed_after_audit(self):
        self.run_report()
        with open(self.stmt, "a") as f:
            f.write("-- edited\n")
        r = lean_check.check_fidelity_file(self.report)
        self.assertFalse(r["ok"])
        self.assertTrue(any("changed since the audit" in p for p in r["problems"]))

    def test_cli(self):
        self.run_report()
        p = subprocess.run([sys.executable, TOOL, "fidelity", self.report], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stdout)
        self.run_report(rows={"core": ("FAIL", "lemma only")}, verdict="UNFAITHFUL")
        p = subprocess.run([sys.executable, TOOL, "fidelity", self.report], capture_output=True, text=True)
        self.assertEqual(p.returncode, 1, p.stdout)


class FreezeAndHook(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="certus-frz-")
        write(os.path.join(self.dir, "CLAIM.md"), "<!-- certus -->\n# Claim\n")
        self.spec = os.path.join(self.dir, "lean", "Challenge.lean")
        write(self.spec, "theorem t : True := sorry\n")
        write(os.path.join(self.dir, "lean", "Solution.lean"), "theorem t : True := trivial\n")

    def tearDown(self):
        shutil.rmtree(self.dir)

    def freeze(self):
        p = subprocess.run([sys.executable, TOOL, "freeze", self.spec, "--by", "A. Human", "--root", self.dir],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)

    def hook(self, tool, path, env=None, cwd=None):
        e = dict(os.environ)
        e.pop("CERTUS_ALLOW_SPEC_EDIT", None)
        e.update(env or {})
        payload = {"session_id": "s", "hook_event_name": "PreToolUse", "cwd": cwd or self.dir,
                   "tool_name": tool, "tool_input": {"file_path": path, "content": "x"},
                   "tool_use_id": "toolu_1"}
        r = subprocess.run([sys.executable, HOOK], input=json.dumps(payload), capture_output=True,
                           text=True, env=e)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout) if r.stdout.strip() else None

    def test_freeze_and_verify(self):
        self.freeze()
        fp = os.path.join(self.dir, ".certus", "frozen-specs")
        self.assertEqual(lean_check.check_frozen(fp), [("lean/Challenge.lean", "OK")])
        self.assertIn("A. Human", read(fp))
        with open(self.spec, "a") as f:
            f.write("-- changed through Bash\n")
        self.assertEqual(lean_check.check_frozen(fp), [("lean/Challenge.lean", "CHANGED")])
        p = subprocess.run([sys.executable, TOOL, "frozen", "--root", self.dir], capture_output=True, text=True)
        self.assertEqual(p.returncode, 1)
        # sha256sum-compatible format
        self.assertEqual(lean_check.find_frozen(os.path.join(self.dir, "lean")), fp)

    def test_hook_denies_frozen_file(self):
        self.freeze()
        for tool in ("Edit", "Write"):
            out = self.hook(tool, self.spec)
            hso = out["hookSpecificOutput"]
            self.assertEqual(hso["hookEventName"], "PreToolUse")
            self.assertEqual(hso["permissionDecision"], "deny")
            self.assertIn("frozen", hso["permissionDecisionReason"])

    def test_hook_protects_the_list_itself(self):
        self.freeze()
        out = self.hook("Edit", os.path.join(self.dir, ".certus", "frozen-specs"))
        self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_hook_protects_the_whole_certus_dir(self):
        # claims.lock and any future trust file, even before they exist
        out = self.hook("Write", os.path.join(self.dir, ".certus", "claims.lock"))
        self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_hook_covers_multiedit_and_notebookedit(self):
        self.freeze()
        out = self.hook("MultiEdit", self.spec)
        self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "deny")
        out = self.hook("NotebookEdit", os.path.join(self.dir, ".certus", "x.ipynb"))
        self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_hook_still_on_when_marker_removed(self):
        self.freeze()
        write(os.path.join(self.dir, "CLAIM.md"), "# marker removed\n")
        out = self.hook("Edit", self.spec)
        self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_hook_allows_other_files_and_other_tools(self):
        self.freeze()
        self.assertIsNone(self.hook("Edit", os.path.join(self.dir, "lean", "Solution.lean")))
        self.assertIsNone(self.hook("Read", self.spec))

    def test_hook_silent_outside_certus_or_with_escape(self):
        self.freeze()
        self.assertIsNone(self.hook("Edit", self.spec, env={"CERTUS_ALLOW_SPEC_EDIT": "1"}))
        # outside Certus: no marker and no frozen list
        os.remove(os.path.join(self.dir, ".certus", "frozen-specs"))
        write(os.path.join(self.dir, "CLAIM.md"), "# Claim without marker\n")
        self.assertIsNone(self.hook("Edit", self.spec))

    def test_hook_without_frozen_list(self):
        self.assertIsNone(self.hook("Write", self.spec))

    def test_hook_bad_input(self):
        r = subprocess.run([sys.executable, HOOK], input="not json", capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stdout), (0, ""))


class VerifyClaimsFaithful(unittest.TestCase):
    """`Lean (faithful)` in CLAIM.md: lean_check in the command + a FAITHFUL fidelity report."""

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="certus-vcf-")
        write(os.path.join(self.dir, "lean", "Challenge.lean"), "theorem t : True := sorry\n")
        self.sha = lean_check.sha256_file(os.path.join(self.dir, "lean", "Challenge.lean"))
        # a stand-in for lean_check (the real one is exercised in LeanProject below)
        write(os.path.join(self.dir, "stub", "lean_check.py"), "import sys; sys.exit(0)\n")
        self.claim = os.path.join(self.dir, "CLAIM.md")
        self._trusted = verify_claims.TRUSTED_LEAN_CHECK
        verify_claims.TRUSTED_LEAN_CHECK = os.path.join(self.dir, "stub", "lean_check.py")

    def tearDown(self):
        verify_claims.TRUSTED_LEAN_CHECK = self._trusted
        shutil.rmtree(self.dir)

    def card(self, block_extra="fidelity: FIDELITY.md", check="python3 stub/lean_check.py check lean"):
        write(self.claim, "<!-- certus -->\n# Claim\n\n## Claims and status\n"
              "| # | Claim | Status | Evidence | Checked by | Date |\n|---|---|---|---|---|---|\n"
              "| 1 | main theorem | Lean (faithful) | lean/ | test | 2026-12-17 |\n\n"
              "## Checks\n\n```certus-check\nid: 1\ncheck: %s\ninputs: lean/Challenge.lean\n%s\n```\n"
              % (check, block_extra))

    def verdict(self, run=True):
        rep = verify_claims.verify(self.claim, run=run)
        return rep["results"][0]

    def test_ok_and_stale_when_report_changes(self):
        write(os.path.join(self.dir, "FIDELITY.md"), fidelity_report(stmt="lean/Challenge.lean", sha=self.sha))
        self.card()
        r = self.verdict()
        self.assertEqual(r["verdict"], "OK", r["detail"])
        lock = json.loads(read(os.path.join(self.dir, ".certus", "claims.lock")))
        self.assertIn("FIDELITY.md", lock["claims"]["1"]["inputs"])
        with open(os.path.join(self.dir, "FIDELITY.md"), "a") as f:
            f.write("\nlate note\n")
        self.assertEqual(self.verdict(run=False)["verdict"], "STALE")

    def test_weakening_options_must_be_declared(self):
        write(os.path.join(self.dir, "FIDELITY.md"), fidelity_report(stmt="lean/Challenge.lean", sha=self.sha))
        self.card(check="python3 stub/lean_check.py check lean --allow-axiom sorryAx")
        self.assertEqual(self.verdict()["verdict"], "BAD_CHECK")
        self.card(check="python3 stub/lean_check.py check lean --no-comparator",
                  block_extra="fidelity: FIDELITY.md\nlean-options: --no-comparator")
        self.assertEqual(self.verdict()["verdict"], "OK")

    def test_missing_fidelity(self):
        self.card(block_extra="")
        self.assertEqual(self.verdict()["verdict"], "MISSING_FIDELITY")

    def test_check_must_run_lean_check(self):
        write(os.path.join(self.dir, "FIDELITY.md"), fidelity_report(stmt="lean/Challenge.lean", sha=self.sha))
        for decoy in ("true", "true # lean_check", "python3 stub/lean_check.py check lean; true",
                      "python3 stub/lean_check.py check lean && echo ok", "python3 other.py lean_check.py check",
                      "python3 lean_check.py check lean", "python3 other/lean_check.py check lean",
                      "PYTHONPATH=x python3 stub/lean_check.py check lean"):
            self.card(check=decoy)
            self.assertEqual(self.verdict()["verdict"], "BAD_CHECK", decoy)
        # a look-alike lean_check.py inside the project is not the plugin's checker
        write(os.path.join(self.dir, "other", "lean_check.py"), "import sys; sys.exit(0)\n")
        self.card(check="python3 other/lean_check.py check lean")
        self.assertEqual(self.verdict()["verdict"], "BAD_CHECK")

    def test_not_faithful(self):
        write(os.path.join(self.dir, "FIDELITY.md"), fidelity_report(
            rows={"core": ("FAIL", "corollary")}, verdict="UNFAITHFUL", stmt="lean/Challenge.lean", sha=self.sha))
        self.card()
        r = self.verdict(run=False)
        self.assertEqual(r["verdict"], "NOT_FAITHFUL")
        rep = verify_claims.verify(self.claim, run=False)
        self.assertFalse(rep["ok"])

    def test_statement_edited_after_audit(self):
        write(os.path.join(self.dir, "FIDELITY.md"), fidelity_report(stmt="lean/Challenge.lean", sha=self.sha))
        self.card()
        with open(os.path.join(self.dir, "lean", "Challenge.lean"), "a") as f:
            f.write("-- weakened\n")
        self.assertEqual(self.verdict()["verdict"], "NOT_FAITHFUL")


def lean_available():
    if not shutil.which("lake"):
        return False
    try:
        p = subprocess.run(["lake", "+leanprover/lean4:v4.37.0", "--version"], capture_output=True,
                           text=True, timeout=120)
        return p.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


@unittest.skipUnless(lean_available(), "lake / leanprover/lean4:v4.37.0 not installed")
class LeanProject(unittest.TestCase):
    """End to end on fixtures_lean/leanproj (no Mathlib): built once, then inspected."""

    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.mkdtemp(prefix="certus-lean-")
        cls.proj = os.path.join(cls.dir, "lean")
        shutil.copytree(LEANPROJ, cls.proj, ignore=shutil.ignore_patterns(".lake"))
        p = subprocess.run(["lake", "build"], cwd=cls.proj, capture_output=True, text=True, timeout=900)
        if p.returncode != 0:
            raise unittest.SkipTest("fixture does not build: " + p.stdout[-500:] + p.stderr[-500:])

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.dir)

    def check(self, *args):
        p = subprocess.run([sys.executable, TOOL, "check", "--project", self.proj, "--no-build", "--json"]
                           + list(args), capture_output=True, text=True, timeout=900)
        rep = json.loads(p.stdout) if p.stdout.strip() else {}
        return p.returncode, rep

    def steps(self, rep):
        return {s["step"]: s["status"] for s in rep["steps"]}

    def test_clean_solution(self):
        audit = os.path.join(self.dir, "AUDIT.md")
        code, rep = self.check("--decl", "Solution:double_add", "--challenge-module", "Challenge",
                               "--audit-out", audit)
        st = self.steps(rep)
        self.assertEqual(code, 0, json.dumps(rep["steps"], indent=1))
        self.assertEqual(st["toolchain"], "PASS")
        self.assertEqual(st["decl double_add"], "PASS")
        self.assertEqual(st["challenge"], "PASS")
        self.assertEqual(st["comparator"], "SKIPPED")  # no comparator.json in the fixture
        self.assertEqual(st["project scan"], "WARN")   # Challenge.lean and Bad.lean contain sorry
        d = rep["declarations"][0]
        self.assertIn("double (a + b) = double a + double b", d["statement"])
        self.assertEqual([x["name"] for x in d["statement_definitions"]], ["double"])
        packet = read(audit)
        self.assertIn("def double", packet)
        self.assertNotIn("helper", packet)  # the proof's lemma never reaches the auditor
        self.assertNotIn("unfold", packet)

    def test_escape_hatches_refused(self):
        code, rep = self.check("--decl", "Bad:bad_sorry", "--decl", "bad_native", "--decl", "bad_axiom",
                               "--decl", "bad_impl", "--decl", "clean_but_neighbour")
        st = self.steps(rep)
        self.assertEqual(code, 1)
        for n in ("bad_sorry", "bad_native", "bad_axiom", "bad_impl"):
            self.assertEqual(st["decl " + n], "FAIL", n)
        self.assertEqual(st["decl clean_but_neighbour"], "PASS")
        probs = {d["name"]: " ".join(d["problems"]) for d in rep["declarations"]}
        self.assertIn("sorry", probs["bad_sorry"])
        self.assertIn("native_decide", probs["bad_native"])
        self.assertIn("myAx", probs["bad_axiom"])
        self.assertIn("implemented_by", probs["bad_impl"])

    def test_unknown_declaration(self):
        code, rep = self.check("--decl", "Solution:does_not_exist")
        self.assertEqual(code, 1)

    def test_min_version(self):
        code, rep = self.check("--decl", "Solution:double_add", "--min-lean", "99.0.0")
        self.assertEqual(code, 1)
        self.assertEqual(self.steps(rep)["toolchain"], "FAIL")

    def test_weakened_solution_statement_detected(self):
        sol = os.path.join(self.proj, "Solution.lean")
        orig = read(sol)
        try:
            write(sol, orig.replace("theorem double_add (a b : Nat) : double (a + b) = double a + double b := by\n"
                                    "  unfold double\n  exact helper a b",
                                    "theorem double_add (a b : Nat) : double (a + b) = double (a + b) := rfl"))
            subprocess.run(["lake", "build", "Solution"], cwd=self.proj, capture_output=True, timeout=900)
            code, rep = self.check("--decl", "Solution:double_add", "--challenge-module", "Challenge")
            self.assertEqual(code, 1)
            self.assertEqual(self.steps(rep)["challenge"], "FAIL")
        finally:
            write(sol, orig)
            subprocess.run(["lake", "build", "Solution"], cwd=self.proj, capture_output=True, timeout=900)

    def test_frozen_statement_changed(self):
        subprocess.run([sys.executable, TOOL, "freeze", os.path.join(self.proj, "Challenge.lean"),
                        "--by", "tester", "--root", self.dir], check=True, capture_output=True)
        try:
            code, rep = self.check("--decl", "Solution:double_add")
            self.assertEqual(self.steps(rep)["frozen"], "PASS")
            ch = os.path.join(self.proj, "Challenge.lean")
            orig = read(ch)
            write(ch, orig + "\n-- edited\n")
            try:
                code, rep = self.check("--decl", "Solution:double_add")
                self.assertEqual(code, 1)
                self.assertEqual(self.steps(rep)["frozen"], "FAIL")
            finally:
                write(ch, orig)
        finally:
            shutil.rmtree(os.path.join(self.dir, ".certus"))


if __name__ == "__main__":
    unittest.main()
