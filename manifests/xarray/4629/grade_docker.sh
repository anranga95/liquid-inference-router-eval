#!/bin/bash
# Usage: grade_docker.sh <task_number> <label> <candidate.diff | NONE>
# SWE-bench image pinned by digest (linux/amd64, --network none) -> reset /testbed to the frozen base
# -> git apply --recount candidate -> git apply test.patch -> conda activate testbed, OPENBLAS_NUM_THREADS=1
# -> python -m pytest -rA --tb=short -q <each required test ID>. Same pytest command as the December pilot's grader.
set -u
N="$1"; LABEL="$2"; CAND="$3"; RUN="$(cd "$(dirname "$0")" && pwd)"; T="$RUN/tasks/$N"
mkdir -p "$RUN/.work" "$RUN/grades/$N"; W="$(mktemp -d "$RUN/.work/w.XXXXXX")"
cp "$T/test.patch" "$W/test.patch"
python3 -c "import json;open('$W/ids.txt','w').write(''.join(i+'\n' for i in json.load(open('$T/required-tests.json'))))"
if [ "$CAND" != "NONE" ]; then cp "$CAND" "$W/candidate.diff"; fi
IMAGE="$(cut -d@ -f2 "$T/grader-image.txt")"
docker run --rm --platform linux/amd64 --network none -v "$W":/work:ro -e BASE="$(cat "$T/base.txt")" "$IMAGE" bash -c '
cd /testbed && git reset -q --hard "$BASE" && git clean -fdq && echo "RESET_HEAD=$(git rev-parse HEAD)"
if [ -f /work/candidate.diff ]; then git apply --recount /work/candidate.diff && echo CANDIDATE_APPLY=ok || { echo CANDIDATE_APPLY=failed; exit 3; }; fi
git apply /work/test.patch && echo TESTPATCH_APPLY=ok || { echo TESTPATCH_APPLY=failed; exit 4; }
source /opt/miniconda3/bin/activate && conda activate testbed
export OPENBLAS_NUM_THREADS=1
mapfile -t IDS < /work/ids.txt
python -m pytest -rA --tb=short -q "${IDS[@]}"
echo "PYTEST_EXIT=$?"' > "$RUN/grades/$N/$LABEL.log" 2>&1
echo "DOCKER_EXIT=$?" >> "$RUN/grades/$N/$LABEL.log"
rm -rf "$W"
python3 - "$RUN/grades/$N/$LABEL.log" "$T/required-tests.json" <<'PY'
import json, re, sys
log = re.sub(r'\x1b\[[0-9;]*m', '', open(sys.argv[1]).read()); req = json.load(open(sys.argv[2]))
passed = {t for t in req if re.search(r'^PASSED ' + re.escape(t) + r'\s*$', log, re.M)}
m = re.search(r'PYTEST_EXIT=(\d+)', log)
out = {'tests_required': len(req), 'tests_passed': len(passed), 'test_exit': int(m.group(1)) if m else None,
       'candidate_apply': 'failed' if 'CANDIDATE_APPLY=failed' in log else 'ok' if 'CANDIDATE_APPLY=ok' in log else 'none',
       'failing': sorted(set(req) - passed)}
out['solved'] = out['test_exit'] == 0 and out['tests_passed'] == out['tests_required']
json.dump(out, open(sys.argv[1][:-4] + '.json', 'w'), indent=1); print(json.dumps({k: v for k, v in out.items() if k != 'failing'}), len(out['failing']), 'failing')
PY
