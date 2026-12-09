import json, hashlib, pathlib, csv, sys
sys.path.insert(0, ".")
RUN = pathlib.Path(".")
def sha(p): return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
INST = {"7205": ("easy", "pytest-dev__pytest-7205"), "10051": ("medium", "pytest-dev__pytest-10051"), "5631": ("medium", "pytest-dev__pytest-5631")}
CMAP = {l.split()[0]: (l.split()[1], l.split()[2]) for l in (RUN/"candidate_map.txt").read_text().splitlines() if l.strip()}
REV = json.loads((RUN/"reviews.json").read_text()) if (RUN/"reviews.json").exists() else {}
ctrl = {n: {k: json.loads((RUN/f"grades/{n}/{k}.json").read_text())["passed"] for k in ("baseline", "reference")} for n in INST}
rows = []
for n, (band, iid) in INST.items():
    for tier in ("low", "medium"):
        lab = f"{n}-{tier}"
        raw = (RUN/f"responses/{lab}.raw").read_bytes(); j = json.loads(raw)
        meta = json.loads((RUN/f"responses/{lab}.meta.json").read_text()); g = meta["generation_record"]["data"]
        jev = next(s["data"] for s in j["openrouter_metadata"]["pipeline"] if s["name"] == "jev-router")
        chosen = next((c for c in jev["candidates"] if c["model"] == g["model"]), {})
        pa = json.loads((RUN/f"patches/{lab}.json").read_text())
        gr = RUN/f"grades/{n}/{lab}.json"; gr = json.loads(gr.read_text()) if gr.exists() else None
        cand, csha = CMAP.get(lab, (None, None)); rv = REV.get(lab, {})
        req = len(json.loads((RUN/f"tasks/{n}/required-tests.json").read_text()))
        rows.append({
          "task": iid, "study_band": band, "route": tier, "request_id": lab, "candidate_id": cand,
          "base_commit": (RUN/f"tasks/{n}/base.txt").read_text().strip(),
          "prompt_sha256": sha(f"prompts/{n}.prompt.txt"), "prompt_bytes": len((RUN/f"prompts/{n}.prompt.txt").read_bytes()),
          "test_sha256": sha(f"tasks/{n}/test.patch"), "required_tests_sha256": sha(f"tasks/{n}/required-tests.json"),
          "grader_image": (RUN/f"tasks/{n}/grader-image.txt").read_text().strip(),
          "router": "openrouter/auto-code", "plugin": "auto-router", "cost_tier_echoed": jev.get("cost_tier"), "cost_tier_requested": tier, "cost_tier_echoed_expected": {"low": "auto-code-low", "medium": "auto-code"}[tier], "cost_tier_accepted": jev.get("cost_tier") == {"low": "auto-code-low", "medium": "auto-code"}[tier], "router_policy_version": jev.get("version"), "router_selection_probabilities": jev.get("selection_probabilities"), "router_evaluations": jev.get("evaluations"), "router_pool_model_count": jev.get("pool_model_count"),
          "router_reason": jev.get("reason"), "router_effort": chosen.get("effort"), "router_estimated_cost_usd": chosen.get("estimated_cost"),
          "router_resolved_models": jev.get("resolved_models"), "router_candidates": jev.get("candidates"),
          "max_price_prompt_per_M": meta["bounds"]["max_price_prompt_per_M"], "max_price_completion_per_M": 8.5,
          "excluded_models": meta["request_body_sans_prompt"]["plugins"][0]["excluded_models"],
          "worst_case_usd": meta["bounds"]["worst_case_usd"], "input_token_bound": meta["bounds"]["input_token_bound"],
          "output_limit": 8192, "buyer_cap_usd": "0.10", "session_id": meta["session_id"],
          "generation_id": meta["generation_id"], "model": g["model"], "provider": g["provider_name"],
          "request_start_utc": meta["t_start"], "client_seconds": meta["wall_s"], "or_generation_time_ms": g.get("generation_time"),
          "input_tokens": g.get("native_tokens_prompt"), "output_tokens": g.get("native_tokens_completion"), "reasoning_tokens": g.get("native_tokens_reasoning"),
          "cache_write_tokens": j["usage"]["prompt_tokens_details"].get("cache_write_tokens"),
          "finish": g.get("finish_reason"), "content_chars": len(j["choices"][0]["message"].get("content") or ""),
          "settled_usd": g["total_cost"], "response_usage_cost_usd": j["usage"]["cost"],
          "cost_reconciled": abs(g["total_cost"] - j["usage"]["cost"]) < 1e-9,
          "raw_response_sha256": hashlib.sha256(raw).hexdigest(),
          "submission": pa["status"], "diff_sha256": sha(f"patches/{lab}.diff") if (RUN/f"patches/{lab}.diff").exists() else None,
          "test_count": req, "tests_passed": gr["passed"] if gr else None, "passed": bool(gr and gr["solved"]),
          "pytest_exit": gr.get("PYTEST_EXIT") if gr else None,
          "control_baseline_passed": ctrl[n]["baseline"], "control_reference_passed": ctrl[n]["reference"],
          "candidate_sha": csha, **rv})
json.dump(rows, open("ledger.json", "w"), indent=2)
for r in rows: print(r["request_id"], r["model"], r["provider"], r["settled_usd"], r["submission"], r["tests_passed"], "/", r["test_count"], r["passed"], r.get("confidence_out_of_5"))
print("total", sum(r["settled_usd"] for r in rows))
