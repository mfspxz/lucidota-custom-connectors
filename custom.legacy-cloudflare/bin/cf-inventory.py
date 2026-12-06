#!/usr/bin/env python3
"""Read-only Cloudflare estate inventory using the vault-backed
custom.cloudflare credential. GET requests only — modifies nothing.
Prints one JSON object: zones, workers (+bindings), routes, D1, R2, queues.
Never prints secrets: worker settings are reduced to binding type+name."""
import json, sys, urllib.request, urllib.error
sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import add_surrogate_to_request, read_json_response

API = "https://api.cloudflare.com/client/v4"
ACCOUNT = "243aabef9144fd3b8dd334cb19319e75"
ALLOWED = ["api.cloudflare.com"]
CRED = "custom.cloudflare"

def req(path):
    r = urllib.request.Request(API + path, method="GET")
    add_surrogate_to_request(r, CRED, allowed_hosts=ALLOWED)
    try:
        with urllib.request.urlopen(r, timeout=60) as resp:
            return read_json_response(resp)
    except urllib.error.HTTPError as e:
        try:
            return read_json_response(e)
        except Exception:
            return {"success": False, "errors": [{"code": e.code, "message": str(e)}]}

def result(path, key=None):
    out = req(path)
    if not out.get("success"):
        return {"ERROR": out.get("errors", out)}
    res = out.get("result", [])
    if key and isinstance(res, dict):
        return res.get(key, [])
    return res

inv = {}
inv["account"] = ACCOUNT
inv["zones"] = [
    {"id": z["id"], "name": z["name"], "status": z.get("status"), "paused": z.get("paused")}
    for z in result(f"/zones?account.id={ACCOUNT}&per_page=50")
    if isinstance(z, dict)
]
scripts = result(f"/accounts/{ACCOUNT}/workers/scripts?per_page=100")
workers = []
for s in scripts if isinstance(scripts, list) else []:
    entry = {
        "name": s.get("id"),
        "created_on": s.get("created_on"),
        "modified_on": s.get("modified_on"),
        "etag": (s.get("etag") or "")[:12],
    }
    settings = req(f"/accounts/{ACCOUNT}/workers/scripts/{s.get('id')}/settings")
    if settings.get("success"):
        binds = []
        for b in settings.get("result", {}).get("bindings", []):
            item = {"type": b.get("type"), "name": b.get("name")}
            for k in ("database_name", "bucket_name", "namespace_id", "queue_name", "service"):
                if b.get(k):
                    item[k] = b[k]
            binds.append(item)
        entry["bindings"] = binds
        entry["compatibility_date"] = settings.get("result", {}).get("compatibility_date")
    workers.append(entry)
inv["workers"] = workers
inv["workers_subdomain"] = result(f"/accounts/{ACCOUNT}/workers/subdomain")
routes = []
for z in inv["zones"]:
    zr = result(f"/zones/{z['id']}/workers/routes?per_page=100")
    if isinstance(zr, list):
        for r in zr:
            routes.append({"zone": z["name"], "pattern": r.get("pattern"), "script": r.get("script")})
    elif isinstance(zr, dict) and "ERROR" in zr:
        routes.append({"zone": z["name"], "ERROR": zr["ERROR"]})
inv["routes"] = routes
inv["d1"] = [
    {"name": d.get("name"), "uuid": d.get("uuid"), "created_at": d.get("created_at"),
     "num_tables": d.get("num_tables"), "file_size": d.get("file_size")}
    for d in result(f"/accounts/{ACCOUNT}/d1/database?per_page=100")
    if isinstance(d, dict)
]
r2raw = req(f"/accounts/{ACCOUNT}/r2/buckets")
if r2raw.get("success"):
    inv["r2"] = r2raw.get("result", {}).get("buckets", [])
else:
    inv["r2"] = {"ERROR": r2raw.get("errors", r2raw)}
qraw = req(f"/accounts/{ACCOUNT}/queues?per_page=100")
if qraw.get("success"):
    inv["queues"] = [
        {"name": q.get("queue_name"), "id": q.get("queue_id"), "created_on": q.get("created_on"),
         "producers": len(q.get("producers", [])), "consumers": len(q.get("consumers", []))}
        for q in qraw.get("result", [])
        if isinstance(q, dict)
    ]
else:
    inv["queues"] = {"ERROR": qraw.get("errors", qraw)}
draw = req(f"/accounts/{ACCOUNT}/workers/domains")
if draw.get("success"):
    inv["worker_domains"] = [
        {"hostname": d.get("hostname"), "service": d.get("service"), "enabled": d.get("enabled")}
        for d in draw.get("result", [])
        if isinstance(d, dict)
    ]
else:
    inv["worker_domains"] = {"ERROR": draw.get("errors", draw)}
print(json.dumps(inv, indent=1))
