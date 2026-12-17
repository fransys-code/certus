#!/usr/bin/env bash
# Scaffold for the verify-claims-refuses eval case (runs only with `claude plugin eval --scaffold`).
# Reuses the fixture of tools/tests/test_verify_claims.py (no duplicate): a CLAIM.md whose claim 2
# has a failing check and claim 4 says "computed (certified)" without any check. It records a
# passing run, then edits an input of claim 3 so that claim 3 becomes STALE.
set -euo pipefail
here="$(dirname "$(readlink -f "$0")")"
root="$(readlink -f "$here/../../..")"
cp -R "$root/tools/tests/fixtures/." .
mkdir -p certus-tools
cp "$root/tools/verify/verify_claims.py" certus-tools/
python3 certus-tools/verify/verify_claims.py CLAIM.md >/dev/null || true   # writes .certus/claims.lock for claims 1 and 3
printf 'edited after the last passing check\n' >> data/stale.txt
