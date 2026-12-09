"""One fresh single-turn openrouter/auto-code request; no retries. Usage: run_request.py <task> <tier>"""
import hashlib, json, sys, time, secrets, pathlib
sys.path.insert(0, ".")
from or_client import post, get
EXPECTED = {"7205": "b7663a05cf0f75659e5b52906868aee1fe5e5687d2d31cff4f279dfa06bb1718", "10051": "e01bf966fb9336b887732d575ff4d8b940583fefc9739952a2b722f9011557fc", "5631": "1e46bd80abd1202112cf71fe45db1fa67c2c1b161117e4f5094b7f5a8774740d"}
task, tier = sys.argv[1], sys.argv[2]; assert tier in ("low", "medium"); label = f"{task}-{tier}"
bounds = json.load(open("preflight/bounds.json"))[task]
assert bounds["worst_case_usd"] <= 0.10
prompt = pathlib.Path(f"prompts/{task}.prompt.txt").read_bytes()
assert hashlib.sha256(prompt.decode("utf-8").encode("utf-8")).hexdigest() == EXPECTED[task], "prompt hash mismatch"
ledger = pathlib.Path("responses"); ledger.mkdir(exist_ok=True)
spent = sum(json.loads(p.read_text())["generation_record"]["data"]["total_cost"] for p in ledger.glob("*.meta.json") if json.loads(p.read_text()).get("generation_record"))
assert spent + bounds["worst_case_usd"] <= 0.60, f"total cap: spent {spent}"
assert not (ledger / f"{label}.raw").exists(), "already dispatched; no retries"
session_id = "orpyt1-" + secrets.token_hex(8)
excluded = ["perplexity/*"] + bounds["cache_write_violators_excluded"]
body = {"model": "openrouter/auto-code", "messages": [{"role": "user", "content": prompt.decode("utf-8")}],
        "max_tokens": 8192, "session_id": session_id,
        "provider": {"max_price": {"prompt": str(bounds["max_price_prompt_per_M"]), "completion": str(bounds["max_price_completion_per_M"]),
                                   "request": "0", "image": "0", "audio": "0"}},
        "plugins": [{"id": "auto-router", "cost_tier": tier, "excluded_models": excluded}]}
k0 = json.loads(get("/key")[1])["data"]["usage"]
r = post("/chat/completions", body, headers={"X-OpenRouter-Metadata": "enabled"}, timeout=900)
(ledger / f"{label}.raw").write_bytes(r["raw"])
meta = {k: r[k] for k in ("status", "t_start", "t_end", "wall_s")}
meta["headers"] = {k: v for k, v in r["headers"].items() if k.lower() not in ("set-cookie", "authorization")}
meta["request_body_sans_prompt"] = {**body, "messages": [{"role": "user", "content": f"<prompts/{task}.prompt.txt sha256={EXPECTED[task]}>"}]}
meta.update(task=task, tier=tier, label=label, session_id=session_id, bounds=bounds)
try: j = json.loads(r["raw"]); gid = j.get("id")
except Exception: j, gid = None, None
meta["generation_id"] = gid; gen = None
if gid:
    for _ in range(30):
        s, g = get(f"/generation?id={gid}")
        if s == 200: gen = json.loads(g); break
        time.sleep(3)
meta["generation_record"] = gen; meta["key_usage_before"] = k0
(ledger / f"{label}.meta.json").write_text(json.dumps(meta, indent=2))
g = (gen or {}).get("data", {}); u = (j or {}).get("usage", {})
print(json.dumps({"label": label, "status": r["status"], "wall_s": r["wall_s"], "gen": gid, "model": g.get("model"), "provider": g.get("provider_name"),
                  "in/out/reason": [g.get("native_tokens_prompt"), g.get("native_tokens_completion"), g.get("native_tokens_reasoning")],
                  "finish": g.get("finish_reason"), "billed": g.get("total_cost"), "usage_cost": u.get("cost"),
                  "content_chars": len(((j or {}).get("choices") or [{}])[0].get("message", {}).get("content") or "")}))
if g.get("total_cost") is not None and g["total_cost"] > 0.10: print("STOP: exceeded per-request cap"); sys.exit(9)
