#!/bin/bash
# What each LLM path transmits, captured locally. No real provider is contacted.
set -uo pipefail
cd "$(dirname "$0")/.."; ROOT=$PWD; T=${1:-sqlite-utils}; PORT=18099
rm -rf raw/llm; mkdir -p raw/llm; rm -f .home/fake-claude.log
python3 audit/mock_llm.py raw/llm/semantic.jsonl $PORT & MOCK=$!
trap 'kill $MOCK' EXIT; sleep 1
echo "== extract, OPENAI_API_KEY present (semantic pass)"
NET=loopback AUDIT_LOG=$ROOT/raw/llm/semantic-audit.jsonl GFY_BIN=$ROOT/.venv-llm/bin/graphify \
  GFY_ENV="OPENAI_API_KEY=dummy OPENAI_BASE_URL=http://127.0.0.1:$PORT/v1" \
  scripts/gfy extract "targets/$T" --out raw/llm/semantic > raw/llm/semantic.log 2>&1; echo "exit $?"
for mode in fallback none nolabel; do
  rm -rf "raw/llm/$mode"; cp -R "raw/graphs/$T" "raw/llm/$mode"
  extra=(); env=""
  [ $mode = none ] && env="GRAPHIFY_BACKEND=none"
  [ $mode = nolabel ] && extra=(--no-label)
  before=$(wc -c < .home/fake-claude.log 2>/dev/null || echo 0)
  AUDIT_LOG=$ROOT/raw/llm/$mode-audit.jsonl GFY_PATH="$ROOT/audit/fakebin:/usr/bin:/bin" GFY_ENV="$env" \
    scripts/gfy cluster-only "raw/llm/$mode" --no-viz ${extra[@]+"${extra[@]}"} > "raw/llm/$mode.log" 2>&1; code=$?
  after=$(wc -c < .home/fake-claude.log 2>/dev/null || echo 0)
  echo "== cluster-only, no API key, claude on PATH, mode=$mode: exit $code, bytes handed to claude: $((after - before))"
done
