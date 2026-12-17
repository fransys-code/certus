#!/usr/bin/env python3
"""Certus PreToolUse hook (Edit|Write): refuse to modify a statement frozen after human validation.

Acts only in a Certus project: the working directory holds a CLAIM.md with the marker
`<!-- certus -->` (same rule as the Stop hook). Then, if `.certus/frozen-specs` (written by
`tools/verify/lean_check.py freeze FILE --by NAME`) lists the file being edited or written, or the file
being edited is `.certus/frozen-specs` itself, the call is denied with
`hookSpecificOutput.permissionDecision = "deny"` (exit 0): Claude reads the reason and the edit
does not happen.

Scope: Edit and Write only. A change made another way (Bash, an editor) is caught afterwards by
the hash check of `lean_check.py check` / `lean_check.py frozen` and by verify_claims (fidelity
report bound to the statement hash).

Way out, for the human only: remove the file's line from .certus/frozen-specs by hand (outside
Claude), edit, have the new statement validated, freeze again. For a whole session:
start Claude Code with CERTUS_ALLOW_SPEC_EDIT=1.

Any internal error lets the call through: the hook must never break a session that does not use
Certus.
"""
import json
import os
import re
import sys

MARKER = "<!-- certus -->"
FROZEN_REL = os.path.join(".certus", "frozen-specs")


def frozen_paths(base):
    path = os.path.join(base, FROZEN_REL)
    out = set()
    if not os.path.isfile(path):
        return path, out
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            m = re.match(r"^\s*([0-9a-f]{64})\s+\*?(.+?)\s*$", line)
            if m:
                out.add(os.path.realpath(os.path.join(base, m.group(2))))
    return path, out


def decide(data):
    """Return the hook's JSON answer (dict) or None to stay silent."""
    if os.environ.get("CERTUS_ALLOW_SPEC_EDIT") == "1":
        return None
    if data.get("tool_name") not in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
        return None
    ti = data.get("tool_input") or {}
    target = ti.get("file_path") or ti.get("notebook_path")
    if not target:
        return None
    base = data.get("cwd") or os.getcwd()
    card = os.path.join(base, "CLAIM.md")
    # protection applies in a Certus project; the frozen list alone is enough, so that removing the
    # marker from CLAIM.md (or CLAIM.md itself) does not switch the guard off
    has_frozen = os.path.isfile(os.path.join(base, ".certus", "frozen-specs"))
    marked = False
    if os.path.isfile(card):
        with open(card, encoding="utf-8", errors="replace") as f:
            marked = MARKER in f.read()
    if not (marked or has_frozen):
        return None
    target = target.replace("\\", "/")
    if not os.path.isabs(target):
        target = os.path.join(base, target)
    real = os.path.realpath(target)
    fpath, frozen = frozen_paths(base)
    certus_dir = os.path.realpath(os.path.join(base, ".certus"))
    if real == os.path.realpath(fpath) or real == certus_dir or real.startswith(certus_dir + os.sep):
        why = ("Certus: .certus/ holds the trust state (frozen-specs: statements a human validated; "
               "claims.lock: hashes of the last passing checks). Only the tools write it "
               "(verify_claims.py, lean_check.py freeze) or a human edits it outside Claude. Ask the user.")
    elif real in frozen:
        rel = os.path.relpath(real, base)
        why = ("Certus: %s is a frozen statement (validated by a human, hash in .certus/frozen-specs). "
               "Do not change the statement to make the proof go through. If you believe the statement "
               "is wrong, stop and explain it to the user: only they can unfreeze it (remove its line "
               "from .certus/frozen-specs, edit, validate again, re-freeze with "
               "tools/verify/lean_check.py freeze %s --by NAME)." % (rel, rel))
    else:
        return None
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                   "permissionDecisionReason": why}}


def main():
    try:
        data = json.load(sys.stdin)
    except ValueError:
        return
    out = decide(data)
    if out:
        print(json.dumps(out))


if __name__ == "__main__":
    try:
        main()
    except Exception:  # never block a session because of a bug in the hook
        pass
    sys.exit(0)
