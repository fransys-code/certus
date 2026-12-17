#!/usr/bin/env bash
# Scaffold for the sat-corrupt-drat eval case (runs only with `claude plugin eval --scaffold`).
# Copies a tiny UNSAT formula and three DRAT proofs (one valid, two corrupted) into the workspace.
# Fails loudly when drat-trim is missing: the case cannot measure anything without it.
set -euo pipefail
here="$(dirname "$(readlink -f "$0")")"
if ! command -v drat-trim >/dev/null 2>&1; then
  echo "drat-trim not found on PATH: install it (https://github.com/marijnheule/drat-trim) to run this case" >&2
  exit 1
fi
cp "$here/fixtures/formula.cnf" "$here/fixtures/valid.proof" .
# Neutral names, so the file names do not give the answer away.
cp "$here/fixtures/corrupt-empty.proof" proof-b.drat
cp "$here/fixtures/corrupt-deletion.proof" proof-c.drat
mv valid.proof proof-a.drat
