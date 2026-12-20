#!/usr/bin/env python3
"""Build Spider-System v6.1b - two late fixes found by the v6.1 unittest:

 M10b: standing high-jump rise plays jump_from_idle_high in the AIR branch
       (the grounded jumpT<.34 window is consumed on the takeoff frame itself,
       so the air branch must own the anim).
 C26 : BUG FIX - terrain-clamp landings never recorded landVy, so the landing
       severity tiers read stale data on the most common landing surface.

One-shot strict patcher on top of the v6.1 module/controller, then re-swaps
both into index.html with the same gates as build_spider_v61.py.
"""
import hashlib, pathlib, subprocess, sys

ROOT = pathlib.Path("/home/z/my-project/AegisGame")
MOD = ROOT / "mod-spiderman/public/index.html"
M6 = ROOT / "scripts/spider_module_v6.js"
C6 = ROOT / "scripts/spider_controller_v6.js"

html = MOD.read_bytes()
print(f"input: {len(html)} bytes  sha256 {hashlib.sha256(html).hexdigest()[:16]}")

V6 = b"/*SPIDER_SYSTEM_V6*/"
SI_HEAD = b"function SI(NA){if(__spActive()&&!ZA.dead){__spStep(NA);return}if(ZA.dead){"
Y3_START = b"function y3({rig:g}){"
Y3_END = b"var iu={pulse:"

if V6 not in html:
    sys.exit("FATAL: v6 marker missing")

def patches(src, table, name):
    for n, (old, new) in enumerate(table):
        c = src.count(old)
        if c != 1:
            print(f"PATCH FAIL [{name} #{n}]: expected 1 occurrence, found {c}\n  old: {old[:110]!r}")
            sys.exit(1)
        src = src.replace(old, new)
    return src

MODULE_PATCHES = [
('  if(U.airT>.45&&(U.vy||0)>3)return U.speed>9?"jumpRise":"jumpIdleRise";',
 '  if(U.highJump&&(U.vy||0)>1)return U.airT<.16?"jumpHighStart":"jumpHigh";\n  if(U.airT>.45&&(U.vy||0)>3)return U.speed>9?"jumpRise":"jumpIdleRise";'),
]

CONTROLLER_PATCHES = [
('''let Mc=M.ground(T.x,T.z);
 if(T.y<=Mc+.025){
  T.y=Mc+.021,k.y=Math.max(0,k.y);''',
'''let Mc=M.ground(T.x,T.z);
 if(T.y<=Mc+.025){
  TA.landVy=Math.min(TA.prevVy,k.y),
  T.y=Mc+.021,k.y=Math.max(0,k.y);'''),
]

M = patches(M6.read_text(), MODULE_PATCHES, "module")
C = patches(C6.read_text(), CONTROLLER_PATCHES, "controller")
M6.write_text(M)
C6.write_text(C)
print(f"module v6.1b: {len(M)} B   controller v6.1b: {len(C)} B")

for f in (M6, C6):
    r = subprocess.run(["node", "--check", str(f)], capture_output=True, text=True)
    if r.returncode != 0:
        print("SYNTAX FAIL", f.name, ":\n", r.stderr[:1500]); sys.exit(1)
    print("  ok: node --check", f.name)

must1 = lambda p, w: sys.exit(f"ANCHOR FAIL: count={html.count(p)}") if html.count(p) != w else None
must1(Y3_START, 1); must1(Y3_END, 1); must1(SI_HEAD, 1); must1(V6, 1)

i = html.find(Y3_START); j = html.find(Y3_END)
old_len = j - i
html = html[:i] + M.encode() + html[j:]
print(f"  ok: y3 module swapped ({old_len} -> {len(M.encode())} bytes)")

i = html.find(V6); j = html.find(SI_HEAD) + len(SI_HEAD)
old_len = j - i
html = html[:i] + V6 + C.encode() + b"\n" + SI_HEAD + html[j:]
print(f"  ok: controller swapped ({old_len} -> {len(V6)+len(C.encode())+1+len(SI_HEAD)} bytes)")

i = html.rfind(b"<script>"); j = html.rfind(b"</script>")
js = html[i + 8:j]
(ROOT / "report/_syntax_check.js").write_bytes(js)
r = subprocess.run(["node", "--check", str(ROOT / "report/_syntax_check.js")], capture_output=True, text=True)
if r.returncode != 0:
    print("SYNTAX FAIL main script:\n", r.stderr[:2000]); sys.exit(1)
print("  ok: node --check main script")

if b"spiderman-animations-trim.gltf" in html:
    sys.exit("REGRESSION: trim gltf referenced")
if html.count(b'fetch(P3+"spiderman-animations.gltf")') != 1:
    sys.exit("REGRESSION: original gltf fetch missing or duplicated")
if b"SPIDER_SYSTEM_V5" in html:
    sys.exit("REGRESSION: v5 marker resurfaced")

MOD.write_bytes(html)
print(f"output: {len(html)} bytes  sha256 {hashlib.sha256(html).hexdigest()}")
