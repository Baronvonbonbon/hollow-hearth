#!/usr/bin/env bash
# Bundle the real Python engine into web/game.zip so Pyodide can unpack and run
# it in the browser. Re-run this whenever engine/ or clients/ change.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
root="$(cd "$here/.." && pwd)"
cd "$root"

out="$here/game.zip"
rm -f "$out"
# ship engine/ and clients/ (the browser needs web_state + repl + the engine);
# skip caches, tests, and the sweep/validate CLIs the browser never calls.
zip -rq "$out" engine clients \
    -x '*/__pycache__/*' '*.pyc' 'clients/sweep.py'

echo "wrote $out ($(du -h "$out" | cut -f1))"
