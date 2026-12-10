"""Timed start of one block on every venue. PAID once it reaches T + 60 s.

  python3 scripts/start_block.py --block <id> --dry-run            plan every router, read balances, send nothing
  python3 scripts/start_block.py --block <id> --t +7m              T is seven minutes from now
  python3 scripts/start_block.py --block <id> --t 2026-12-11T18:00:00Z

Reads manifests/blocks/<id>/run.json. A router is started only if the manifest records an approved figure
for it, and Architect only if its four buyer caps sum to no more than that figure.

  T - 310 s   capture `router_candidates` (only if the manifest lists one): extra endpoint panels. The
              collector spaces captures 300 s apart across all experiments, so it comes first.
  T           capture `block_dispatch`: the shared pre-dispatch quote books.
  T + 60 s    one dispatch process per router, side by side. Architect's four arms go out together;
              the other routers send their arms in sequence and stop when their own bills reach the figure.

A capture is never retried. Whatever its exit code the arms go out at T + 60 s and record their quote
evidence as fresh, stale or missing. No arm is ever retried. Run this in the background: it takes T plus
the slowest router, usually ten to fifteen minutes.
"""
import argparse
import json
import pathlib
import subprocess
import sys
import time
from datetime import datetime, timezone

REPO = pathlib.Path(__file__).resolve().parents[1]
RUNNER = [sys.executable, str(REPO / 'scripts' / 'openrouter_block.py')]
sys.path.insert(0, str(REPO / 'scripts'))
import block_pipeline  # noqa: E402
import openrouter_block as ob  # noqa: E402


def stamp():
    return f'{datetime.now(timezone.utc):%H:%M:%S}Z'


def wait_until(ts, what):
    left = ts - time.time()
    print(f'{stamp()} waiting {max(left, 0):.0f} s for {what}', flush=True)
    if left > 0:
        time.sleep(left)


def capture(block, role, models):
    cmd = RUNNER + ['capture', '--experiment-id', block, '--role', role] + [x for m in models for x in ('--model', m)]
    done = subprocess.run(cmd, capture_output=True, text=True)
    print(f'{stamp()} capture {role}: exit {done.returncode}', (done.stdout.strip().splitlines() or [''])[-1][:300], done.stderr.strip()[-300:], flush=True)


def figure(spec, dry_run=False):
    """The router's approved figure. A dry run before approval plans with the proposed one instead."""
    approved = spec.get('approved_usd')
    if dry_run and not (isinstance(approved, (int, float)) and approved > 0):
        return spec.get('proposed_usd') or 0
    return approved


def dispatch_command(block, m, router, blocks, dry_run=False):
    spec = m['routers'][router]
    cmd = RUNNER + ['dispatch', '--router', router, '--experiment-id', block, '--replicate', str(m['replicate']), '--task', m['task'],
                    '--prompt', str(REPO / m['prompt']), '--prompt-sha256', m['prompt_sha256'], '--approved-usd', str(figure(spec, dry_run)), '--out', blocks]
    for arm, cap in (spec.get('arm_caps') or {}).items():
        cmd += ['--arm-cap', f'{arm}={cap}']
    return cmd


def check(m):
    """Refuse to start anything the manifest does not clearly authorise."""
    problems = []
    if not (m.get('approval') or {}).get('source'):
        problems.append('approval.source is empty: record who approved what, and when')
    for router, spec in m['routers'].items():
        if router not in ob.ROUTERS:
            problems.append(f'unknown router {router}')
        elif not isinstance(spec.get('approved_usd'), (int, float)) or spec['approved_usd'] <= 0:
            problems.append(f'{router}: no approved_usd')
        elif ob.ROUTERS[router]['transport'] == 'architect':
            caps = spec.get('arm_caps') or {}
            if set(caps) != set(ob.ROUTERS[router]['arms']) or sum(caps.values()) > spec['approved_usd'] + 1e-9:
                problems.append('architect: arm_caps must name all four policies and sum to at most approved_usd')
    total = sum(s.get('approved_usd') or 0 for s in m['routers'].values())
    if total > ((m.get('approval') or {}).get('total_usd') or 0) + 1e-9:
        problems.append(f'router figures sum to ${total:.2f}, over approval.total_usd')
    for role, models in (m.get('captures') or {}).items():
        if len(models) > 8:
            problems.append(f'capture {role}: at most eight panels')
    if 'block_dispatch' not in (m.get('captures') or {}):
        problems.append('captures.block_dispatch is missing')
    return problems


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--block', required=True)
    p.add_argument('--t', help='block capture time T: an ISO UTC time, or +Nm for N minutes from now')
    p.add_argument('--dry-run', action='store_true', help='plan and balance checks only; no capture, no request')
    p.add_argument('--blocks', default=str(REPO.parent / 'run-phase2-linked' / 'blocks'))
    a = p.parse_args(argv)
    m = block_pipeline.manifest(a.block)
    problems = check(m)
    routers = list(m['routers'])
    if a.dry_run:  # unpaid, so it runs before approval too, planning with the proposed figures
        if problems:
            print('a paid start would refuse until these are fixed:', *problems, sep='\n  ')
        for r in routers:
            spec = m['routers'][r]
            done = subprocess.run(dispatch_command(a.block, m, r, a.blocks, dry_run=True) + ['--dry-run'], capture_output=True, text=True)
            tail = done.stdout.strip().splitlines()[-2:] if done.returncode == 0 else [done.stderr.strip()[-300:]]
            label = 'approved' if figure(spec, dry_run=True) == spec.get('approved_usd') else 'proposed (not approved)'
            print(f"{r}: {label} ${figure(spec, dry_run=True)}", *tail, sep='\n  ')
        return
    if problems:
        sys.exit('not started:\n  ' + '\n  '.join(problems))
    if not a.t:
        sys.exit('pass --t (or --dry-run)')
    T = time.time() + 60 * float(a.t[1:-1]) if a.t.startswith('+') and a.t.endswith('m') else datetime.fromisoformat(a.t.replace('Z', '+00:00')).timestamp()
    extra = (m['captures'].get('router_candidates') or [])
    lead = 310 if extra else 0
    if T - lead - time.time() < 15:
        sys.exit(f'T is too close: it must be at least {lead + 15} s away. Choose a later T.')
    already = [r for r in routers if (ob.out_dir(a.blocks, a.block, r) / 'block.json').exists()]
    if already:
        sys.exit(f'already dispatched for this block: {already}. Use a new replicate and experiment ID.')
    print(f'{stamp()} block {a.block}: T = {datetime.fromtimestamp(T, timezone.utc):%Y-%m-%d %H:%M:%S}Z, routers {routers}', flush=True)
    if extra:
        wait_until(T - 310, 'the extra-panel capture (T - 310 s)')
        capture(a.block, 'router_candidates', extra)
    wait_until(T, 'the shared block capture (T)')
    capture(a.block, 'block_dispatch', m['captures']['block_dispatch'])
    wait_until(T + 60, 'dispatch (T + 60 s)')
    logs = pathlib.Path(a.blocks) / a.block / 'logs'
    logs.mkdir(parents=True, exist_ok=True)
    procs = {}
    for r in routers:
        procs[r] = subprocess.Popen(dispatch_command(a.block, m, r, a.blocks), stdout=open(logs / f'{r}.log', 'w'), stderr=subprocess.STDOUT)
        print(f'{stamp()} started {r} (pid {procs[r].pid})', flush=True)
    for r, proc in procs.items():
        code = proc.wait()
        text = (logs / f'{r}.log').read_text()
        lines = [l for l in text.splitlines() if l.startswith('{"router"')] or [text.strip()[-300:]]
        print(f'{stamp()} {r} exit {code}', *lines, sep='\n  ', flush=True)
    print(f'{stamp()} done. Next: python3 scripts/block_pipeline.py extract --block {a.block}', flush=True)


if __name__ == '__main__':
    main()
