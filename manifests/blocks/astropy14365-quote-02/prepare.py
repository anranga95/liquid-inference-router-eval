"""Emit four frozen Architect request bodies locally. No credentials or network."""
import hashlib
import json
from pathlib import Path
import sys

block = Path(__file__).resolve().parent
spec = json.loads((block / "block.json").read_text())
fixture = block.parents[1] / "astropy" / "14365"
prompt = (fixture / "prompt.txt").read_bytes()
grader = b"".join((fixture / name).read_bytes() for name in
                  ("test.patch", "required-tests.json", "grader-image.txt"))
for data, key in ((prompt, "prompt_sha256"), (grader, "tests_sha256")):
    if hashlib.sha256(data).hexdigest() != spec[key]:
        raise SystemExit(f"Frozen fixture mismatch: {key}")
destination = Path(sys.argv[1])
destination.mkdir(parents=True, exist_ok=False)
for arm in spec["architect_dispatch_order"]:
    payload = {"model": f"architect.auto:{arm}", "messages": [
        {"role": "user", "content": prompt.decode("utf-8")}],
        "exchange": {"cap_usd": spec["planned_buyer_cap_usd"], "response_cache": False}}
    (destination / f"{arm}.json").write_text(json.dumps(payload) + "\n")
