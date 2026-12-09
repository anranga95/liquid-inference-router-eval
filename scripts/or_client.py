import json, os, time, urllib.request, urllib.error

API = "https://openrouter.ai/api/v1"

def key():
    k = os.environ.get("OPENROUTER_API_KEY")
    if not k:
        for line in open("/Users/anr/Documents/Lab/Research/Inference/.env"):
            if line.startswith("OPENROUTER_API_KEY="):
                k = line.split("=", 1)[1].strip().strip('"').strip("'")
    return k

def post(path, body, headers=None, timeout=900):
    h = {"Authorization": f"Bearer {key()}", "Content-Type": "application/json"}
    h.update(headers or {})
    req = urllib.request.Request(API + path, data=json.dumps(body).encode(), headers=h, method="POST")
    t0 = time.time(); ts0 = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t0))
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            status, raw, rh = r.status, r.read(), dict(r.headers)
    except urllib.error.HTTPError as e:
        status, raw, rh = e.code, e.read(), dict(e.headers)
    except Exception as e:  # timeout / network
        status, raw, rh = None, repr(e).encode(), {}
    t1 = time.time()
    return {"status": status, "raw": raw, "headers": rh, "t_start": ts0,
            "t_end": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t1)), "wall_s": round(t1 - t0, 3)}

def get(path, timeout=60):
    req = urllib.request.Request(API + path, headers={"Authorization": f"Bearer {key()}"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()
