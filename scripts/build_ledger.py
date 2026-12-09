import hashlib, json, pathlib, re, sys
def sha(p): return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
REVIEWS = json.loads(pathlib.Path("reviews.json").read_text()) if pathlib.Path("reviews.json").exists() else {}
CAND = {"req-low": "cand-1de2be", "req-medium": "cand-d3ded0"}
SHAS = {"cand-1de2be": "7f8a91b2a361afd388e248a96f2595c8a27e5fd5", "cand-d3ded0": "7b7c64aa990162561967c4783c6e2852d7e943d1"}
COMMON = {
  "issue": "more-itertools/more-itertools#1308", "upstream_repo": "more-itertools/more-itertools",
  "base_sha": "1ea82a711c69f590054987b5cb194157f8ce8ac4", "grader_test_revision": "67fcf640477c78605580f5ee703a54c73c1e7a8a",
  "prompt_source": "LI frozen prompt manifests/more-itertools-1308-prompt.txt (results/december-pilot)",
  "prompt_sha256": sha("prompt.txt"), "prompt_bytes": pathlib.Path("prompt.txt").stat().st_size,
  "test_overlay_sha256": sha("grader/test_more_overlay.py"), "grader_script_sha256": sha("grader/grade.sh"),
  "splice_rule_sha256": sha("splice.py"), "splice_rule_reproduces_LI_candidate12_bytes": True,
  "solve_criterion": "tests.test_more.BucketTests (LI's criterion); full tests.test_more also run",
  "test_command": "sandbox-exec (deny network*) python3.12 -E -s -B -m unittest -v tests.test_more.BucketTests ; ... -m unittest tests.test_more",
  "api_endpoint": "POST /api/v1/chat/completions", "requested_router_slug": "openrouter/auto", "plugin": "auto-router",
  "max_tokens": 8192, "provider_max_price_usd_per_M": {"prompt": "2", "completion": "8.5", "request": "0", "image": "0", "audio": "0"},
  "excluded_models": ["perplexity/*"], "budget_per_request_usd": 0.10, "budget_total_usd": 0.20,
  "worst_case_bound_usd": round(6000 * 2e-6 + 8192 * 8.5e-6, 6),
  "worst_case_assumptions": "input <= 6000 tokens (prompt 3982 bytes + margin); output incl. reasoning <= max_tokens ('most providers'); in-box cache-write/internal-reasoning rates checked; no tools/web search",
}
rows = []
for lab, tier in (("req-low", "low"), ("req-medium", "medium")):
    raw = pathlib.Path(f"responses/{lab}.raw").read_bytes(); j = json.loads(raw); meta = json.loads(pathlib.Path(f"responses/{lab}.meta.json").read_text())
    g = meta["generation_record"]["data"]; ch = j["choices"][0]; u = j["usage"]
    jev = next(s["data"] for s in j["openrouter_metadata"]["pipeline"] if s["name"] == "jev-router")
    chosen = next((c for c in jev["candidates"] if c["model"] == g["model"]), {})
    gt = pathlib.Path(f"grades/{lab}.txt").read_text()
    ran = [int(x) for x in re.findall(r"Ran (\d+) tests", gt)]
    be = int(re.search(r"bucket_exit=(\d+)", gt).group(1)); fe = int(re.search(r"full_exit=(\d+)", gt).group(1))
    c = CAND[lab]; rv = REVIEWS.get(c, {})
    rows.append({**COMMON, "request_id": lab, "candidate_id": c, "requested_cost_tier": tier,
      "cost_tier_echoed": jev.get("cost_tier"), "cost_tier_accepted": jev.get("cost_tier") == tier, "session_id": meta["session_id"],
      "http_status": meta["status"], "generation_id": meta["generation_id"], "upstream_id": g.get("upstream_id"),
      "served_model_response": j.get("model"), "served_model_generation": g["model"], "provider": g["provider_name"],
      "router_reason": jev.get("reason"), "router_effort_for_served_model": chosen.get("effort", "unknown"),
      "router_estimated_cost_usd": chosen.get("estimated_cost"), "router_resolved_models": jev.get("resolved_models"), "router_candidates": jev.get("candidates"),
      "request_start_utc": meta["t_start"], "request_end_utc": meta["t_end"], "client_wall_s": meta["wall_s"],
      "or_generation_time_ms": g.get("generation_time"), "or_latency_ms": g.get("latency"),
      "input_tokens_native": g.get("native_tokens_prompt"), "output_tokens_native": g.get("native_tokens_completion"),
      "reasoning_tokens_native": g.get("native_tokens_reasoning"), "cache_write_tokens": u["prompt_tokens_details"].get("cache_write_tokens"),
      "finish_reason": ch.get("finish_reason"), "visible_content_chars": len(ch["message"].get("content") or ""),
      "billed_cost_usd_generation": g["total_cost"], "cost_usd_response_usage": u["cost"], "cost_reconciled": g["total_cost"] == u["cost"],
      "raw_response_sha256": hashlib.sha256(raw).hexdigest(), "submission_sha256": sha(f"submissions/{lab}.content.txt"),
      "bucket_tests_ran": ran[0], "bucket_exit": be, "full_tests_ran": ran[1], "full_exit": fe,
      "solved": be == 0, "outcome": "solved" if be == 0 else "failed",
      "candidate_branch": f"openrouter/1308/candidate/{c}", "candidate_sha": SHAS[c], **rv})
json.dump(rows, open("ledger.json", "w"), indent=2)
print(json.dumps([{k: r.get(k) for k in ("request_id","served_model_generation","provider","billed_cost_usd_generation","outcome","reasoning_tokens_native","greptile_confidence","reviewed_sha_matches")} for r in rows], indent=1))
