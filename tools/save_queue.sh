#!/usr/bin/env bash
# Save this run's queue.json changes on top of the newest main and push, retrying (tools/queue_merge.py merges item by
# item, so a run that changed the queue at the same time is never lost and a rebase conflict cannot drop a status).
# Usage: bash tools/save_queue.sh "<commit message>". Exit 1 (a red run) when the queue could not be saved.
set -u
msg="$1"
if git diff --quiet HEAD -- queue.json; then echo "queue.json: nothing to save"; exit 0; fi
base=$(mktemp); ours=$(mktemp)
git show HEAD:queue.json > "$base"; cp queue.json "$ours"
git config user.name 98torosyan; git config user.email 98torosyan@gmail.com
for k in 1 2 3 4 5 6; do
  if git fetch -q origin main && git reset -q --hard origin/main; then
    python tools/queue_merge.py "$base" "$ours" queue.json || { cp "$ours" queue-unsaved.json; echo "::error::queue merge failed; this run's version is in queue-unsaved.json"; exit 1; }
    if git diff --quiet HEAD -- queue.json; then echo "queue.json: already up to date"; exit 0; fi
    if git commit -qm "$msg" queue.json && git push -q origin HEAD:main; then echo "queue.json saved"; exit 0; fi
  fi
  sleep $((k * 5))
done
cp "$ours" queue-unsaved.json
echo "::error::queue.json could not be saved after 6 tries; this run's version is in queue-unsaved.json"
exit 1
