#!/usr/bin/env python3
"""Deploy the Spider-Man suit-#28 mod to Vercel (project: aegisgame-spiderman).

Pure REST, no CLI. Run with a VALID token:

    VERCEL_TOKEN=<token> python3 scripts/deploy_spiderman.py

Flow:
  1. create project `aegisgame-spiderman` if missing; PATCH rootDirectory=
     mod-spiderman so any future git-integrated build uses the mod tree.
  2. upload deployment files via POST /v2/files (sha1-deduped; the 400
     `file_already_exists` response is expected and fine).
  3. POST /v13/deployments {target: production} referencing the uploaded shas.
  4. poll deployment to READY.
  5. verify live bytes: / sha256 == local mod index.html; /spiderman/* sizes.

Files ship WITH the project rootDirectory prefix (proven pattern from the
verbatim deploy): mod-spiderman/vercel.json + mod-spiderman/public/* — the
build then serves outputDirectory `public` at /.
"""
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOD = os.path.join(ROOT, "mod-spiderman")
TEAM = os.environ.get("VERCEL_TEAM", "team_fmCnzU59S2b12J5HkVU8HSKW")
NAME = "aegisgame-spiderman"  # lowercase, always

FILES = [
    ("mod-spiderman/vercel.json", os.path.join(MOD, "vercel.json")),
    ("mod-spiderman/public/index.html", os.path.join(MOD, "public", "index.html")),
    ("mod-spiderman/public/spiderman/spiderman-animations.gltf",
     os.path.join(MOD, "public", "spiderman", "spiderman-animations.gltf")),
    ("mod-spiderman/public/spiderman/spiderman-animations.bin",
     os.path.join(MOD, "public", "spiderman", "spiderman-animations.bin")),
    ("mod-spiderman/public/spiderman/spiderman_d.png",
     os.path.join(MOD, "public", "spiderman", "spiderman_d.png")),
    # v4: trimmed animation bank (75 clips, 2.4 MB) - the module fetches this
    ("mod-spiderman/public/spiderman/spiderman-animations-trim.gltf",
     os.path.join(MOD, "public", "spiderman", "spiderman-animations-trim.gltf")),
    ("mod-spiderman/public/spiderman/spiderman-animations-trim.bin",
     os.path.join(MOD, "public", "spiderman", "spiderman-animations-trim.bin")),
]


def api(method, path, body=None, token=None, raw=False, timeout=120):
    url = f"https://api.vercel.com{path}{'&' if '?' in path else '?'}teamId={TEAM}"
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    })
    with urllib.request.urlopen(req, timeout=timeout) as r:
        payload = r.read()
        return r.status, (payload if raw else json.loads(payload.decode()))


def upload_file(token, path_on_deploy, content: bytes):
    """POST /v2/files as RAW body with x-vercel-digest (sha1 hex).

    The multipart style mis-hashes server-side (server hashes more than the
    file part); raw-body upload returns {"urls": [cloudfront/<sha1>]} and is
    what works. Returns (sha1_hex, size)."""
    sha1 = hashlib.sha1(content).hexdigest()
    url = f"https://api.vercel.com/v2/files?teamId={TEAM}"
    req = urllib.request.Request(url, data=content, method="POST", headers={
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/octet-stream",
        "x-vercel-digest": sha1,
    })
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            resp = json.loads(r.read().decode())
        print(f"  uploaded {path_on_deploy} ({len(content)} B) sha1={sha1[:12]}…")
        return sha1, len(content)
    except urllib.error.HTTPError as e:
        detail = e.read().decode(errors="replace")[:300]
        if e.code == 400 and "already" in detail:
            print(f"  dedup-hit {path_on_deploy} (already on server) sha1={sha1[:12]}…")
            return sha1, len(content)
        print(f"  UPLOAD FAILED {path_on_deploy}: HTTP {e.code} {detail}")
        raise


def main():
    token = os.environ.get("VERCEL_TOKEN")
    if not token:
        sys.exit("VERCEL_TOKEN env var required (a VALID, non-revoked token)")

    # 0. token sanity
    st, me = api("GET", "/v2/user", token=token)
    print(f"token OK: user={me.get('user', me).get('username')}")

    # 1. project
    try:
        st, proj = api("GET", f"/v9/projects/{NAME}", token=token)
        print(f"project exists: {proj['id']}")
    except urllib.error.HTTPError as e:
        if e.code != 404:
            raise
        st, proj = api("POST", "/v9/projects", {"name": NAME, "framework": None},
                       token=token)
        print(f"project created: {proj['id']}")
    pid = proj["id"]
    st, proj = api("PATCH", f"/v9/projects/{pid}",
                   {"rootDirectory": "mod-spiderman"}, token=token)
    print(f"rootDirectory set: {proj.get('rootDirectory')}")

    # 2. upload files
    refs = []
    for path_on_deploy, local in FILES:
        content = open(local, "rb").read()
        sha1, size = upload_file(token, path_on_deploy, content)
        refs.append({"file": path_on_deploy, "sha": sha1, "size": size})

    # 3. create production deployment
    st, dep = api("POST", "/v13/deployments", {
        "name": NAME,
        "files": refs,
        "target": "production",
        "projectSettings": {"framework": None},
    }, token=token)
    dep_id = dep["id"]
    print(f"deployment created: {dep_id} -> {dep.get('url')}")

    # 4. poll to READY
    deadline = time.time() + 900
    while time.time() < deadline:
        st, dep = api("GET", f"/v13/deployments/{dep_id}", token=token)
        state = dep.get("readyState")
        print(f"  [{int(time.time())}] readyState={state}")
        if state == "READY":
            break
        if state in ("ERROR", "CANCELED"):
            print(json.dumps(dep.get("builds", [])[-3:], indent=2)[:2000])
            sys.exit(f"deployment ended in {state}")
        time.sleep(10)
    else:
        sys.exit("timed out waiting for READY")

    # 5. verify live bytes
    live_url = f"https://{NAME}.vercel.app"
    local_html = open(os.path.join(MOD, "public", "index.html"), "rb").read()
    checks = [
        ("/", hashlib.sha256(local_html).hexdigest(), len(local_html)),
        ("/spiderman/spiderman-animations.gltf", None, 17262945),
        ("/spiderman/spiderman-animations.bin", None, 13832292),
        ("/spiderman/spiderman_d.png", None, 1828837),
    ]
    ok = True
    for path, want_sha, want_size in checks:
        with urllib.request.urlopen(live_url + path, timeout=600) as r:
            data = r.read()
        got_sha = hashlib.sha256(data).hexdigest()
        good = (len(data) == want_size) and (want_sha is None or got_sha == want_sha)
        ok &= good
        print(f"  {path}: {len(data)} B sha={got_sha[:16]}… -> "
              f"{'OK' if good else 'MISMATCH'}")
    print(f"\n{live_url}" if ok else "\nVERIFY FAILED — inspect deployment")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
