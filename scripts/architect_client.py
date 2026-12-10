"""Minimal Architect (Liquid Inference exchange) client for native Auto policy arms.

  POST https://router.inference.ai.exchange/v1/chat/completions
       Authorization: Bearer <key>   x-architect-explain: true   x-session-id: <fresh uuid4 hex per arm>

Reads LIQUID_INFERENCE_API_KEY from the environment or from the .env file the earlier runner used
(Inference/Architect/.env). The request body is json.dumps(body), byte for byte what Codex's sender
posted through requests. The completion body carries the exchange receipt under `exchange`; a timeout
carries none, and its charge stays unknown until Architect supplies a linked settlement.
"""
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

API = 'https://router.inference.ai.exchange/v1'
ENV_FILE = Path(__file__).resolve().parents[3] / 'Architect' / '.env'
KEY_NAME = 'LIQUID_INFERENCE_API_KEY'


class NotConfigured(Exception):
    pass


def key(environ=None, env_file=None):
    environ = os.environ if environ is None else environ
    env_file = ENV_FILE if env_file is None else Path(env_file)
    value = environ.get(KEY_NAME)
    if not value and env_file.exists():
        for line in env_file.read_text().splitlines():
            if line.startswith(KEY_NAME + '='):
                value = line.split('=', 1)[1].strip().strip('"').strip("'")
    if not value:
        raise NotConfigured(f'set {KEY_NAME} in the environment or {env_file}')
    return value


def describe(environ=None, env_file=None):
    try:
        key(environ, env_file)
    except NotConfigured as e:
        return {'configured': False, 'detail': str(e)}
    return {'configured': True}


def headers(session_id):
    return {'x-architect-explain': 'true', 'x-session-id': session_id}


def post_chat(body, session_id, timeout=900):
    """One completion request. Same result shape as or_client.post. Never retried."""
    h = {'Authorization': f'Bearer {key()}', 'Content-Type': 'application/json', **headers(session_id)}
    req = urllib.request.Request(API + '/chat/completions', data=json.dumps(body).encode(), headers=h, method='POST')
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


def receipt(raw):
    """The exchange receipt in a completion body, or {} when there is none (timeout, error, non-JSON)."""
    try:
        doc = json.loads(raw)
    except Exception:
        return {}
    return (doc.get('exchange') or {}) if isinstance(doc, dict) else {}


def charge(rcpt):
    """Settled USD from a receipt, or None. A missing charge is unknown, never zero."""
    total = (rcpt.get('charge') or {}).get('total_usd')
    return None if total is None or not rcpt.get('job_id') else float(total)
