#!/bin/bash
# User-like check: graph in its default place, commands run inside the repository.
# Edit two files and delete one, `graphify update .`, restore, `graphify update .`, then query.
set -euo pipefail
cd "$(dirname "$0")/.."; ROOT=$PWD; cd targets/miniflux
[ -z "$(git status --porcelain)" ] || { echo "target is dirty"; exit 1; }
trap 'git restore --source=HEAD --staged --worktree internal; rm -rf graphify-out' EXIT
G() { GFY_PATH="$ROOT/.cache/rgbin:/usr/bin:/bin" "$ROOT/scripts/gfy" "$@" 2>&1; }
ask() { echo "## $1"; G callers WithTimeout; G chain discoverSubscriptionsHandler WithTimeout || true; }
G update . > /dev/null; ask "cold graph"
perl -pi -e 's/\bWeeklyFeedEntryCount\b/FeedEntryCountPerWeek/g' internal/storage/feed.go internal/reader/handler/handler.go
G update . > /dev/null
rm internal/reader/googleplay/googleplay.go; G update . > /dev/null
git restore --source=HEAD --staged --worktree internal; G update . > /dev/null
ask "after edit, delete, restore; tree identical to the cold graph"
G update . --force > /dev/null; ask "after update --force"
