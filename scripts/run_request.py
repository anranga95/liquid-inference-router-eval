"""One fresh single-turn openrouter/auto request. No retries. Usage: run_request.py <tier> <request_label>"""
import hashlib, json, sys, time, secrets, pathlib
sys.path.insert(0, ".")
from or_client import post, get

PROMPT_SHA = "14fbc312e7f37b194efdffe699a8e9147b212d9e18d0f3fcf9c8c97e2e6bdd78"
POLICY = {
    "max_tokens": 8192,
    "provider": {"max_price": {"prompt": "2", "completion": "8.5", "request": "0", "image": "0", "audio": "0"}},
    "excluded_models": ["perplexity/*"],
}
tier, label = sys.argv[1], sys.argv[2]
prompt = pathlib.Path("prompt.txt").read_bytes()
assert hashlib.sha256(prompt).hexdigest() == PROMPT_SHA, "prompt hash mismatch"
session_id = "or1308-" + secrets.token_hex(8)
body = {
    "model": "openrouter/auto",
    "messages": [{"role": "user", "content": prompt.decode()}],
    "max_tokens": POLICY["max_tokens"],
    "session_id": session_id,
    "provider": POLICY["provider"],
    "plugins": [{"id": "auto-router", "cost_tier": tier, "excluded_models": POLICY["excluded_models"]}],
}
out = pathlib.Path("responses"); out.mkdir(exist_ok=True)
k0 = json.loads(get("/key")[1])["data"]["usage"]
r = post("/chat/completions", body, headers={"X-OpenRouter-Metadata": "enabled"}, timeout=900)
(out / f"{label}.raw").write_bytes(r["raw"])  # unchanged first response bytes
meta = {k: r[k] for k in ("status", "t_start", "t_end", "wall_s")}
meta["headers"] = {k: v for k, v in r["headers"].items() if k.lower() not in ("set-cookie", "authorization")}
meta["request_body_sans_prompt"] = {**body, "messages": [{"role": "user", "content": f"<prompt.txt sha256={PROMPT_SHA}>"}]}
meta["tier"] = tier; meta["label"] = label; meta["session_id"] = session_id
try:
    j = json.loads(r["raw"]); gen_id = j.get("id")
except Exception:
    j = None; gen_id = None
meta["generation_id"] = gen_id
gen = None
if gen_id:
    for _ in range(20):
        s, g = get(f"/generation?id={gen_id}")
        if s == 200:
            gen = json.loads(g); break
        time.sleep(3)
meta["generation_record"] = gen
time.sleep(2)
meta["key_usage_before"] = k0
meta["key_usage_after"] = json.loads(get("/key")[1])["data"]["usage"]
(out / f"{label}.meta.json").write_text(json.dumps(meta, indent=2))
print(json.dumps({"label": label, "tier": tier, "status": r["status"], "wall_s": r["wall_s"], "gen_id": gen_id,
                  "model": (j or {}).get("model"), "provider": (j or {}).get("provider"),
                  "usage": (j or {}).get("usage"),
                  "finish": [c.get("finish_reason") for c in (j or {}).get("choices", [])],
                  "gen_total_cost": (gen or {}).get("data", {}).get("total_cost"),
                  "key_delta": meta["key_usage_after"] - k0}, indent=1))
