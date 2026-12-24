#!/bin/bash
# Fetch the pinned repositories and build both virtual environments inside this folder.
set -euo pipefail
cd "$(dirname "$0")/.."; export UV_CACHE_DIR=$PWD/.cache/uv
python3 -c 'import json; [print(v["url"], v["sha"], v["path"]) for v in json.load(open("pins.json")).values()]' | while read -r url sha path; do
  [ -d "$path/.git" ] || git clone -q "$url" "$path"
  [ "$(git -C "$path" rev-parse HEAD)" = "$sha" ] || git -C "$path" checkout -q "$sha"
done
SRC="git+https://github.com/Graphify-Labs/graphify@$(python3 -c 'import json; print(json.load(open("pins.json"))["graphify"]["sha"])')"
for v in .venv .venv-llm; do
  [ -x $v/bin/graphify ] && continue
  uv venv -q --python 3.13 $v
  [ $v = .venv ] && spec="graphifyy @ $SRC" lock=audit/requirements.lock.txt || { spec="graphifyy[openai] @ $SRC"; lock=audit/requirements-llm.lock.txt; }
  uv pip install -q --python $v/bin/python -c <(grep -v '^graphifyy' $lock) "$spec"
done
mkdir -p .cache/rgbin && ln -sf "$(command -v rg)" .cache/rgbin/rg
