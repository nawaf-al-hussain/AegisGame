#!/usr/bin/env python3
"""Build Spider-System v3 (TASM2-accurate rebuild) on top of the deployed v2 base.

The v2 integration anchors (input reroute, aE web state, HUD, kit overrides) are
already applied in mod-spiderman/public/index.html, so v3 only:
  1. swaps the v2 spider module (y3) for the v3 module
     (~45 genuine TASM2 clips, animMachine v3, body-yaw counter-rotation)
  2. swaps the v2 controller for the v3 controller
     (mouse owns V/BA, WB/dB refreshed per substep, model-yaw, one-shots,
      spider camera hooks __spCamFov/__spCamBoom)
  3. patches the shared camera: fov + boom targets become spider-tuned while
     __spActive() (Iron Man behavior untouched otherwise)

Idempotent: re-running on an already-v3 file is a no-op. The script refuses to
run if any anchor is missing or ambiguous.
"""
import hashlib
import pathlib
import shutil
import subprocess
import sys

ROOT = pathlib.Path("/home/z/my-project/AegisGame")
MOD = ROOT / "mod-spiderman/public/index.html"
MODULE = ROOT / "scripts/spider_module_v2.js"
CONTROLLER = ROOT / "scripts/spider_controller_v2.js"

html = MOD.read_bytes()
print(f"input: {len(html)} bytes")

SI_HEAD = b"function SI(NA){if(__spActive()&&!ZA.dead){__spStep(NA);return}if(ZA.dead){"
FOV_A = b"Q.fov=Og(Q.fov,EE,6,NA);"
FOV_B = b"Q.fov=Og(Q.fov,__spActive()?__spCamFov():EE,6,NA);"
BOOM_A = b"kB=Og(kB,4.4+1.17*aC"
BOOM_B = b"kB=Og(kB,__spActive()?__spCamBoom():4.4+1.17*aC"
V3 = b"/*SPIDER_SYSTEM_V3*/"


def must_count(pat: bytes, n: int, what: str):
    c = html.count(pat)
    if c != n:
        print(f"ANCHOR FAIL [{what}]: expected {n}, found {c}: {pat[:80]!r}")
        sys.exit(1)


def replace_once(pat: bytes, rep: bytes, what: str):
    global html
    must_count(pat, 1, what)
    html = html.replace(pat, rep, 1)
    print(f"  ok: {what} (+{len(rep)-len(pat)} bytes)")


# ---- idempotency ---------------------------------------------------------
if V3 in html:
    ok = FOV_B in html and BOOM_B in html
    print("already v3, camera patches applied:", ok)
    sys.exit(0 if ok else 1)

# snapshot the v2 base once
bak = MOD.with_suffix(".html.bak-v2")
if not bak.exists():
    shutil.copyfile(MOD, bak)
    print("v2 snapshot saved:", bak.name)

# ---- 1. swap y3 module (v2 -> v3) ----------------------------------------
mod_src = MODULE.read_text().encode()
start_marker = b"function y3({rig:g}){"
end_marker = b"var iu={pulse:"
must_count(start_marker, 1, "y3 start")
must_count(end_marker, 1, "y3 end")
i = html.find(start_marker)
j = html.find(end_marker)
assert i < j, "y3 range invalid"
old_len = j - i
html = html[:i] + mod_src + html[j:]
print(f"  ok: y3 module swapped ({old_len} -> {len(mod_src)} bytes)")

# ---- 2. swap controller (v2 -> v3), keep the same SI head ----------------
ctl_src = CONTROLLER.read_text().encode()
must_count(b"/*SPIDER_SYSTEM_V2*/", 1, "v2 controller marker")
must_count(SI_HEAD, 1, "SI head")
i = html.find(b"/*SPIDER_SYSTEM_V2*/")
j = html.find(SI_HEAD) + len(SI_HEAD)
assert i < j, "controller span invalid"
old_len = j - i
html = html[:i] + V3 + ctl_src + b"\n" + SI_HEAD + html[j:]
print(f"  ok: controller swapped ({old_len} -> {len(V3)+len(ctl_src)+1+len(SI_HEAD)} bytes)")

# ---- 3. spider camera tuning in the shared boom --------------------------
replace_once(FOV_A, FOV_B, "camera fov spider hook")
replace_once(BOOM_A, BOOM_B, "camera boom spider hook")

# ---- syntax check of the main game script --------------------------------
i = html.rfind(b"<script>")
j = html.rfind(b"</script>")
if i < 0 or j <= i:
    print("WARN: no plain <script> found for syntax check")
else:
    js = html[i + 8:j]
    (ROOT / "report/_syntax_check.js").write_bytes(js)
    r = subprocess.run(["node", "--check", str(ROOT / "report/_syntax_check.js")],
                       capture_output=True, text=True)
    if r.returncode != 0:
        print("SYNTAX CHECK FAILED:")
        print(r.stderr[:4000])
        sys.exit(1)
    print(f"syntax check: OK (node --check, {len(js)} bytes)")

MOD.write_bytes(html)
print(f"output: {len(html)} bytes  (delta {len(html)-orig_len:+d})" if False else f"output: {len(html)} bytes")
print("sha256:", hashlib.sha256(html).hexdigest())
