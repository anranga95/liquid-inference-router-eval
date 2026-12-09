#!/bin/bash
# Usage: grade.sh <tree_root> <label>. Overlays tests/test_more.py from 67fcf64 (sha c7c87a4a...),
# runs BucketTests (LI's solve criterion) then full tests.test_more, network-denied, Python 3.12.
set -u
TREE="$1"; LABEL="$2"; G="$(cd "$(dirname "$0")" && pwd)"; W="$(mktemp -d)"
cp -R "$TREE/more_itertools" "$W/more_itertools"; mkdir -p "$W/tests"
cp "$G/test_more_overlay.py" "$W/tests/test_more.py"; cp "$G/__init__.py" "$W/tests/__init__.py"
cd "$W"; SB='(version 1)(allow default)(deny network*)'; PY=/opt/homebrew/bin/python3.12
echo "== [$LABEL] BucketTests =="
sandbox-exec -p "$SB" env -i PATH=/usr/bin:/bin PYTHONDONTWRITEBYTECODE=1 perl -e "alarm shift; exec @ARGV" 300 $PY -E -s -B -m unittest -v tests.test_more.BucketTests 2>&1 | tail -20; echo "bucket_exit=${PIPESTATUS[0]}"
echo "== [$LABEL] full test_more =="
sandbox-exec -p "$SB" env -i PATH=/usr/bin:/bin PYTHONDONTWRITEBYTECODE=1 perl -e "alarm shift; exec @ARGV" 600 $PY -E -s -B -m unittest tests.test_more 2>&1 | tail -4; echo "full_exit=${PIPESTATUS[0]}"
rm -rf "$W"
