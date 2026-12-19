#!/usr/bin/env python3
"""Build Spider-System v5 (TASM2-exact swing core + full clip bank).

Operates on the deployed v4.1 base (mod-spiderman/public/index.html):
  1. swaps the v4 spider module (y3) for the v5 module
     - loads the ORIGINAL 403-clip glTF (keeps the v4.1 loader fix) and
       parses ALL clips; ~150-state CL map incl. swing start variants,
       hang loop, b-chains with transition clips, 4-part finisher,
       ult pre/hits, landings, dive-straight, wall extras
  2. swaps the v4 controller for the v5 controller
     - conservative rope-constraint pendulum (per-frame tangential energy
       pump REMOVED), length-preserving plane steering, W/S rope control,
       bottom-half release pop, 62 m anchor hunt w/ 8 m head clearance,
       swFail on empty cast, hedgehop overlay, cap 39, landing severity
       (roll/landB/landS/dive-straight), b-chain combat flag
  3. keeps every v4 camera patch (already in the base; idempotent)

Idempotent: re-running on an already-v5 file is a no-op. Refuses to run
if any anchor is missing or ambiguous.
"""
import hashlib
import pathlib
import shutil
import subprocess
import sys

ROOT = pathlib.Path("/home/z/my-project/AegisGame")
MOD = ROOT / "mod-spiderman/public/index.html"
MODULE = ROOT / "scripts/spider_module_v5.js"
CONTROLLER = ROOT / "scripts/spider_controller_v5.js"

html = MOD.read_bytes()
print(f"input: {len(html)} bytes  sha256 {hashlib.sha256(html).hexdigest()[:16]}")

SI_HEAD = b"function SI(NA){if(__spActive()&&!ZA.dead){__spStep(NA);return}if(ZA.dead){"
V4 = b"/*SPIDER_SYSTEM_V4*/"
V5 = b"/*SPIDER_SYSTEM_V5*/"

# v4 camera patches that must ALREADY be present in the base
CAM_ANCHORS = [
    b"YQ=Og(YQ,__spActive()?__spCamSide()",
    b"OE=__spActive()?WB.clone().multiplyScalar(-kB-.42)",
    b"Q.rotation.set(__spActive()?__spCamPitch()",
    b"let sQ=BQ>0&&!j&&!X&&!p&&!__spActive()",
    b"let TD=!__spActive()&&VB.name===",
    b"BA=QD(BA-TA*QB,-1.43,1.43),__spLookMark&&__spLookMark()}",
    b"__spActive()&&__spKeyUp(NA.code)})",
]

Y3_START = b"function y3({rig:g}){"
Y3_END = b"var iu={pulse:"


def must_count(pat: bytes, n: int, what: str):
    c = html.count(pat)
    if c != n:
        print(f"ANCHOR FAIL [{what}]: expected {n}, found {c}: {pat[:80]!r}")
        sys.exit(1)


# ---- idempotency ---------------------------------------------------------
if V5 in html:
    ok = all(a in html for a in CAM_ANCHORS)
    print("already v5, camera patches present:", ok)
    sys.exit(0 if ok else 1)

must_count(V4, 1, "v4 controller marker")
for a in CAM_ANCHORS:
    must_count(a, 1, "v4 camera patch")

# snapshot the v4.1 base once
bak = MOD.with_suffix(".html.bak-v5")
if not bak.exists():
    shutil.copyfile(MOD, bak)
    print("v4.1 snapshot saved:", bak.name)

# ---- 1. swap y3 module (v4 -> v5) ----------------------------------------
mod_src = MODULE.read_text().encode()
must_count(Y3_START, 1, "y3 start")
must_count(Y3_END, 1, "y3 end")
i = html.find(Y3_START)
j = html.find(Y3_END)
assert i < j, "y3 range invalid"
old_len = j - i
html = html[:i] + mod_src + html[j:]
print(f"  ok: y3 module swapped ({old_len} -> {len(mod_src)} bytes)")

# ---- 2. swap controller (v4 -> v5), keep the same SI head ----------------
ctl_src = CONTROLLER.read_text().encode()
must_count(V4, 1, "v4 controller marker")
must_count(SI_HEAD, 1, "SI head")
i = html.find(V4)
j = html.find(SI_HEAD) + len(SI_HEAD)
assert i < j, "controller span invalid"
old_len = j - i
html = html[:i] + V5 + ctl_src + b"\n" + SI_HEAD + html[j:]
print(f"  ok: controller swapped ({old_len} -> {len(V5)+len(ctl_src)+1+len(SI_HEAD)} bytes)")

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
        print("SYNTAX FAIL:\n", r.stderr[:2000])
        sys.exit(1)
    print("  ok: node --check main script")

# ---- sanity: loader must fetch the ORIGINAL gltf, never the trim ---------
if b"spiderman-animations-trim.gltf" in html:
    sys.exit("REGRESSION: trim gltf referenced")
if html.count(b'fetch(P3+"spiderman-animations.gltf")') != 1:
    sys.exit("REGRESSION: original gltf fetch missing or duplicated")
print("  ok: loader references original 403-clip glTF only")

MOD.write_bytes(html)
print(f"output: {len(html)} bytes  sha256 {hashlib.sha256(html).hexdigest()}")
