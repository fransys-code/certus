#!/usr/bin/env python3
"""Run CaDiCaL with a DRAT proof on a DIMACS file, then check the proof with drat-trim.

Prints one JSON line: {"cnf_sha256", "cadical_exit", "status", "drat", "seconds"}.
status is "UNSAT" only if CaDiCaL exits with 20 AND drat-trim prints "s VERIFIED";
"SAT" if CaDiCaL exits with 10; anything else is reported as "UNKNOWN" (never as UNSAT).

Usage: drat_check.py FILE.cnf [--cadical PATH] [--drat-trim PATH] [--timeout SECONDS]
Defaults: $CADICAL / $DRATTRIM, else `cadical` / `drat-trim` on PATH.
"""
import argparse, hashlib, json, os, shutil, subprocess, sys, tempfile, time


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cnf")
    ap.add_argument("--cadical", default=os.environ.get("CADICAL") or shutil.which("cadical") or "cadical")
    ap.add_argument("--drat-trim", dest="drat", default=os.environ.get("DRATTRIM") or shutil.which("drat-trim") or "drat-trim")
    ap.add_argument("--timeout", type=int, default=600)
    a = ap.parse_args()
    data = open(a.cnf, "rb").read()
    out = {"cnf_sha256": hashlib.sha256(data).hexdigest()}
    t0 = time.time()
    with tempfile.TemporaryDirectory() as d:
        proof = os.path.join(d, "proof.drat")
        r = subprocess.run([a.cadical, "-q", "--binary=false", a.cnf, proof], capture_output=True, text=True)
        out["cadical_exit"] = r.returncode
        if r.returncode == 10:
            out["status"], out["drat"] = "SAT", None
        elif r.returncode == 20:
            v = subprocess.run([a.drat, a.cnf, proof, "-t", str(a.timeout)], capture_output=True, text=True)
            ok = "s VERIFIED" in v.stdout
            out["status"] = "UNSAT" if ok else "UNKNOWN"
            out["drat"] = "VERIFIED" if ok else v.stdout.strip().splitlines()[-1:] or ["no output"]
        else:
            out["status"], out["drat"] = "UNKNOWN", None
    out["seconds"] = round(time.time() - t0, 3)
    print(json.dumps(out))
    sys.exit(0 if out["status"] != "UNKNOWN" else 1)


if __name__ == "__main__":
    main()
