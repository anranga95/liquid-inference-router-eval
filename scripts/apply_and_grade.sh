#!/bin/bash
# Deterministic rule: take choices[0].message.content exactly as received; extract the FIRST
# fenced block opened by a line "```diff" up to the next line "```"; apply with
# `git apply --recount -p1` (no fuzz, offsets allowed) onto a clean checkout of base 08dca28.
# Any failure = outcome recorded, no repair.
set -u
LABEL="$1"; RUN="$(pwd)"; UP="$RUN/../upstream-more-itertools"
mkdir -p patches grades
/opt/homebrew/bin/python3.12 - "$LABEL" <<'PY'
import json, sys, re, pathlib
lab = sys.argv[1]
j = json.loads(pathlib.Path(f"responses/{lab}.raw").read_bytes())
c = j["choices"][0]["message"].get("content")
p = pathlib.Path(f"patches/{lab}.diff")
if not c:
    print("EXTRACT: empty content"); p.unlink(missing_ok=True); sys.exit(0)
lines = c.split("\n"); out = None
for i, l in enumerate(lines):
    if l.strip() == "```diff":
        for k in range(i + 1, len(lines)):
            if lines[k].strip() == "```":
                out = "\n".join(lines[i + 1:k]) + "\n"; break
        break
if out is None:
    print("EXTRACT: no diff block"); p.unlink(missing_ok=True); sys.exit(0)
p.write_text(out); print("EXTRACT: ok", len(out), "bytes")
PY
if [ ! -f "patches/$LABEL.diff" ]; then echo "OUTCOME: no_patch"; exit 0; fi
WT="$RUN/tree-$LABEL"; rm -rf "$WT"; git -C "$UP" worktree prune
git -C "$UP" worktree add -q "$WT" 08dca284ba5446a026afdc34067b658f9da989eb
if git -C "$WT" apply --recount -p1 --verbose "$RUN/patches/$LABEL.diff"; then
  echo "APPLY: ok"; git -C "$WT" diff --stat
  "$RUN/grader/grade.sh" "$WT" "$LABEL" | tee "grades/$LABEL.txt"
else
  echo "OUTCOME: patch_does_not_apply"
fi
