#!/usr/bin/env bash
# Upload a batch of files to the GitHub repo through the web UI, then commit.
# Usage: gh_batch.sh <lease_id> <file> [<file> ...]
set -u
L="$1"; shift
REPO="https://github.com/AloneRider-pixel/reducate-ondevice-doc-qa"

tools cloud_browser navigate --lease-id=$L --tab-id=1 --url "$REPO/upload/main" >/dev/null 2>&1
sleep 6
ref=$(tools cloud_browser find --lease-id=$L --tab-id=1 --query "Choose your files" --json 2>&1 \
      | jq -r '.[]|select(.role=="button")|.ref' 2>/dev/null | head -1)
[ -z "$ref" ] && { echo "no upload ref"; exit 1; }
for f in "$@"; do
  tools cloud_browser upload-file --lease-id=$L --tab-id=1 --ref=$ref --file-path "$f" --json >/dev/null 2>&1
  sleep 0.4
done
b=$(tools cloud_browser find --lease-id=$L --tab-id=1 --query "Commit changes" --json 2>&1 \
    | jq -r '.[]|select(.role=="button")|.ref' 2>/dev/null | head -1)
[ -z "$b" ] && { echo "no commit button"; exit 1; }
tools cloud_browser click --lease-id=$L --tab-id=1 --ref=$b --json >/dev/null 2>&1
sleep 8
url=$(tools cloud_browser execute-js --lease-id=$L --tab-id=1 --script "return location.href" 2>&1 | head -1)
echo "result: $url"
