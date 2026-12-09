"""Deterministic rule (mirrors LI #1308): content exactly as received; if it contains a ``` fence,
use the body of the first fenced block, else the whole content; ensure a trailing newline; it must parse
and define top-level `class bucket`; replace the base `class bucket` (lineno..end_lineno) in more.py.
Usage: splice.py <content_file> <base_more.py> <out_more.py>"""
import ast, sys, re
content = open(sys.argv[1]).read()
if "```" in content:
    m = re.search(r"```[^\n]*\n(.*?)\n?```", content, re.S)
    if not m: print("EXTRACT: unterminated fence"); sys.exit(2)
    content = m.group(1)
if not content.strip(): print("EXTRACT: empty"); sys.exit(2)
if not content.endswith("\n"): content += "\n"
try: mod = ast.parse(content)
except SyntaxError as e: print("EXTRACT: syntax error", e); sys.exit(3)
if not any(isinstance(n, ast.ClassDef) and n.name == "bucket" for n in mod.body): print("EXTRACT: no class bucket"); sys.exit(4)
base = open(sys.argv[2]).read(); lines = base.splitlines(keepends=True)
node = next(n for n in ast.parse(base).body if isinstance(n, ast.ClassDef) and n.name == "bucket")
new = "".join(lines[:node.lineno - 1]) + content + "".join(lines[node.end_lineno:])
open(sys.argv[3], "w").write(new); print("SPLICE: ok")
