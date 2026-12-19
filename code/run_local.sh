#!/usr/bin/env bash
# Run an archived CPU-proxy script unchanged despite its hard-coded /home/user paths.
# Usage: bash code/run_local.sh <script-name-without-.py> [args...]
#        bash code/run_local.sh landmark_15_method_screen
# Notes: scripts are symlinked into /home/user and executed from there, so any result files
# they write land in /home/user/ exactly as the archived logs expect. Nothing in the repo is
# modified, and archived logs/results are never overwritten (they live under logs/ and results/).
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
NAME="${1:-}"
if [[ -z "$NAME" ]]; then
  echo "usage: bash code/run_local.sh <script-name-without-.py> [args...]" >&2
  echo "available:" >&2
  (cd "$HERE" && ls *.py | sed 's/\.py$//' | sed 's/^/  /') >&2
  exit 2
fi
shift || true

if [[ ! -f "$HERE/$NAME.py" ]]; then
  echo "no such script: $NAME.py" >&2
  exit 2
fi

ln -sf "$HERE"/*.py /home/user/ 2>/dev/null || true
echo "running $NAME.py from /home/user (outputs, if any, land in /home/user/)" >&2
cd /home/user
exec python3 "$NAME.py" "$@"
