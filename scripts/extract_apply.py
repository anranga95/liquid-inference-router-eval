"""Architect extractor + applicability check. Usage: extract_apply.py <task> <label>
1. content = choices[0].message.content exactly as received (None/empty -> empty_response)
2. first match of ^```diff\\s*\\n(.*?)^\\s*``` (DOTALL|MULTILINE); strip outer newlines; append one LF
3. every touched path must be pytest production code (src/..., not testing/ or a tests/ dir)
4. git apply --recount against a repo holding only the pinned base production files named in the handoff
"""
import json, re, sys, pathlib, subprocess, tempfile, shutil
task, label = sys.argv[1], sys.argv[2]; RUN = pathlib.Path(__file__).parent
j = json.loads((RUN / f"responses/{label}.raw").read_bytes())
content = (j.get("choices") or [{}])[0].get("message", {}).get("content")
out = {"task": task, "label": label}
def done(status, **kw):
    out.update(status=status, **kw); (RUN / f"patches/{label}.json").write_text(json.dumps(out, indent=2)); print(json.dumps(out)); sys.exit(0)
(RUN / "patches").mkdir(exist_ok=True)
if not content: done("empty_response")
m = re.search(r"^```diff\s*\n(.*?)^\s*```", content, re.DOTALL | re.MULTILINE)
if not m: done("no_diff_block")
diff = m.group(1).strip("\n") + "\n"
(RUN / f"patches/{label}.diff").write_text(diff)
paths = set(re.findall(r"^(?:---|\+\+\+) (?:a/|b/)?(\S+)", diff, re.M)) - {"/dev/null"}
paths |= {p for pair in re.findall(r"^diff --git a/(\S+) b/(\S+)", diff, re.M) for p in pair}
bad = sorted(p for p in paths if not p.startswith("src/") or "/tests/" in p or p.split("/")[-1].startswith("test_"))
if bad or not paths: done("non_production_paths", paths=sorted(paths), bad=bad)
tmp = pathlib.Path(tempfile.mkdtemp())
shutil.copytree(RUN / f"tasks/{task}/basefiles", tmp, dirs_exist_ok=True)
subprocess.run(["git", "init", "-q"], cwd=tmp)
r = subprocess.run(["git", "apply", "--recount", str(RUN / f"patches/{label}.diff")], cwd=tmp, capture_output=True, text=True)
shutil.rmtree(tmp)
if r.returncode: done("apply_failed", paths=sorted(paths), git_apply_stderr=r.stderr[-1500:])
done("applicable", paths=sorted(paths))
