import json, re, sys, pathlib
n, label = sys.argv[1], sys.argv[2]
RUN = pathlib.Path(__file__).parent
req = json.loads((RUN/f"tasks/{n}/required-tests.json").read_text())
log = re.sub(r"\x1b\[[0-9;]*m", "", (RUN/f"grades/{n}/{label}.log").read_text())
passed = {l[len("PASSED "):].strip() for l in log.splitlines() if l.startswith("PASSED ")}
# pytest 3.x (-v): "<id> PASSED   [ nn%]" lines; -rA there prints no per-test PASSED summary
passed |= {m.group(1) for m in re.finditer(r"^(\S+::\S.*?) PASSED(?:\s+\[\s*\d+%\])?\s*$", log, re.M)}
ok = [t for t in req if t in passed]
missing = [t for t in req if t not in passed]
meta = {k: v for k, v in re.findall(r"^(RESET_HEAD|CANDIDATE_APPLY|TESTPATCH_APPLY|PYTEST_EXIT|DOCKER_EXIT)=(\S+)", log, re.M)}
res = {"task": n, "label": label, "required": len(req), "passed": len(ok), "solved": len(ok) == len(req), "not_passed": missing, **meta}
(RUN/f"grades/{n}/{label}.json").write_text(json.dumps(res, indent=2))
print(json.dumps({k: res[k] for k in ("task","label","required","passed","solved")} | meta | {"not_passed_first3": missing[:3]}))
