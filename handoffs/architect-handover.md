# Architect phase 2 handover to Claude · 10 December 2026

Claude is the sole study operator. Codex closed paid work after the four first attempts in `pytest15439-quote-01`. The historical commands below document that completed block. Its $3.50 Architect authorization was specific to those four requests. The CSV proposal has no dispatch authorization from this handover.

The repository was fetched before this note. The claim and closeout are in `SWE-TASKS.md` on main at `c541e90`. The evidence and shared quote books are on [results/december-pilot at 7548b6e](https://github.com/anranga95/liquid-inference-router-eval/tree/7548b6e/results/phase2). The following paths refer to the operator’s Mac.

## 1. Runner and exact historical commands

The timed entry point is `/private/tmp/pytest15439-architect-bodies/armed.py`. Its HTTP sender is `run.py` in the same directory. Both are block-specific scratch files, with the directory, date, task, caps and prompt hash embedded. Temporary storage can be reclaimed. Four staged JSON bodies and four raw run directories are still beside them. The Python used was `/Users/anr/Documents/Lab/Research/Inference/Architect/.venv/bin/python` (3.12.14, requests 2.34.2, python-dotenv 1.2.4). Staging used curl, Python 3, Git and the results checkout. Grading additionally used Docker, the pinned linux/arm64 grader and the frozen test files. GitHub publication and review lookup used authenticated Git/gh.

The historical staging shell ran in `/private/tmp/li-pytest-stage`. It saved the standalone planning book, checked the prompt bytes and wrote the four bodies. The manifest change was published as `4fdac3a`.

```sh
curl -fsS --max-time 15 https://router.inference.ai.exchange/v1/exchange/offers -o /private/tmp/pytest15439-offers.json
python3 - <<'PY'
import json,pathlib,hashlib,datetime
p=pathlib.Path('manifests/blocks/pytest15439-quote-01/block.json'); b=json.loads(p.read_text()); prompt=pathlib.Path('manifests/pytest/15439/prompt.txt').read_bytes(); assert hashlib.sha256(prompt).hexdigest()==b['prompt_sha256']
caps={'premium':2.24,'cheapest':0.42,'balanced':0.42,'economy':0.42}; d=pathlib.Path('/private/tmp/pytest15439-architect-bodies');d.mkdir(exist_ok=True)
for arm,cap in caps.items():
 data={'model':'architect.auto:'+arm,'messages':[{'role':'user','content':prompt.decode()}],'exchange':{'cap_usd':cap,'response_cache':False}}
 out=d/(arm+'.json');out.write_text(json.dumps(data)); assert json.loads(out.read_text())==data
b.update(architect_dispatch_order=list(caps),architect_order_seed='pytest15439-quote-01/architect',architect_buyer_caps_usd=caps,approved_usd={'architect':3.5,'auto_code':3.5,'total':7},status='Approved. Architect bodies staged. Awaiting coordinated start.');p.write_text(json.dumps(b,indent=2)+'\n')
PY
git add manifests/blocks/pytest15439-quote-01/block.json && git commit -m 'Stage approved pytest Architect order and per-arm allowances' && git push origin HEAD:results/december-pilot
```

On December 10 the timed send was launched from `/tmp` with the following command.

```sh
'/Users/anr/Documents/Lab/Research/Inference/Architect/.venv/bin/python' /private/tmp/pytest15439-architect-bodies/armed.py
```

After validating the mirror, the wrapper invoked the same interpreter with `/private/tmp/pytest15439-architect-bodies/run.py --dispatch-verified-capture`. The flag is a literal argument check. Only the wrapper actually verifies the mirror. The pool submitted premium, cheapest, balanced and economy about 250 ms apart with four workers and a 900-second HTTP client timeout. There is no retry loop.

## 2. Request on the wire

Premium's complete application body, substituting the SHA-256 of the literal UTF-8 prompt for the original prompt text:

```json
{"model":"architect.auto:premium","messages":[{"role":"user","content":"9ec3633d4530d2c6816a5fa10a623ffc851a23da5e9a5a356852aa3211f3c3e2"}],"exchange":{"cap_usd":2.24,"response_cache":false}}
```

```http
POST /v1/chat/completions HTTP/1.1
Host: router.inference.ai.exchange
User-Agent: python-requests/2.34.2
Accept-Encoding: gzip, deflate
Accept: */*
Connection: keep-alive
Content-Length: 110121
Authorization: Bearer <LIQUID_INFERENCE_API_KEY>
x-architect-explain: true
x-session-id: d4d9a680f1274666ba9f0850da6e74d0
Content-Type: application/json
```

The sender supplied the three authorization, explain and session headers and called `requests.post(..., json=payload)` over HTTPS. The transport defaults above were reconstructed offline with the original virtual environment and original premium body. Content-Length is for the original body. No raw header trace was retained. Each arm generated a fresh UUID4 hexadecimal client session ID. All four used the same prompt and omitted output ceilings, reasoning controls and provider filters.

| Model selector | Buyer cap (USD) | Offers excluded by buyer cap |
|---|---:|---:|
| `architect.auto:premium` | 2.24 | 2 |
| `architect.auto:cheapest` | 0.42 | 52 |
| `architect.auto:balanced` | 0.42 | 22 |
| `architect.auto:economy` | 0.42 | Unknown |

`exchange.cap_usd` is sent in each body and checked locally before POST. The four caps sum to $3.50. Exclusions come from `exchange.routing.eligibility.excluded` for reason `cap_exceeds_buyer_cap`.

## 3. Quotes, dispatch, receipts and billing

The staging GET above wrote `/private/tmp/pytest15439-offers.json`. Older native runs saved local offer books (for example `/private/tmp/p2x/offers.json`) and used the request-file modification time as a dispatch proxy. The immutable compressed books, hashes, ages and per-attempt reconciliation are in `results/reconciliation/architect-native-01/` on the results branch.

For pytest the dispatch book came from Claude’s shared Worker capture. The Architect runner made zero Worker captures. It read `/Users/anr/cxy-collector-data/experiments/pytest15439-quote-01/20261210T200000Z-92f713/manifest.json`. The wrapper required the expected experiment and run directory, a complete capture requested in [T−1 s,T+30 s), liquid and openrouter feeds, and a saved, SHA-256-matching file for every feed. It recorded the manifest path, run ID and hash in `verified.json` and targeted T+60 s with a T+62 s cutoff. The earlier panel capture fell outside the selection window. The manifest hash was `c50b6ae9dcb6806df58d5b85089f5b9bbf5f79c3dbcc696eff580cc0a8965569`. The compressed Architect book ends in `books/2026-12-10/200001358000-liquid.json.gz`. The [committed capture](https://github.com/anranga95/liquid-inference-router-eval/tree/a62b013/manifests/blocks/pytest15439-quote-01/20261210T200000Z-92f713) preserves the manifest and feed bytes.

For each request the sender wrote `run-<arm>/requests/<client-id>/request.json`, then UTC wall time to `dispatch.utc` immediately before the POST. It timed the call with a monotonic clock and saved parsed body, HTTP status and elapsed seconds in `response.json`. Non-JSON response bodies became an empty object. Dispatch times ranged from 20:01:00.134663 to 20:01:00.900324 UTC.

The successful completion already contains the exchange receipt under `body.exchange`: `job_id`, status, settlement time, supplier/provider and offer, addressing, routing, usage and charge. Read `charge.supplier_usd`, `fee_usd`, `promotion_discount_usd` and `promotion` when present, `adjustments`, `credits_usd` and final `total_usd`. Keep missing fields null. Cheapest settled at $0 after promotion. Premium settled at $0.805031241 and balanced at $0.041028698. For a known **exchange job ID**, the existing authenticated read-only lookup is `liquid_exp/client.py::receipt_lookup` in the Architect checkout. It tries GET on `https://router.inference.ai.exchange/v1/jobs/<job_id>` and the compatibility path `/v1/exchange/jobs/<job_id>`, saves raw lookup responses in its supplied directory and validates the returned job ID. The pytest sender itself made no follow-up receipt GET. Raw completion responses stay local. The published receipt for each arm is `results/phase2/evidence/pytest15439-quote-01-architect-<arm>/receipt.json`. Local publication helpers are `/private/tmp/pytest15439-publish.py` and `/private/tmp/pytest15439-supplement.py`.

## 4. Credential and config names

The pytest wrapper and sender used python-dotenv to read `LIQUID_INFERENCE_API_KEY` directly from `/Users/anr/Documents/Lab/Research/Inference/Architect/.env`. The runner does not load OpenRouter credentials. The public preflight offers GET needs no credential. Claude’s separate Worker mirror client reads `CXY_COLLECTOR_URL` and `CXY_COLLECTOR_TOKEN` from the environment or `~/.config/cxy-collector.env`. The Architect wrapper only reads the resulting local files. Git/gh use the operator’s configured GitHub authentication separately.

## 5. Ledgers, approval and actual spending guards

* **Phase 2 direct sender.** The main-branch cell claims in `SWE-TASKS.md` and the frozen `manifests/blocks/pytest15439-quote-01/block.json` on the results branch recorded the scoped approval, ownership, ordering and caps. The wrapper checked for a usable key, exact four models, caps, cache setting, prompt hash, no pre-existing `run-*` outputs, and a timely verified capture. The sender independently checked prompt and cap, used exclusive directory creation and recorded the request before sending. It never read or updated a SQLite ledger, programme funding file, account balance or global reservation. Operator review supplied the authorization and aggregate exposure check. A sender exception can leave a partial run directory. A timeout or partial directory requires billing reconciliation before any new attempt. This completed claim authorizes no duplicate or replacement.
* **Actual phase 2 writes.** Per-arm `requests/` and `outcomes.json` are the raw ledger. Publication produced `results/phase2/pytest15439-quote-01-architect-<arm>.json`, evidence subdirectories, the shared capture and the main-branch closeout. Use successful receipts plus full caps for unknown bills when bounding exposure. Known pytest spend is $0.846059939, with $0.42 held as the unresolved upper bound for Economy.
* **Older guarded harness.** The Architect checkout and `/Users/anr/Documents/Lab/Research/Inference/LI December 2026 Reruns` have separate `experiments/` trees. The latter’s `experiments/PROGRAMME_BUDGET.json` records its historical programme amendment. Within a guarded experiment, `authorization.json` records the frozen plan and allowance, `execution.json` records lifecycle, `funding.json` records the programme preflight where used and `ledger.sqlite` holds run/request reservations and actuals. `scripts/wave_supervisor.py::programme_check` counts each open allocation at the greater of authorization and committed exposure, counts closed roots at committed exposure, and checks the programme ceiling. `harness_cc/proxy.py` reserves a full cap in an immediate SQLite transaction before forwarding, checks programme-root and per-run cash/request limits, and uses settled actuals or outstanding caps. Historical roots, reservations and budget figures are evidence and convey no new authority.

## 6. Greptile and the four unresolved bills

Greptile’s score was in the PR **description**, including the machine-readable `greptile_confidence_score` marker. Each submitted review’s commit matched the PR head. The older supplement searched issue comments for scores and can leave fields null. All three patches passed 247/247 frozen tests.

| PR | Arm | Reviewed SHA | Greptile |
|---|---|---|---:|
| [72](https://github.com/anranga95/liquid-inference-router-eval/pull/72) | Premium | `124311afaf887b6171bcb3a7f4f268cb85e557a3` | 4/5 |
| [73](https://github.com/anranga95/liquid-inference-router-eval/pull/73) | Balanced | `f186324a8a1cd1dd177bdc8a6b7a8a20ace66aa0` | 5/5 |
| [74](https://github.com/anranga95/liquid-inference-router-eval/pull/74) | Cheapest | `3b99bc258a43ace7cd342205f89cbe8530e566f1` | 5/5 |

All four rows below returned HTTP 524 after about 125 seconds. Each lacks an exchange job ID, a settlement and an attributable bill. The IDs are client `x-session-id` values. For billing reconciliation, give Architect billing/support the client ID, UTC dispatch time, model selector and HTTP outcome and request the matching job ID or an attributable billing statement. If a job ID is returned, use the read-only GET above. Keep the charge unknown until Architect supplies the linked settlement or confirms a zero charge. No repeat completion is needed to look up a bill.

| Block and arm | Client lookup ID | Dispatch UTC on 2026-12-10 | Current charge |
|---|---|---|---|
| pytest15439-quote-01 economy | `f19dd223c5044f4ebc2700241688c403` | 20:01:00.900324 | Unknown |
| astropy14369-native-01 economy | `6dfd47e4fee94a29889e0761584516a6` | 00:44:15.040085 | Unknown |
| astropy14369-native-01 premium | `2e9cf9a3030c4f47b1b63f9c5d935cbe` | 00:44:15.040146 | Unknown |
| astropy14365-quote-02 economy | `c19b1cbfaf60426c935a47050bed4266` | 03:36:35.365802 | Unknown |

The first two Astropy times are request-file timestamps. The other two are runner-clock times. The earlier three lookup rows and evidence paths are [preserved on the crossover branch](https://github.com/anranga95/liquid-inference-router-eval/blob/186a54b/results/reconciliation/architect-timeouts/billing-lookup.csv).

## 7. Branches and local-only material

* The four pytest results were pushed in `a62b013` and are ancestors of `7548b6e`. The three review heads are pushed. The runner, staged payloads, raw runs, local graders and publication helpers listed above are local files. The local offer book from the staging command predates the shared dispatch book.
* `/Users/anr/Documents/Lab/Research/Inference/Architect` is a separate local Git repository, on `router-policy-study` at `0b30d71` with no configured Git remote. Its two tracked modifications are `dashboard-input/reviewed.json` and `dashboard/src/data.json`.
* `codex/architect-next-crossover` is pushed at `aa3c33c29d2e2702794b846d9beb3c3517b35ee2`. It is unmerged into main and has two commits unique relative to the fetched results branch, `186a54b` (timeout lookup and CSV proposal) and `aa3c33c` (frozen CSV prompt and offline grader). Its worktree `/private/tmp/li-architect-next` has an untracked `output/pdf/Architect and OpenRouter - revised brief.pdf`. The CSV task remains unrun on this handover.
* The detached worktree `/private/tmp/li-csv-control` has four modified files: `dashboard/filters.js`, `dashboard/page.html`, `docs/archive.html` and `results/experiment-log.html`. They are outside this handover. The local results and main checkouts in `/private/tmp/liquid-inference-router-eval` and `/private/tmp/li-econ-main` lag their remotes. Fetch before interpreting them.
* Codex wrote `/Users/anr/Documents/Lab/Research/Inference/OpenRouter/router-arms-block/handoffs/pytest15439-quote-01-architect.md` as the operational relay. It was untracked in Claude’s checkout at inspection. This main-branch note includes its substance.

## 8. Schedulers, watchers and shutdown controls

Inventory checked on December 10 around 21:00 UTC. Shutdown instructions are for the owner. No job or trigger was changed.

| Owner and job | Observed state and scope | How to stop it |
|---|---|---|
| Codex · Supervise Liquid multi-repository exploration (`supervise-liquid-coding-pilot`) | **Paused**, historical 15-minute supervisor. Its old prompt can inspect and resume the October paid exploration. | Keep paused in Codex Automations. Pause there if re-enabled. |
| Phase 2 timed runner, grading and review scripts | One-shot. The four sends finished. No matching local armed sender, wave supervisor, stream/market watcher, capture or receipt-recheck process appeared in the process check. No user crontab on the laptop or mini. | An outstanding invocation can be interrupted in its own terminal or stopped by confirmed PID. Reconcile any in-flight request afterward. No recurring phase 2 runner was found. |
| Laptop launchd · `com.cxymarkets.inference-collector` | Loaded, idle at inspection. Every 900 seconds it invokes the 3-Index `scripts/run-inference-collector.sh` public quote archiver. It has its own history and logs. | `launchctl disable gui/$(id -u)/com.cxymarkets.inference-collector` and `launchctl bootout gui/$(id -u)/com.cxymarkets.inference-collector`. |
| Cloudflare Worker · `cxy-quote-collector` | Configured every five minutes. Its read-only state reported a scheduled slot at 21:00 UTC. It writes scheduled books to R2. Experiment captures are separately requested and rate-limited. | Remove its Cron Trigger in Cloudflare and set `crons = []` in the collector repo’s `worker/wrangler.toml` before the next deployment. Stopping cron alone leaves its on-demand capture endpoint available. |
| Mac mini · legacy collector, tariffs and updater | Checked `mini` over SSH. Its user LaunchAgents directory was empty, with none of the three labels in its GUI domain. Collector code remains installed. Installer defines `com.cxymarkets.collect` (5 minutes), `com.cxymarkets.tariffs` (hourly at :07) and optional `com.cxymarkets.update` (300 seconds). | If installed again, run `launchctl disable gui/$(id -u)/LABEL` and `launchctl bootout gui/$(id -u)/LABEL` on the mini for each applicable label. |
| GitHub Actions · cxy-collector / Build Parquet tables | Active. `parquet.yml` derives tables from the Worker archive at minute 20 every six hours UTC and also supports manual dispatch. | Disable **Build Parquet tables** in that repository’s Actions tab. |
| GitHub · study review and publication | **Collect router reviews** is enabled (`review-ledger.yml`). Review submission/edits, qualifying PR edits/synchronization and manual runs can update the study ledger/site. Greptile separately reviews eligible PRs. **pages-build-deployment** is enabled for the study site. | Disable **Collect router reviews** in Actions. Disable automatic reviews for this repository in Greptile to stop the reviewer. Manage Pages publishing under repository Settings → Pages. Existing Actions runs have their own Cancel control. |
| Codex · Archive Lium fleet data | Active daily at 17:30 per local automation configuration. Adjacent 3-Index public Lium fleet archive and dashboard publisher, separate from the Worker and paid Architect calls. | Pause **Archive Lium fleet data** in Codex Automations if that adjacent feed should stop. |

The local Claude scheduled-task inventory contained Kalshi and Ornn jobs. No study-specific schedule appeared there. This inventory covers the operator machines, accessible scheduler configuration and the two study/collector repositories. Account-wide jobs created elsewhere are outside the verified scope.
