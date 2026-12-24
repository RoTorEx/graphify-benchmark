#!/bin/bash
# Three cold --code-only index runs per target with no network, logging any socket use.
set -euo pipefail
cd "$(dirname "$0")/.."; ROOT=$PWD; mkdir -p raw
for t in sqlite-utils miniflux; do for i in 1 2 3; do
  rm -rf raw/cold "raw/index-$t-$i.jsonl"
  echo "$t run$i $(AUDIT_LOG=$ROOT/raw/index-$t-$i.jsonl python3 scripts/measure.py "raw/index-$t-$i.log" scripts/gfy extract "targets/$t" --code-only --out raw/cold)"
done; done | tee raw/cold.txt
rm -rf raw/cold
echo "socket events: $(cat raw/index-sqlite-utils-?.jsonl raw/index-miniflux-?.jsonl | grep -c '"net:' || true)"
