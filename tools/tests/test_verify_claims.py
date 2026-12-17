#!/usr/bin/env python3
"""Tests for tools/verify/verify_claims.py and hooks/stop_verify.py.

Run: python3 -m unittest discover -s tools/tests   (from the plugin root)
  or python3 tools/tests/test_verify_claims.py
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
TOOL = os.path.join(ROOT, "tools", "verify", "verify_claims.py")
HOOK = os.path.join(ROOT, "hooks", "stop_verify.py")
sys.path.insert(0, os.path.join(ROOT, "tools", "verify"))
import verify_claims  # noqa: E402


def read(p):
    with open(p) as f:
        return f.read()


def write(p, text):
    with open(p, "w") as f:
        f.write(text)


class VerifyClaimsTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="certus-test-")
        shutil.copytree(os.path.join(HERE, "fixtures"), self.dir, dirs_exist_ok=True)
        self.claim = os.path.join(self.dir, "CLAIM.md")

    def tearDown(self):
        shutil.rmtree(self.dir)

    def verdicts(self, **kw):
        rep = verify_claims.verify(self.claim, **kw)
        return {r["id"]: r["verdict"] for r in rep["results"]}, rep

    def test_full_run(self):
        v, rep = self.verdicts(run=True)
        self.assertEqual(v["1"], "OK")
        self.assertEqual(v["2"], "FAILED")
        self.assertEqual(v["3"], "OK")
        self.assertEqual(v["4"], "MISSING_CHECK")
        self.assertEqual(v["5"], "NO_CHECK")
        self.assertFalse(rep["ok"])
        self.assertTrue(rep["managed"])
        lock = json.loads(read(os.path.join(self.dir, ".certus", "claims.lock")))
        self.assertEqual(sorted(lock["claims"]), ["1", "3"])  # only passing claims are recorded
        self.assertIn("data/good.txt", lock["claims"]["1"]["inputs"])

    def test_stale_after_input_change(self):
        self.verdicts(run=True)
        v, _ = self.verdicts(run=False)
        self.assertEqual((v["1"], v["3"]), ("OK", "OK"))
        with open(os.path.join(self.dir, "data", "stale.txt"), "a") as f:
            f.write("edited after the last pass\n")
        v, rep = self.verdicts(run=False)
        self.assertEqual(v["1"], "OK")
        self.assertEqual(v["3"], "STALE")
        detail = [r["detail"] for r in rep["results"] if r["id"] == "3"][0]
        self.assertIn("data/stale.txt", detail)
        # re-running the check clears STALE because the new input still passes
        v, _ = self.verdicts(run=True, only="3")
        self.assertEqual(v["3"], "OK")

    def test_command_change_is_stale(self):
        self.verdicts(run=True)
        text = read(self.claim).replace("data/good.txt VALID", "data/good.txt  VALID")
        write(self.claim, text)
        v, _ = self.verdicts(run=False)
        self.assertEqual(v["1"], "STALE")

    def test_no_run_never_passed(self):
        v, _ = self.verdicts(run=False)
        self.assertEqual(v["1"], "UNVERIFIED")
        self.assertFalse(os.path.exists(os.path.join(self.dir, ".certus")))

    def test_missing_input(self):
        os.remove(os.path.join(self.dir, "data", "good.txt"))
        v, _ = self.verdicts(run=False)
        self.assertEqual(v["1"], "MISSING_INPUT")

    def test_timeout_is_not_a_pass(self):
        text = read(self.claim).replace(
            "check: python3 check_contains.py data/good.txt VALID",
            "check: python3 -c \"import time; time.sleep(5)\"").replace("timeout: 30", "timeout: 0.5")
        write(self.claim, text)
        v, _ = self.verdicts(run=True, only="1")
        self.assertEqual(v["1"], "TIMEOUT")

    def test_parallel_runs_do_not_lose_lock_entries(self):
        # Another run (e.g. a parallel `--only 3`) records claim 3 while this run is checking claim 1:
        # this run must merge into the lock on disk, not overwrite it with the state it read at start.
        lock_path = os.path.join(self.dir, ".certus", "claims.lock")
        real_run = verify_claims.subprocess.run

        def run_and_interleave(*a, **kw):
            p = real_run(*a, **kw)
            os.makedirs(os.path.dirname(lock_path), exist_ok=True)
            other = json.loads(read(lock_path)) if os.path.exists(lock_path) else {"version": 1, "claims": {}}
            other["claims"]["3"] = {"check": "other run", "inputs": {}}
            write(lock_path, json.dumps(other))
            return p

        verify_claims.subprocess.run = run_and_interleave
        try:
            v, _ = self.verdicts(run=True, only="1")
        finally:
            verify_claims.subprocess.run = real_run
        self.assertEqual(v["1"], "OK")
        lock = json.loads(read(lock_path))
        self.assertEqual(sorted(lock["claims"]), ["1", "3"])

    def test_cli_exit_codes(self):
        r = subprocess.run([sys.executable, TOOL, self.claim], capture_output=True, text=True)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("FAILED", r.stdout)
        self.assertIn("MISSING_CHECK", r.stdout)
        # a card whose only machine-checked claims pass
        text = read(self.claim)
        text = text.replace("| computed (certified) | data/bad.txt", "| heuristic | data/bad.txt")
        text = text.replace("| computed (certified) | — |", "| conjecture | — |")
        text = text.replace("check: python3 check_contains.py data/bad.txt VALID",
                            "check: python3 check_contains.py data/good.txt VALID")
        write(self.claim, text)
        r = subprocess.run([sys.executable, TOOL, self.claim], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout)
        r = subprocess.run([sys.executable, TOOL, self.claim, "--no-run"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout)


class StopHookTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="certus-hook-")
        shutil.copytree(os.path.join(HERE, "fixtures"), self.dir, dirs_exist_ok=True)

    def tearDown(self):
        shutil.rmtree(self.dir)

    def hook(self, payload, env=None):
        e = dict(os.environ)
        e.pop("CERTUS_SKIP_VERIFY", None)
        e.update(env or {})
        r = subprocess.run([sys.executable, HOOK], input=json.dumps(payload), capture_output=True,
                           text=True, env=e, cwd=self.dir)
        out = json.loads(r.stdout) if r.stdout.strip() else None
        return r.returncode, out

    def test_blocks_when_managed_card_fails(self):
        code, out = self.hook({"hook_event_name": "Stop", "cwd": self.dir, "stop_hook_active": False})
        self.assertEqual(code, 0)
        self.assertEqual(out["decision"], "block")
        self.assertIn("verify_claims.py", out["reason"])

    def test_no_second_block(self):
        code, out = self.hook({"hook_event_name": "Stop", "cwd": self.dir, "stop_hook_active": True})
        self.assertEqual(code, 0)
        self.assertNotIn("decision", out or {})

    def test_skip_env(self):
        code, out = self.hook({"hook_event_name": "Stop", "cwd": self.dir}, env={"CERTUS_SKIP_VERIFY": "1"})
        self.assertEqual((code, out), (0, None))

    def test_ignores_unmanaged_card(self):
        p = os.path.join(self.dir, "CLAIM.md")
        write(p, read(p).replace("<!-- certus -->", ""))
        code, out = self.hook({"hook_event_name": "Stop", "cwd": self.dir})
        self.assertEqual((code, out), (0, None))

    def test_ignores_directory_without_card(self):
        empty = tempfile.mkdtemp(prefix="certus-empty-")
        try:
            code, out = self.hook({"hook_event_name": "Stop", "cwd": empty})
            self.assertEqual((code, out), (0, None))
        finally:
            shutil.rmtree(empty)

    def test_passes_when_card_is_clean(self):
        p = os.path.join(self.dir, "CLAIM.md")
        text = read(p)
        text = text.replace("| computed (certified) | data/bad.txt", "| heuristic | data/bad.txt")
        text = text.replace("| computed (certified) | — |", "| conjecture | — |")
        text = text.replace("data/bad.txt VALID", "data/good.txt VALID")
        write(p, text)
        subprocess.run([sys.executable, TOOL, p], capture_output=True)  # records the lock
        code, out = self.hook({"hook_event_name": "Stop", "cwd": self.dir})
        self.assertEqual((code, out), (0, None))


if __name__ == "__main__":
    unittest.main()


class FailClosed(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="certus-fc-")
        self.claim = os.path.join(self.dir, "CLAIM.md")

    def tearDown(self):
        shutil.rmtree(self.dir)

    def rep(self, text):
        with open(self.claim, "w", encoding="utf-8") as f:
            f.write(text)
        return verify_claims.verify(self.claim, run=False)

    def test_marked_card_without_table_fails(self):
        self.assertFalse(self.rep("<!-- certus -->\n# Claim\n\n## Claims & status\n| # | Status |\n")["ok"])

    def test_unmarked_card_without_table_is_not_blocking(self):
        self.assertTrue(self.rep("# notes\n")["ok"])

    def test_disguised_statuses_still_need_a_check(self):
        for st in ("Lean\u200b (faithful)", "Ｌｅａｎ (compiles)", "faithful (Lean)", "Lean faithful"):
            r = self.rep("<!-- certus -->\n## Claims and status\n| # | Claim | Status |\n|---|---|---|\n"
                         "| 1 | t | %s |\n" % st)
            self.assertFalse(r["ok"], st)

    def test_row_without_id_is_not_dropped(self):
        r = self.rep("<!-- certus -->\n## Claims and status\n| # | Claim | Status |\n|---|---|---|\n"
                     "| 1 | a | proved (hand) |\n|  | b | computed (certified) |\n")
        self.assertFalse(r["ok"])
