import json, sys
sys.path.insert(0, ".")
from or_client import post, get
SAFE = {"max_price": {"prompt": "0", "completion": "0", "request": "0", "image": "0", "audio": "0"}}
def body(plugin):
    return {"model": "openrouter/auto", "messages": [{"role": "user", "content": "ping"}],
            "max_tokens": 16, "provider": SAFE, "plugins": [plugin]}
NOMATCH = ["zz-nonexistent-author/zz-nonexistent-model"]
probes = {
  "bogus_tier": {"id": "auto-router", "cost_tier": "zz_bogus", "allowed_models": NOMATCH, "excluded_models": ["*/*"]},
  "low_tier":   {"id": "auto-router", "cost_tier": "low", "allowed_models": NOMATCH, "excluded_models": ["*/*"]},
  "medium_tier":{"id": "auto-router", "cost_tier": "medium", "allowed_models": NOMATCH, "excluded_models": ["*/*"]},
  "unknown_field":{"id": "auto-router", "cost_tier": "low", "zz_unknown_field": True, "allowed_models": NOMATCH, "excluded_models": ["*/*"]},
}
s0, k0 = get("/key"); u0 = json.loads(k0)["data"]["usage"]
out = {}
for name, pl in probes.items():
    r = post("/chat/completions", body(pl), headers={"X-OpenRouter-Metadata": "enabled"}, timeout=60)
    out[name] = {"plugin": pl, "status": r["status"], "body": r["raw"].decode(errors="replace")[:1500]}
    print(name, r["status"], r["raw"].decode(errors="replace")[:400]); print()
s1, k1 = get("/key"); u1 = json.loads(k1)["data"]["usage"]
out["key_usage_before"] = u0; out["key_usage_after"] = u1
print("key usage before/after:", u0, u1)
json.dump(out, open("preflight/schema_probes.json", "w"), indent=2)
