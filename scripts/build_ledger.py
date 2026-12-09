import csv, hashlib, json, pathlib, re, subprocess
RUN = pathlib.Path(".")
def sha(p): return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def gh(args): return json.loads(subprocess.check_output(["gh"] + args))
REPO = "anranga95/liquid-inference-router-eval"
COMMON = {
  "issue": "more-itertools/more-itertools#1344",
  "upstream_repo": "more-itertools/more-itertools",
  "base_sha": "08dca284ba5446a026afdc34067b658f9da989eb",
  "grader_reference_fix_sha": "f42daddf205f335fea6e200dad46049f33e71221",
  "prompt_sha256": sha("prompt.md"),
  "prompt_bytes": pathlib.Path("prompt.md").stat().st_size,
  "heldout_tests_sha256": sha("grader/test_issue1344_heldout.py"),
  "existing_tests_sha256": sha("grader/base_tests/test_more.py"),
  "grader_script_sha256": sha("grader/grade.sh"),
  "apply_rule_sha256": sha("apply_and_grade.sh"),
  "test_command": "sandbox-exec (deny network*) python3.12 -E -s -m unittest -v tests.test_issue1344_heldout ; ... -m unittest tests.test_more",
  "api_endpoint": "POST /api/v1/chat/completions",
  "requested_router_slug": "openrouter/auto",
  "plugin": "auto-router",
  "max_tokens": 8192,
  "provider_max_price_usd_per_M": {"prompt": "2", "completion": "8.5", "request": "0", "image": "0", "audio": "0"},
  "excluded_models": ["perplexity/*"],
  "budget_per_request_usd": 0.10,
  "budget_total_usd": 0.20,
  "worst_case_bound_usd": round(12000*2e-6 + 8192*8.5e-6, 6),
  "worst_case_assumptions": "input <= 12000 tokens (prompt is 10214 bytes; tokens <= bytes + template margin); output incl. reasoning <= max_tokens (documented 'on most providers'); no in-box catalog model's cache-write or internal-reasoning rate breaks the bound; no tools/web search sent",
}
REQ = [("req-low", "low", None), ("req-medium", "medium", "cand-4f3bce")]
rows = []
for label, tier, cand in REQ:
    meta = json.loads((RUN/f"responses/{label}.meta.json").read_text())
    raw = (RUN/f"responses/{label}.raw").read_bytes()
    j = json.loads(raw); ch = j["choices"][0]; u = j.get("usage", {})
    g = (meta.get("generation_record") or {}).get("data") or {}
    jev = next((s["data"] for s in j.get("openrouter_metadata", {}).get("pipeline", []) if s.get("name") == "jev-router"), {})
    chosen = next((c for c in jev.get("candidates", []) if c["model"] == g.get("model")), {})
    grade = (RUN/f"grades/{label}.txt")
    gt = grade.read_text() if grade.exists() else ""
    def m(rx):
        x = re.search(rx, gt); return x.group(1) if x else None
    ran = re.findall(r"Ran (\d+) tests", gt)
    content = ch["message"].get("content")
    patch = RUN/f"patches/{label}.diff"
    r = {**COMMON,
      "request_id": label, "candidate_id": cand, "requested_cost_tier": tier,
      "cost_tier_accepted": jev.get("cost_tier") == tier, "cost_tier_echoed": jev.get("cost_tier"),
      "session_id": meta["session_id"], "http_status": meta["status"],
      "generation_id": meta["generation_id"], "upstream_id": g.get("upstream_id"),
      "served_model_response": j.get("model"), "served_model_generation": g.get("model"),
      "provider": g.get("provider_name"), "provider_response": j.get("provider"),
      "router_stage": "jev-router", "router_reason": jev.get("reason"), "router_pipeline": jev.get("pipeline"),
      "router_effort_for_served_model": chosen.get("effort", "unknown"), "router_capability_tier": chosen.get("tier"),
      "router_estimated_cost_usd": chosen.get("estimated_cost"),
      "router_resolved_models": jev.get("resolved_models"), "router_candidates": jev.get("candidates"),
      "request_start_utc": meta["t_start"], "request_end_utc": meta["t_end"], "client_wall_s": meta["wall_s"],
      "generation_created_at": g.get("created_at"), "or_generation_time_ms": g.get("generation_time"), "or_latency_ms": g.get("latency"),
      "input_tokens_native": g.get("native_tokens_prompt"), "output_tokens_native": g.get("native_tokens_completion"),
      "reasoning_tokens_native": g.get("native_tokens_reasoning"), "cached_tokens": u.get("prompt_tokens_details", {}).get("cached_tokens"),
      "input_tokens_normalized": g.get("tokens_prompt"), "output_tokens_normalized": g.get("tokens_completion"),
      "finish_reason": ch.get("finish_reason"), "native_finish_reason": ch.get("native_finish_reason"),
      "visible_content_chars": len(content) if content else 0,
      "billed_cost_usd_generation": g.get("total_cost"), "cost_usd_response_usage": u.get("cost"),
      "cost_reconciled": g.get("total_cost") == u.get("cost"),
      "raw_response_sha256": hashlib.sha256(raw).hexdigest(),
      "patch_sha256": sha(patch) if patch.exists() else None,
      "patch_applied": ("APPLY" in gt) or (patch.exists() and bool(gt)),
      "heldout_tests_ran": int(ran[0]) if ran else None, "heldout_exit": int(m(r"heldout_exit=(\d+)")) if m(r"heldout_exit=(\d+)") else None,
      "existing_tests_ran": int(ran[1]) if len(ran) > 1 else None, "existing_exit": int(m(r"existing_exit=(\d+)")) if m(r"existing_exit=(\d+)") else None,
    }
    r["outcome"] = ("solved" if r["heldout_exit"] == 0 and r["existing_exit"] == 0 else
                    "no_patch_empty_content_length_exhausted_by_reasoning" if not content else "failed")
    r["solved"] = r["outcome"] == "solved"
    rows.append(r)
json.dump(rows, open("ledger_draft.json", "w"), indent=2)
print(json.dumps([{k: r[k] for k in ("request_id","served_model_generation","provider","billed_cost_usd_generation","cost_reconciled","outcome","heldout_tests_ran","existing_tests_ran","router_estimated_cost_usd","router_effort_for_served_model")} for r in rows], indent=1))
