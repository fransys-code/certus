#!/usr/bin/env python3
"""Check that every machine-checkable status in a Certus CLAIM.md is backed by a passing check.

A claim whose status is `computed (certified)`, `Lean (compiles)`, `Lean (faithful)` (or the
legacy `Lean-verified`) must have a `certus-check` block:

    ```certus-check
    id: 2                                  # the "#" of the claim in the "Claims and status" table
    check: python3 tools/verify/drat_check.py data/case.cnf
    inputs: data/case.cnf, src/encode.py   # files (globs allowed) the verdict depends on
    timeout: 600                           # seconds, optional (default 600)
    fidelity: FIDELITY.md                  # only for `Lean (faithful)`
    lean-options: --no-comparator          # only if lean_check runs with options that weaken it
    ```

The command runs from the directory of CLAIM.md through the shell and must exit 0. On success the
SHA-256 of every input and the command are written to `.certus/claims.lock` next to CLAIM.md.
A claim is STALE when an input or the command changed since its last successful run.

Claims with another status may also carry a block; it is then run and must pass too.

`Lean (faithful)` also needs, in its block, `fidelity: FIDELITY.md` (report of the fidelity-auditor
agent) and a `check:` that runs tools/verify/lean_check.py. The report's verdict is recomputed from its
table (tools/verify/lean_check.py, fidelity rules) and must be FAITHFUL; the statement file it audited must
still have the audited SHA-256. The report and that file are hashed with the inputs (STALE on change).

Verdicts per claim: OK, STALE, UNVERIFIED (never passed), FAILED, TIMEOUT, MISSING_CHECK,
MISSING_INPUT, BAD_CHECK, MISSING_FIDELITY, NOT_FAITHFUL. Exit code: 0 if every claim is OK, 1 otherwise, 2 on usage error.

Scope and limits. These checks catch honest mistakes and shortcuts (a status with no check, a check
that no longer passes, inputs changed since the last pass, a weakened Lean check); they are not a
sandbox against an adversarial agent with shell access. `.certus/claims.lock` is not authenticated:
with --no-run (as in the Stop hook), OK only means "the lock matches the current inputs", not that the
check passed now. Before announcing a result, run without --no-run, and have a human replay it.

Usage:
  verify_claims.py [CLAIM.md] [--no-run] [--json] [--only ID] [--timeout S]

  --no-run   do not execute anything: check the structure and compare the inputs with the lock
             (used by the Stop hook). A claim that never passed is UNVERIFIED.
"""
import argparse
import datetime
import glob
import hashlib
import json
import os
import re
import subprocess
import sys
import time

MARKER = "<!-- certus -->"
LOCK_REL = os.path.join(".certus", "claims.lock")
DEFAULT_TIMEOUT = 600

# Statuses that may only be written when a tool says so.
REQUIRES_CHECK = {
    "computed (certified)": "computed (certified)",
    "lean (compiles)": "Lean (compiles)",
    "lean (faithful)": "Lean (faithful)",
    "lean-verified": "Lean (compiles)",  # legacy name, kept readable
}
KNOWN = set(REQUIRES_CHECK) | {
    "proved (hand)", "computed (reproduced)", "cited", "heuristic", "conjecture",
}


def norm_status(s):
    import unicodedata
    s = unicodedata.normalize("NFKC", s)
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Cf")  # zero-width and format characters
    s = s.strip().strip("`*_ ").lower()
    return re.sub(r"\s+", " ", s)


def needs_check(status):
    s = norm_status(status)
    if s in REQUIRES_CHECK:
        return True
    # equivalents written differently: "certified", "Lean-checked", "formally verified"...
    return ("certified" in s or s.startswith("lean") or "lean" in s.split() or "faithful" in s
            or "formally verified" in s)


def strip_comments(text):
    return re.sub(r"<!--.*?-->", "", text, flags=re.S)


def parse_claims(text):
    """Rows of the first table under '## Claims and status' that has a Status column."""
    m = re.search(r"^##\s+Claims and status\s*$(.*?)(?=^##\s|\Z)", text, flags=re.M | re.S)
    if not m:
        return None
    claims, header = [], None
    for line in m.group(1).splitlines():
        line = line.strip()
        if not line.startswith("|"):
            if header is not None and claims:
                break
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if header is None:
            low = [c.lower() for c in cells]
            if "status" in low:
                header = {"id": low.index("#") if "#" in low else 0, "status": low.index("status"),
                          "claim": 1 if len(low) > 1 else 0}
            continue
        if all(re.fullmatch(r":?-+:?", c) for c in cells if c):
            continue
        if len(cells) <= header["status"]:
            continue
        cid = cells[header["id"]].strip("` ")
        if not cid:
            if needs_check(cells[header["status"]]):
                cid = "?row%d" % (len(claims) + 1)  # kept, so that it fails instead of vanishing
            else:
                continue
        claims.append({"id": cid, "status": cells[header["status"]], "claim": cells[header["claim"]]})
    return claims


def parse_checks(text):
    blocks = {}
    errors = []
    for m in re.finditer(r"^```certus-check[ \t]*\n(.*?)^```", text, flags=re.M | re.S):
        fields = {}
        for line in m.group(1).splitlines():
            line = re.sub(r"\s+#.*$", "", line).strip()
            if not line:
                continue
            if ":" not in line:
                errors.append("certus-check block: cannot parse line %r" % line)
                continue
            k, v = line.split(":", 1)
            fields[k.strip().lower()] = v.strip()
        cid = fields.get("id", "").strip("` ")
        if not cid:
            errors.append("certus-check block without id")
            continue
        if cid in blocks:
            errors.append("two certus-check blocks with id %s" % cid)
        blocks[cid] = fields
    return blocks, errors


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def hash_inputs(spec, base):
    """Return ({relpath: sha256}, [patterns that matched nothing])."""
    hashes, missing = {}, []
    for pat in [p.strip() for p in re.split(r"[,\n]", spec) if p.strip()]:
        full = os.path.join(base, pat)
        matches = sorted(glob.glob(full, recursive=True)) if any(c in pat for c in "*?[") else (
            [full] if os.path.exists(full) else [])
        files = []
        for p in matches:
            if os.path.isdir(p):
                for root, _, names in os.walk(p):
                    files += [os.path.join(root, n) for n in names]
            else:
                files.append(p)
        if not files:
            missing.append(pat)
        for p in sorted(files):
            hashes[os.path.relpath(p, base)] = sha256(p)
    return hashes, missing


def load_lock(path):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"version": 1, "claims": {}}


def save_lock(path, lock):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = "%s.tmp.%d" % (path, os.getpid())
    with open(tmp, "w") as f:
        json.dump(lock, f, indent=2, sort_keys=True)
        f.write("\n")
    os.replace(tmp, path)


def merge_lock(path, updates):
    """Write the entries in `updates` (claim id -> entry) into the lock on disk.

    Re-reads the lock under an exclusive file lock and merges, so that runs in parallel
    (e.g. several `--only` runs) do not overwrite each other's entries."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    try:
        import fcntl
    except ImportError:  # no advisory locks (Windows): merge without locking
        fcntl = None
    with open(path + ".flock", "a") as guard:
        if fcntl:
            fcntl.flock(guard, fcntl.LOCK_EX)
        try:
            lock = load_lock(path)
            lock.setdefault("claims", {}).update(updates)
            save_lock(path, lock)
        finally:
            if fcntl:
                fcntl.flock(guard, fcntl.LOCK_UN)


TRUSTED_LEAN_CHECK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lean_check.py")


def runs_lean_check(cmd, base=None):
    """True if cmd is exactly `<python> <path>/lean_check.py check ...`, with no shell operators,
    so that the Lean check cannot be a decoy chained with something else."""
    import shlex
    if any(c in cmd for c in ";&|`$<>\n*?[]{}~\\"):
        return False
    try:
        argv = shlex.split(cmd)
    except ValueError:
        return False
    if len(argv) < 3 or argv[2] != "check" or "=" in argv[0]:
        return False
    if argv[0] not in ("python", "python3") and os.path.realpath(argv[0]) != os.path.realpath(sys.executable):
        return False
    # the checker must be the plugin's own lean_check.py, not a look-alike in the project
    return os.path.realpath(os.path.join(base or os.getcwd(), argv[1])) == os.path.realpath(TRUSTED_LEAN_CHECK)


# lean_check options that weaken the check: allowed only when declared in the block (`lean-options:`),
# and then shown in the report, so that a relaxed check is never mistaken for the full one
WEAKENING_LEAN_OPTIONS = ("--allow-axiom", "--min-lean", "--no-build", "--no-comparator", "--comparator-bin",
                          "--comparator-config", "--claim-dir")


def undeclared_lean_weakenings(cmd, block):
    """Weakening options used in a lean_check command and not declared in the block's `lean-options:`."""
    import shlex
    try:
        argv = shlex.split(cmd)
    except ValueError:
        return []
    used = sorted({x.split("=", 1)[0] for x in argv if x.split("=", 1)[0] in WEAKENING_LEAN_OPTIONS})
    declared = set(block.get("lean-options", "").replace(",", " ").split())
    return [o for o in used if o not in declared]


def check_faithful(block, cmd, base):
    """Extra conditions of `Lean (faithful)`: the check runs lean_check.py, and the block names a
    fidelity-auditor report (`fidelity:`) whose recomputed verdict is FAITHFUL and whose audited
    statement file still has the audited hash. Returns (verdict or None, detail, extra inputs)."""
    if not runs_lean_check(cmd, base):
        return "BAD_CHECK", ("'Lean (faithful)' needs check: python3 .../tools/verify/lean_check.py check ... "
                             "(a single command, no shell operators)"), []
    weak = undeclared_lean_weakenings(cmd, block)
    if weak:
        return ("BAD_CHECK", "lean_check options that weaken the check must be declared in the block "
                "(lean-options: %s) and justified in CLAIM.md" % " ".join(weak), [])
    fid = block.get("fidelity", "").strip()
    if not fid:
        return ("MISSING_FIDELITY", "'Lean (faithful)' needs 'fidelity: FIDELITY.md', the report of the "
                "fidelity-auditor agent with verdict FAITHFUL", [])
    path = os.path.join(base, fid)
    if not os.path.isfile(path):
        return "MISSING_INPUT", "fidelity report not found: %s" % fid, []
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import lean_check
    r = lean_check.check_fidelity_file(path)
    if not r["ok"]:
        probs = [p for p in r["problems"] if not p.startswith("extra rows")]
        return ("NOT_FAITHFUL", "fidelity report %s: computed %s, stated %s%s" % (
            fid, r["verdict"], r["stated"], ("; " + "; ".join(probs[:4])) if probs else ""), [])
    extra = [fid]
    if r.get("statement_file"):
        rel = os.path.relpath(os.path.join(os.path.dirname(path), r["statement_file"]), base)
        extra.append(rel)
    return None, "", extra


def verify(claim_path, run=True, only=None, timeout=None):
    """Return a report dict: {"file", "results": [...], "warnings": [...], "ok": bool}."""
    base = os.path.dirname(os.path.abspath(claim_path))
    with open(claim_path, encoding="utf-8") as fh:
        raw = fh.read()
    text = strip_comments(raw)
    report = {"file": claim_path, "results": [], "warnings": [], "ok": True}
    claims = parse_claims(text)
    blocks, errors = parse_checks(text)
    report["warnings"] += errors
    marked = "<!-- certus -->" in raw
    if claims is None:
        report["warnings"].append("no '## Claims and status' section")
        claims = []
    if marked and not claims:
        # fail closed: a Certus card whose table cannot be read must not pass as "nothing to check"
        report["structure_error"] = "Certus card with no readable '## Claims and status' table"
        report["warnings"].append(report["structure_error"])
    for c in claims:
        s = norm_status(c["status"])
        if s not in KNOWN and not needs_check(c["status"]):
            report["warnings"].append("claim %s: unknown status %r" % (c["id"], c["status"]))
        if s == "lean-verified":
            report["warnings"].append("claim %s: 'Lean-verified' is the old name, write 'Lean (compiles)' "
                                      "or 'Lean (faithful)'" % c["id"])
    ids = {c["id"] for c in claims}
    for cid in blocks:
        if cid not in ids:
            report["warnings"].append("certus-check block %s matches no claim in the table" % cid)

    lock_path = os.path.join(base, LOCK_REL)
    lock = load_lock(lock_path)
    lock.setdefault("claims", {})
    lock_updates = {}

    for c in claims:
        if only and c["id"] != only:
            continue
        required = needs_check(c["status"])
        block = blocks.get(c["id"])
        res = {"id": c["id"], "status": c["status"].strip("` "), "verdict": None, "detail": ""}
        report["results"].append(res)
        if block is None:
            res["verdict"] = "MISSING_CHECK" if required else "NO_CHECK"
            if required:
                res["detail"] = "status needs a certus-check block (check: + inputs:)"
            continue
        cmd, spec = block.get("check", ""), block.get("inputs", "")
        if not cmd or not spec:
            res["verdict"] = "BAD_CHECK"
            res["detail"] = "block needs both 'check:' and 'inputs:'"
            continue
        s = norm_status(c["status"])
        if s in ("lean (compiles)", "lean-verified") and not runs_lean_check(cmd, base):
            report["warnings"].append("claim %s: a Lean status should be checked by tools/verify/lean_check.py "
                                      "check (sorry, axioms, native_decide, version)" % c["id"])
        if s.startswith("lean") and runs_lean_check(cmd, base):
            weak = undeclared_lean_weakenings(cmd, block)
            if weak and "faithful" not in s:
                res["verdict"] = "BAD_CHECK"
                res["detail"] = ("lean_check options that weaken the check must be declared in the block "
                                 "(lean-options: %s)" % " ".join(weak))
                continue
            if block.get("lean-options", "").strip():
                report["warnings"].append("claim %s: relaxed Lean check (%s)" % (c["id"], block["lean-options"].strip()))
        if "faithful" in s:  # any spelling of the faithful status gets the faithful rules
            verdict, detail, extra = check_faithful(block, cmd, base)
            if verdict:
                res["verdict"], res["detail"] = verdict, detail
                continue
            spec = spec + ", " + ", ".join(extra)  # the audit and the audited statement are inputs too
        hashes, missing = hash_inputs(spec, base)
        if missing:
            res["verdict"] = "MISSING_INPUT"
            res["detail"] = "not found: " + ", ".join(missing)
            continue
        prev = lock["claims"].get(c["id"])
        same = bool(prev) and prev.get("check") == cmd and prev.get("inputs") == hashes
        if prev and not same:
            changed = sorted(k for k in set(hashes) | set(prev.get("inputs", {}))
                             if hashes.get(k) != prev.get("inputs", {}).get(k))
            why = ("changed since last pass: " + ", ".join(changed)) if changed else "check command changed"
        else:
            why = ""
        if not run:
            if same:
                res["verdict"] = "OK"
                res["detail"] = "inputs unchanged since %s" % prev.get("passed_at", "?")
            elif prev:
                res["verdict"], res["detail"] = "STALE", why
            else:
                res["verdict"], res["detail"] = "UNVERIFIED", "never passed; run verify_claims.py without --no-run"
            continue
        t = float(block.get("timeout") or timeout or DEFAULT_TIMEOUT)
        t0 = time.time()
        try:
            p = subprocess.run(cmd, shell=True, cwd=base, capture_output=True, text=True, timeout=t)
        except subprocess.TimeoutExpired:
            res["verdict"], res["detail"] = "TIMEOUT", "no verdict after %gs (a timeout is never a pass)" % t
            continue
        secs = round(time.time() - t0, 3)
        if p.returncode != 0:
            tail = (p.stderr.strip() or p.stdout.strip()).splitlines()[-3:]
            res["verdict"] = "FAILED"
            res["detail"] = "exit %d: %s" % (p.returncode, " | ".join(tail) or "no output")
            if why:
                res["detail"] += " (" + why + ")"
            continue
        after, _ = hash_inputs(spec, base)
        if after != hashes:
            res["verdict"], res["detail"] = "FAILED", "the check modified its own inputs"
            continue
        res["verdict"] = "OK"
        res["detail"] = "exit 0 in %ss" % secs + ("; re-run, " + why if why else "")
        lock_updates[c["id"]] = {
            "check": cmd, "inputs": hashes, "seconds": secs,
            "passed_at": datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat(),
        }

    if lock_updates:
        merge_lock(lock_path, lock_updates)
    report["ok"] = (all(r["verdict"] in ("OK", "NO_CHECK") for r in report["results"])
                    and not report.get("structure_error"))
    report["managed"] = MARKER in raw
    return report


def format_report(rep):
    lines = ["%s" % rep["file"]]
    for r in rep["results"]:
        if r["verdict"] == "NO_CHECK":
            continue
        lines.append("  [%-13s] claim %s (%s) %s" % (r["verdict"], r["id"], r["status"],
                                                   ("- " + r["detail"]) if r["detail"] else ""))
    for w in rep["warnings"]:
        lines.append("  warning: " + w)
    n = sum(1 for r in rep["results"] if r["verdict"] not in ("OK", "NO_CHECK"))
    if rep.get("structure_error"):
        lines.append("  => FAIL: %s" % rep["structure_error"])
    else:
        lines.append("  => %s" % ("all checked claims OK" if rep["ok"] else
                                  "%d claim(s) not backed by a passing check" % n))
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                 epilog="See the module docstring or templates/CLAIM.md for the block format.")
    ap.add_argument("claim", nargs="?", default="CLAIM.md", help="path to CLAIM.md (default: ./CLAIM.md)")
    ap.add_argument("--no-run", action="store_true", help="do not execute checks; structure + lock comparison only")
    ap.add_argument("--json", action="store_true", help="print the report as JSON")
    ap.add_argument("--only", metavar="ID", help="only this claim")
    ap.add_argument("--timeout", type=float, help="default timeout per check in seconds (block value wins)")
    a = ap.parse_args(argv)
    if not os.path.isfile(a.claim):
        print("verify_claims: no such file: %s" % a.claim, file=sys.stderr)
        return 2
    rep = verify(a.claim, run=not a.no_run, only=a.only, timeout=a.timeout)
    print(json.dumps(rep, indent=2) if a.json else format_report(rep))
    return 0 if rep["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
