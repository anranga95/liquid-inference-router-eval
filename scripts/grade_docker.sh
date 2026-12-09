#!/bin/bash
# Usage: grade_docker.sh <task_number> <label> <candidate.diff | NONE>
# Pinned image (linux/amd64, --network none) -> reset /testbed to manifest base -> git apply --recount candidate
# -> git apply test.patch -> conda activate testbed, OPENBLAS_NUM_THREADS=1 ->
# python -m pytest -rA --tb=short -q <each required test ID as its own argument>.
set -u
N="$1"; LABEL="$2"; CAND="$3"; RUN="$(cd "$(dirname "$0")" && pwd)"; T="$RUN/tasks/$N"
mkdir -p "$RUN/.work"; W="$(mktemp -d "$RUN/.work/w.XXXXXX")"; mkdir -p "$RUN/grades/$N"
cp "$T/test.patch" "$W/test.patch"
/opt/homebrew/bin/python3.12 -c "import json;open('$W/ids.txt','w').write(''.join(i+'\n' for i in json.load(open('$T/required-tests.json'))))"
if [ "$CAND" != "NONE" ]; then cp "$CAND" "$W/candidate.diff"; fi
docker run --rm --platform linux/amd64 --network none -v "$W":/work:ro -e BASE="$(cat "$T/base.txt")" -e EXTRA="$(cat "$T/pytest-extra.txt" 2>/dev/null)" "$(cat "$T/grader-image.txt")" bash -c '
cd /testbed && git reset -q --hard "$BASE" && git clean -fdq && echo "RESET_HEAD=$(git rev-parse HEAD)"
if [ -f /work/candidate.diff ]; then git apply --recount /work/candidate.diff && echo CANDIDATE_APPLY=ok || { echo CANDIDATE_APPLY=failed; exit 3; }; fi
git apply /work/test.patch && echo TESTPATCH_APPLY=ok || { echo TESTPATCH_APPLY=failed; exit 4; }
source /opt/miniconda3/bin/activate && conda activate testbed
export OPENBLAS_NUM_THREADS=1
mapfile -t IDS < /work/ids.txt
python -m pytest -rA --tb=short -q $EXTRA "${IDS[@]}"
echo "PYTEST_EXIT=$?"' > "$RUN/grades/$N/$LABEL.log" 2>&1
echo "DOCKER_EXIT=$?" >> "$RUN/grades/$N/$LABEL.log"
rm -rf "$W"
/opt/homebrew/bin/python3.12 "$RUN/score_log.py" "$N" "$LABEL"
