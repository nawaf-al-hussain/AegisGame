#!/usr/bin/env python3
"""Build Spider-System v2: rewrite the mod index.html in place.

Pipeline (verbatim-base preserved except the spider systems):
  1. swap the old retarget spiderman module (y3) for the v2 module
     (own rig, own glTF clips, no bone retargeting)
  2. inject the standalone spider controller inside the game closure
  3. rewire input (keydown/mousedown/mouseup), SI head, aE state, HUD
  4. add the Spider-Man kit movement overrides

Every patch anchors on a unique byte string; the script refuses to run
if any anchor is missing or ambiguous.
"""
import hashlib
import pathlib
import sys

ROOT = pathlib.Path("/home/z/my-project/AegisGame")
MOD = ROOT / "mod-spiderman/public/index.html"
MODULE = ROOT / "scripts/spider_module_v2.js"
CONTROLLER = ROOT / "scripts/spider_controller_v2.js"

html = MOD.read_bytes()
orig_len = len(html)

# build from the pristine v1 mod snapshot when present (idempotent rebuilds)
bak = MOD.with_suffix(".html.bak-v1")
if bak.exists():
    html = bak.read_bytes()
    orig_len = len(html)
    print("building from pristine v1 backup:", bak.name)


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


print(f"input: {orig_len} bytes")

# ---- 1. swap y3 module -------------------------------------------------
mod_src = MODULE.read_text()
ctl_src = CONTROLLER.read_text()
start_marker = b"function y3({rig:g}){"
end_marker = b"var iu={pulse:"
must_count(start_marker, 1, "y3 start")
must_count(end_marker, 1, "y3 end")
i = html.find(start_marker)
j = html.find(end_marker)
assert i < j, "y3 range invalid"
old_len = j - i
html = html[:i] + mod_src.encode() + html[j:]
print(f"  ok: y3 module replaced ({old_len} -> {len(mod_src)} bytes)")

# ---- 2. inject controller before SI ------------------------------------
si_head = b"function SI(NA){if(ZA.dead){"
replace_once(
    si_head,
    ("/*SPIDER_SYSTEM_V2*/" + ctl_src + "\n" + "function SI(NA){if(__spActive()&&!ZA.dead){__spStep(NA);return}if(ZA.dead){").encode(),
    "controller inject + SI head",
)

# ---- 3. keydown reroute --------------------------------------------------
replace_once(
    b'if(U.add(TA),TA==="Digit5"){pB.shield();return}',
    b'if(U.add(TA),__spActive()&&__spKey(NA,TA))return;if(TA==="Digit5"){pB.shield();return}',
    "keydown reroute",
)

# ---- 4. mouse reroute ----------------------------------------------------
replace_once(
    b'Qe.addEventListener("mousedown",NA=>{J!=="play"||ZA.dead||o.riding||(BB(),VI(NA.button,!0))})',
    b'Qe.addEventListener("mousedown",NA=>{J!=="play"||ZA.dead||o.riding||(__spActive()?__spMouse(NA.button,1):(BB(),VI(NA.button,!0)))})',
    "mousedown reroute",
)
replace_once(
    b'addEventListener("mouseup",NA=>{NA.button===0&&(j=!1),NA.button===2&&(X=!1)})',
    b'addEventListener("mouseup",NA=>{__spActive()?__spMouse(NA.button,0):(NA.button===0&&(j=!1),NA.button===2&&(X=!1))})',
    "mouseup reroute",
)

# ---- 5. aE web state ------------------------------------------------------
w_start = b"web:m===27?{vel:k,pos:T"
w_end = b":null,pathYaw:hg"
must_count(w_start, 1, "web state start")
must_count(w_end, 1, "web state end")
i = html.find(w_start)
j = html.find(w_end) + len(b":null")
assert i < j
html = html[:i] + b"web:__spActive()?__spState():null" + html[j:]
print(f"  ok: aE web state rewired (-{j-i-len(b'web:__spActive()?__spState():null')} bytes)")

# ---- 6. HUD: charge bar hidden in spider mode ----------------------------
replace_once(
    b'mB("charge").style.transform="scaleX("+QA+")"',
    b'mB("charge").style.transform="scaleX("+(m===27&&J==="play"?0:QA)+")"',
    "HUD charge",
)

# ---- 7. HUD: stance label -------------------------------------------------
replace_once(
    b'Dw(mB("stance"),(VB.name||f.label||',
    b'Dw(mB("stance"),(m===27&&J==="play"?__spStance():VB.name||f.label||',
    "HUD stance",
)

# ---- 8. Spider-Man kit movement overrides ---------------------------------
replace_once(
    b'lower."}},$w=xl.map(',
    b'lower."},"Spider-Man":{run:9.6,sprint:16.5,carry:.92,throttle:4.6,tip:"Hold LMB to web-swing. RMB web-zips to a point. Q web-shots. F melee combo."}},$w=xl.map(',
    "kit overrides",
)

# ---- syntax check of the main game script (last plain <script> block) ----
i = html.rfind(b"<script>")
j = html.rfind(b"</script>")
if i < 0 or j <= i:
    print("WARN: no plain <script> found for syntax check")
else:
    js = html[i + 8:j]
    (ROOT / "report/_syntax_check.js").write_bytes(js)
    import subprocess
    r = subprocess.run(["node", "--check", str(ROOT / "report/_syntax_check.js")],
                       capture_output=True, text=True)
    if r.returncode != 0:
        print("SYNTAX CHECK FAILED:")
        print(r.stderr[:4000])
        sys.exit(1)
    print(f"syntax check: OK (node --check, {len(js)} bytes)")

MOD.write_bytes(html)
print(f"output: {len(html)} bytes  (delta {len(html)-orig_len:+d})")
print("sha256:", hashlib.sha256(html).hexdigest())
