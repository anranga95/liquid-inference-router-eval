"""Minimal Cloudflare AI Gateway client for the cloudflare/auto arm.

  POST https://gateway.ai.cloudflare.com/v1/<account>/<gateway>/compat/chat/completions
       cf-aig-authorization: Bearer <token>            (token needs AI Gateway Run)
  GET  https://api.cloudflare.com/client/v4/accounts/<account>/ai-gateway/gateways/<gateway>/logs/<log id>
       Authorization: Bearer <token>                   (token needs AI Gateway Read)

Reads CLOUDFLARE_ACCOUNT_ID, CLOUDFLARE_GATEWAY_ID and CLOUDFLARE_API_TOKEN from the
environment or ~/.config/cloudflare-aig.env. CLOUDFLARE_LOGS_TOKEN is optional, for when
the log read uses a different token. The account owner creates the gateway, the token and
the Unified Billing credits; nothing here creates or changes account configuration.

The routed model and the routing reason are response headers. The gateway log's cost is
Cloudflare's own estimate from token counts, not an invoice line.
"""
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

CONFIG = Path.home() / '.config/cloudflare-aig.env'
REQUIRED = ('CLOUDFLARE_ACCOUNT_ID', 'CLOUDFLARE_GATEWAY_ID', 'CLOUDFLARE_API_TOKEN')
ROUTING_HEADERS = {'routed_model': 'cf-aig-routed-model', 'routing_reason': 'cf-aig-routing-reason',
                   'routing_decision_id': 'cf-aig-routing-decision-id', 'request_id': 'cf-aig-request-id',
                   'log_id': 'cf-aig-log-id', 'cache_status': 'cf-aig-cache-status'}
LOG_FIELDS = ('id', 'created_at', 'model', 'provider', 'requested_model', 'status_code', 'success', 'cached', 'duration',
              'tokens_in', 'tokens_out', 'cost', 'custom_cost', 'step', 'path', 'request_type')


class NotConfigured(Exception):
    pass


def settings(environ=None, config=None):
    """Account, gateway and token. Raises NotConfigured naming the missing variables, never their values."""
    environ = os.environ if environ is None else environ
    config = CONFIG if config is None else Path(config)
    values = {}
    if config.exists():
        for line in config.read_text().splitlines():
            if '=' in line and not line.lstrip().startswith('#'):
                k, v = line.split('=', 1)
                values[k.strip()] = v.strip().strip('"').strip("'")
    got = {k: environ.get(k) or values.get(k) for k in REQUIRED + ('CLOUDFLARE_LOGS_TOKEN',)}
    missing = [k for k in REQUIRED if not got[k]]
    if missing:
        raise NotConfigured(f"set {', '.join(missing)} in the environment or {config}")
    return got


def describe(environ=None, config=None):
    """What is configured, without any secret: for dry runs and block records."""
    try:
        s = settings(environ, config)
    except NotConfigured as e:
        return {'configured': False, 'detail': str(e)}
    return {'configured': True, 'gateway_id': s['CLOUDFLARE_GATEWAY_ID'], 'separate_logs_token': bool(s['CLOUDFLARE_LOGS_TOKEN'])}


def chat_url(s):
    return f"https://gateway.ai.cloudflare.com/v1/{s['CLOUDFLARE_ACCOUNT_ID']}/{s['CLOUDFLARE_GATEWAY_ID']}/compat/chat/completions"


def log_url(s, log_id):
    return (f"https://api.cloudflare.com/client/v4/accounts/{s['CLOUDFLARE_ACCOUNT_ID']}/ai-gateway/gateways/"
            f"{s['CLOUDFLARE_GATEWAY_ID']}/logs/{log_id}")


def post_chat(body, headers=None, timeout=3600):
    """One chat-completions request. Same result shape as or_client.post. Never retried."""
    s = settings()
    h = {'cf-aig-authorization': f"Bearer {s['CLOUDFLARE_API_TOKEN']}", 'Content-Type': 'application/json'}
    h.update(headers or {})
    req = urllib.request.Request(chat_url(s), data=json.dumps(body).encode(), headers=h, method='POST')
    t0 = time.time()
    ts0 = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(t0))
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            status, raw, rh = r.status, r.read(), dict(r.headers)
    except urllib.error.HTTPError as e:
        status, raw, rh = e.code, e.read(), dict(e.headers)
    except Exception as e:  # timeout / network
        status, raw, rh = None, repr(e).encode(), {}
    t1 = time.time()
    return {'status': status, 'raw': raw, 'headers': rh, 't_start': ts0,
            't_end': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(t1)), 'wall_s': round(t1 - t0, 3)}


def get_log(log_id, timeout=60):
    """(status, raw) for one gateway log entry. Read-only."""
    s = settings()
    token = s['CLOUDFLARE_LOGS_TOKEN'] or s['CLOUDFLARE_API_TOKEN']
    req = urllib.request.Request(log_url(s, log_id), headers={'Authorization': f'Bearer {token}'})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()
    except Exception as e:
        return None, repr(e).encode()


def routing(headers):
    """The routing decision from response headers, matched case-insensitively. Absent headers stay None."""
    lower = {k.lower(): v for k, v in (headers or {}).items()}
    return {name: lower.get(h) for name, h in ROUTING_HEADERS.items()}


def summarise_log(doc):
    """The billing and usage fields of a log entry. Request and response bodies are left out."""
    log = doc.get('result') if isinstance(doc, dict) and isinstance(doc.get('result'), dict) else doc
    return {k: log.get(k) for k in LOG_FIELDS if isinstance(log, dict) and k in log}
