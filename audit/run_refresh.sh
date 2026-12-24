#!/bin/bash
# Refresh cost and stale-node test on disposable branch graphify-refresh of Target 2.
# Each refreshed graph is compared with a cold rebuild of the same tree.
set -euo pipefail
cd "$(dirname "$0")/.."; ROOT=$PWD; R=targets/miniflux; O=raw/refresh
BASE=$(git -C $R rev-parse HEAD); ORIG=$(git -C $R symbolic-ref --short HEAD)
[ -z "$(git -C $R status --porcelain)" ] || { echo "target is dirty"; exit 1; }
rm -rf $O; mkdir -p $O
cleanup() { git -C $R restore --source="$BASE" --staged --worktree internal; rm -rf $R/internal/reader/staleness $R/graphify-out; git -C $R switch -q "$ORIG"; git -C $R branch -q -D graphify-refresh; }
git -C $R switch -q -c graphify-refresh; trap cleanup EXIT
cold() { rm -rf "$O/cold-$1"; echo "$1 cold    $(python3 scripts/measure.py "$O/cold-$1.log" scripts/gfy extract $R --code-only --out "$O/cold-$1")"; }
step() {
  echo "$1 extract $(python3 scripts/measure.py "$O/ext-$1.log" scripts/gfy extract $R --code-only --out $O/ext)"
  echo "$1 update  $(python3 scripts/measure.py "$O/upd-$1.log" scripts/gfy update $R)"
  mv $R/graphify-out "$O/hold"; cold "$1"; mv "$O/hold" $R/graphify-out
  for k in ext upd; do [ $k = ext ] && g=$O/ext/graphify-out/graph.json || g=$R/graphify-out/graph.json
    [ $k = upd ] && c=$O/upd-ref.json || c=$O/cold-$1/graphify-out/graph.json
    if [ $k = upd ]; then # update's own cold build is the fair reference for update
      mv $R/graphify-out $O/hold; scripts/gfy update $R > "$O/updcold-$1.log" 2>&1; cp $R/graphify-out/graph.json $c; rm -rf $R/graphify-out; mv $O/hold $R/graphify-out; fi
    echo "$1 $k vs cold:"; python3 audit/graph_diff.py "$g" "$c"; done
}
echo "0-baseline ext $(python3 scripts/measure.py $O/ext-0.log scripts/gfy extract $R --code-only --out $O/ext)"
echo "0-baseline upd $(python3 scripts/measure.py $O/upd-0.log scripts/gfy update $R)"
step 1-noop
perl -pi -e 's/\bWeeklyFeedEntryCount\b/FeedEntryCountPerWeek/g' $R/internal/storage/feed.go $R/internal/reader/handler/handler.go
mkdir -p $R/internal/reader/staleness
cat > $R/internal/reader/staleness/staleness.go <<'G'
// Package staleness reports feeds that stopped publishing.
package staleness

import "miniflux.app/v2/internal/storage"

// IsStale reports whether the feed has no weekly entries.
func IsStale(store *storage.Storage, userID, feedID int64) (bool, error) {
	count, err := store.FeedEntryCountPerWeek(userID, feedID)
	return count == 0, err
}
G
step 2-rename-add
rm -rf $R/internal/reader/staleness; rm $R/internal/reader/googleplay/googleplay.go
step 3-delete
git -C $R restore --source="$BASE" --staged --worktree internal
step 4-switch-back
cp $R/graphify-out/graph.json $O/upd-final.json; cp $O/upd-ref.json $O/upd-cold-final.json
echo "5-force update $(python3 scripts/measure.py $O/upd-force.log scripts/gfy update $R --force)"
echo "5-force upd vs cold:"; python3 audit/graph_diff.py $R/graphify-out/graph.json $O/upd-cold-final.json
