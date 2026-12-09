#!/bin/bash
# Take choices[0].message.content exactly as received -> splice.py rule -> grade.sh. No repair.
set -u
LABEL="$1"; RUN="$(pwd)"; UP="$RUN/../upstream-more-itertools"; mkdir -p submissions grades
/opt/homebrew/bin/python3.12 -c "
import json,sys; j=json.load(open('responses/$LABEL.raw')); c=j['choices'][0]['message'].get('content') or ''
open('submissions/$LABEL.content.txt','w').write(c); print('content chars', len(c), 'fenced', '\`\`\`' in c)"
WT="$RUN/tree-$LABEL"; rm -rf "$WT"; git -C "$UP" worktree prune
git -C "$UP" worktree add -q "$WT" 1ea82a711c69f590054987b5cb194157f8ce8ac4
if /opt/homebrew/bin/python3.12 splice.py "submissions/$LABEL.content.txt" "$WT/more_itertools/more.py" "$WT/more_itertools/more.py"; then
  git -C "$WT" diff --stat; "$RUN/grader/grade.sh" "$WT" "$LABEL" | tee "grades/$LABEL.txt"
else echo "OUTCOME: unusable submission"; fi
