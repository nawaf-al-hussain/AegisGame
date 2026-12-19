#!/usr/bin/env python3
"""Build Spider-System v4 (swingverse camera + wall/parkour/combat tiers).

Operates on the deployed v3 base (mod-spiderman/public/index.html). v4:
  1. swaps the v3 spider module (y3) for the v4 module
     (~70 TASM2 clips incl. wall/parkour/catapult/combat; the body-yaw
      counter-rotation FIX: the controller state arrives nested in web{},
      v3 read top-level h.yaw/h.myaw which never existed, so the visible
      model spun with the camera)
  2. swaps the v3 controller for the v4 controller
     (drawn camera cy/cp, free-coast assist, wall system, catapult,
      vaults, c1..c7, dodge/counter/finisher/ultimate, KeyC/KeyZ)
  3. patches the shared camera Ce() for spider mode:
     - YQ lateral offset  -> __spCamSide() (shoulder lead + pan lean)
     - boom vector        -> clean spider boom (no stale iron-man terms)
     - Q.rotation         -> __spCamYaw()/__spCamPitch() (drawn basis)
     - punch-cam + vertical-loop cutscenes gated off in spider mode
  4. dE mouse handler marks the look (__spLookMark -> assist reset)
  5. keyup listener routes __spKeyUp (Space release = wall jump/catapult)

Idempotent: re-running on an already-v4 file is a no-op. Refuses to run
if any anchor is missing or ambiguous.
"""
import hashlib
import pathlib
import shutil
import subprocess
import sys

ROOT = pathlib.Path("/home/z/my-project/AegisGame")
MOD = ROOT / "mod-spiderman/public/index.html"
MODULE = ROOT / "scripts/spider_module_v4.js"
CONTROLLER = ROOT / "scripts/spider_controller_v4.js"

html = MOD.read_bytes()
print(f"input: {len(html)} bytes  sha256 {hashlib.sha256(html).hexdigest()[:16]}")

SI_HEAD = b"function SI(NA){if(__spActive()&&!ZA.dead){__spStep(NA);return}if(ZA.dead){"
V3 = b"/*SPIDER_SYSTEM_V3*/"
V4 = b"/*SPIDER_SYSTEM_V4*/"

YQ_A = b"YQ=Og(YQ,.79*(1-zQ)*(1-d)+.168*lB-.73*EQ-.24*f.slip*(1-Y)+Y*.13-.74*O-.34*JB+.68*QB,6,NA)"
YQ_B = b"YQ=Og(YQ,__spActive()?__spCamSide():.79*(1-zQ)*(1-d)+.168*lB-.73*EQ-.24*f.slip*(1-Y)+Y*.13-.74*O-.34*JB+.68*QB,6,NA)"
OE_A = b"let DE=.113*d*(1-Math.max(Y,_))*(1-XA.smoothstep(wQ.spawnZ-T.z,1,14)),OE=WB.clone().multiplyScalar(-kB-.46*aC+.45*IA*(1-d)).addScaledVector(dB,YQ).addScaledVector(jE,.48+O*.16+DE*kB)"
OE_B = b"let DE=.113*d*(1-Math.max(Y,_))*(1-XA.smoothstep(wQ.spawnZ-T.z,1,14)),OE=__spActive()?WB.clone().multiplyScalar(-kB-.42).addScaledVector(dB,YQ):WB.clone().multiplyScalar(-kB-.46*aC+.45*IA*(1-d)).addScaledVector(dB,YQ).addScaledVector(jE,.48+O*.16+DE*kB)"
ROT_A = b'Q.rotation.set(BA-DE-.0405*EC+sA*Math.sin($*83)*.047,V,S*(.13+f.drift*.27)-.26*f.slip*(1-Y)+.062*Math.sin(f.roll)+sA*Math.cos($*95)*.045,"YXZ")'
ROT_B = b'Q.rotation.set(__spActive()?__spCamPitch()+sA*Math.sin($*83)*.047:BA-DE-.0405*EC+sA*Math.sin($*83)*.047,__spActive()?__spCamYaw()+sA*Math.cos($*95)*.045:V,S*(.13+f.drift*.27)-.26*f.slip*(1-Y)+.062*Math.sin(f.roll)+sA*Math.cos($*95)*.045,"YXZ")'
PUNCH_A = b"let sQ=BQ>0&&!j&&!X&&!p&&!bI(TA.action);"
PUNCH_B = b"let sQ=BQ>0&&!j&&!X&&!p&&!__spActive()&&!bI(TA.action);"
TD_A = b'let TD=VB.name==="Vertical loop"?Math.sin(VB.phase*Math.PI)**2:0;'
TD_B = b'let TD=!__spActive()&&VB.name==="Vertical loop"?Math.sin(VB.phase*Math.PI)**2:0;'
DE_A = b"BA=QD(BA-TA*QB,-1.43,1.43)}"
DE_B = b"BA=QD(BA-TA*QB,-1.43,1.43),__spLookMark&&__spLookMark()}"
KU_A = b'addEventListener("keyup",NA=>{XI.down(NA.code)||HA?.down(NA.code)||(U.delete(NA.code),NA.code==="Digit6"&&pB.release())})'
KU_B = b'addEventListener("keyup",NA=>{XI.down(NA.code)||HA?.down(NA.code)||(U.delete(NA.code),NA.code==="Digit6"&&pB.release()),__spActive()&&__spKeyUp(NA.code)})'

Y3_START = b"function y3({rig:g}){"
Y3_END = b"var iu={pulse:"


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
if V4 in html:
    ok = (YQ_B in html and OE_B in html and ROT_B in html and KU_B in html
          and DE_B in html)
    print("already v4, camera patches applied:", ok)
    sys.exit(0 if ok else 1)

must_count(V3, 1, "v3 marker (build on top of v3)")
if V3 not in html:
    sys.exit("v3 marker missing - build v3 first")
# snapshot the v3 base once
bak = MOD.with_suffix(".html.bak-v3")
if not bak.exists():
    shutil.copyfile(MOD, bak)
    print("v3 snapshot saved:", bak.name)

# ---- 1. swap y3 module (v3 -> v4) ----------------------------------------
mod_src = MODULE.read_text().encode()
must_count(Y3_START, 1, "y3 start")
must_count(Y3_END, 1, "y3 end")
i = html.find(Y3_START)
j = html.find(Y3_END)
assert i < j, "y3 range invalid"
old_len = j - i
html = html[:i] + mod_src + html[j:]
print(f"  ok: y3 module swapped ({old_len} -> {len(mod_src)} bytes)")

# ---- 2. swap controller (v3 -> v4), keep the same SI head ----------------
ctl_src = CONTROLLER.read_text().encode()
must_count(V3, 1, "v3 controller marker")
must_count(SI_HEAD, 1, "SI head")
i = html.find(V3)
j = html.find(SI_HEAD) + len(SI_HEAD)
assert i < j, "controller span invalid"
old_len = j - i
html = html[:i] + V4 + ctl_src + b"\n" + SI_HEAD + html[j:]
print(f"  ok: controller swapped ({old_len} -> {len(V4)+len(ctl_src)+1+len(SI_HEAD)} bytes)")

# ---- 3. swingverse camera patches in the shared Ce() ---------------------
replace_once(YQ_A, YQ_B, "camera side/shoulder hook")
replace_once(OE_A, OE_B, "camera boom spider branch")
replace_once(ROT_A, ROT_B, "camera drawn yaw/pitch hooks")
replace_once(PUNCH_A, PUNCH_B, "punch-cam gate")
replace_once(TD_A, TD_B, "vertical-loop gate")

# ---- 4. mouse look marker (assist reset) ---------------------------------
replace_once(DE_A, DE_B, "dE look mark")

# ---- 5. keyup route (catapult release / wall jump) -----------------------
replace_once(KU_A, KU_B, "keyup spider route")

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

MOD.write_bytes(html)
print(f"output: {len(html)} bytes  sha256 {hashlib.sha256(html).hexdigest()}")
