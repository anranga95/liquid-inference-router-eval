#!/bin/bash
# Usage: grade.sh <more_itertools_tree_root> <label>
# Runs (1) held-out #1344 regression and (2) base NumericRangeTests + full test_more
# against the given tree, in a network-denied sandbox, with Python 3.12, no installs.
set -u
TREE="$1"; LABEL="$2"
GRADER="$(cd "$(dirname "$0")" && pwd)"
BASE_TESTS="$GRADER/base_tests"
WORK="$(mktemp -d)"
cp -R "$TREE/more_itertools" "$WORK/more_itertools"
mkdir -p "$WORK/tests"
cp "$GRADER/test_issue1344_heldout.py" "$WORK/tests/"
cp "$BASE_TESTS"/__init__.py "$BASE_TESTS"/test_more.py "$WORK/tests/"
cd "$WORK"
SB='(version 1)(allow default)(deny network*)'
PY=/opt/homebrew/bin/python3.12
echo "== [$LABEL] heldout =="
sandbox-exec -p "$SB" env -i PATH=/usr/bin:/bin PYTHONDONTWRITEBYTECODE=1 perl -e "alarm shift; exec @ARGV" 300 $PY -E -s -m unittest -v tests.test_issue1344_heldout 2>&1 | tail -25; echo "heldout_exit=${PIPESTATUS[0]}"
echo "== [$LABEL] existing test_more =="
sandbox-exec -p "$SB" env -i PATH=/usr/bin:/bin PYTHONDONTWRITEBYTECODE=1 perl -e "alarm shift; exec @ARGV" 600 $PY -E -s -m unittest tests.test_more 2>&1 | tail -4; echo "existing_exit=${PIPESTATUS[0]}"
rm -rf "$WORK"
