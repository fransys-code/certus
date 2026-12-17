#!/usr/bin/env python3
"""Certus Stop hook: refuse to end the turn while a Certus claim card shows unbacked statuses.

Acts only when the working directory holds a CLAIM.md containing the marker `<!-- certus -->`.
Runs tools/verify/verify_claims.py in --no-run mode (nothing from CLAIM.md is executed by the hook):
structure, missing checks, and inputs changed since the last passing run (STALE).

- Blocks at most once in a row: when Claude is already continuing because of a Stop hook
  (stop_hook_active), it lets the turn end and only warns the user.
- CERTUS_SKIP_VERIFY=1 in the environment disables the hook.
- Any internal error lets the turn end silently: the hook must never get in the way of a
  session that does not use Certus.
"""
import json
import os
import sys


def main():
    if os.environ.get("CERTUS_SKIP_VERIFY") == "1":
        return
    try:
        data = json.load(sys.stdin)
    except ValueError:
        data = {}
    cwd = data.get("cwd") or os.getcwd()
    card = os.path.join(cwd, "CLAIM.md")
    if not os.path.isfile(card):
        return
    with open(card, encoding="utf-8", errors="replace") as f:
        if "<!-- certus -->" not in f.read():
            return

    root = os.environ.get("CLAUDE_PLUGIN_ROOT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    sys.path.insert(0, os.path.join(root, "tools", "verify"))
    import verify_claims

    rep = verify_claims.verify(card, run=False)
    if rep["ok"]:
        return
    tool = os.path.join(root, "tools", "verify", "verify_claims.py")
    bad = [r for r in rep["results"] if r["verdict"] not in ("OK", "NO_CHECK")]
    summary = "; ".join("claim %s %s" % (r["id"], r["verdict"]) for r in bad[:8])
    if data.get("stop_hook_active"):
        print(json.dumps({"systemMessage": "Certus: CLAIM.md still has unbacked statuses (%s). "
                          "Run: python3 \"%s\" CLAIM.md" % (summary, tool)}))
        return
    reason = (
        "Certus: CLAIM.md shows statuses that no passing check backs.\n"
        + verify_claims.format_report(rep)
        + "\n\nRun the checks: python3 \"%s\" \"%s\"\n" % (tool, card)
        + "Then fix the failing checks, or lower each failing claim's status (e.g. to "
          "'computed (reproduced)', 'heuristic' or 'conjecture') — never write a status a tool did "
          "not confirm. If this card should not be checked now, say so to the user (they can "
          "start Claude Code with CERTUS_SKIP_VERIFY=1)."
    )
    print(json.dumps({"decision": "block", "reason": reason}))


if __name__ == "__main__":
    try:
        main()
    except Exception:  # never block a session because of a bug in the hook
        pass
    sys.exit(0)
