#!/bin/bash
# Cold-build the graphs used by the task benchmark, from inside each target.
set -euo pipefail
cd "$(dirname "$0")/.."; ROOT=$PWD
for t in sqlite-utils miniflux; do rm -rf "raw/graphs/$t"; (cd "targets/$t" && "$ROOT/scripts/gfy" extract . --code-only --out "$ROOT/raw/graphs/$t"); done
