#!/usr/bin/env python3
"""Create the aegisgame-spiderman Vercel project with Root Directory set."""
import json, os, urllib.request

VT = os.environ["VERCEL_TOKEN"]
TEAM = os.environ.get("VERCEL_TEAM", "team_fmCnzU59S2b12J5HkVU8HSKW")
NAME = "aegisgame-spiderman"  # must be lowercase

def api(method, path, body=None):
    url = f"https://api.vercel.com{path}{'&' if '?' in path else '?'}teamId={TEAM}"
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={
        "Authorization": f"Bearer {VT}",
        "Content-Type": "application/json",
    })
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.status, json.loads(r.read().decode())

st, proj = api("GET", f"/v9/projects/{NAME}")
if st != 200:
    st, proj = api("POST", "/v9/projects", {"name": NAME, "framework": None})
    print("created:", st, proj.get("id"))
else:
    print("exists:", st, proj.get("id"))

pid = proj["id"]
st, proj = api("PATCH", f"/v9/projects/{pid}", {"rootDirectory": "mod-spiderman"})
print("rootDirectory set:", st, proj.get("rootDirectory"))
print("ORG_ID=" + TEAM)
print("PROJECT_ID=" + pid)
