#!/usr/bin/env python3
"""Build Spider-System v6.2 - the animation-glitch fix pass.

Defect classes fixed (found by duration audit + bundled three.js source):
  C1  crossFadeFrom warp=true distorted time scales on EVERY transition
      (0.6 s roll from a 2.4 s loop started at 0.25x speed)  -> warp=false
  C2  transitions FROM a clamped finished one-shot skipped the crossfade
      (isRunning() false -> hard cuts after every attack/landing/counter)
  C3  one-shot overlays replayed until ovT expired (double turns, 6x roof
      flips, fidget loops) -> t() holds; __spOv durations now come from
      SPDUR (real glTF lengths, time-scale aware)
  C4  chained cinematics (finisher 3.1 s vs 10.7 s of clips, ult 3.9 s vs
      8.7 s, skills, seals) cut every stage mid-motion -> windows are now
      computed from SPDUR at runtime
  C5  landing lock was a flat 0.62 s (roll clip is 1.0 s, diveStraight
      1.67 s) -> branch-aware real durations
  C6  climbN=4 mapped to nonexistent "climb4" -> climb3b
  C7  non-alt ultimate froze on the clamped g7 master -> unified z-chain
  C8  no dt clamp at the module/controller boundary -> clamped to 50 ms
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

def one(src, needle, name):
    c = src.count(needle)
    if c != 1:
        sys.exit(f"FATAL [{name}]: expected 1 occurrence, found {c}")
    return c

one(html, V6, "v6 marker"); one(html, SI_HEAD, "SI head")
one(html, Y3_START, "y3 start"); one(html, Y3_END, "y3 end")

M = M6.read_text()
C = C6.read_text()
for name, src in (("module", M), ("controller", C)):
    if "SPDUR" not in src:
        sys.exit(f"FATAL: {name} lost SPDUR")

# swap module (y3 region)
i = html.find(Y3_START); j = html.find(Y3_END)
old_len = j - i
html = html[:i] + M.encode() + b"\n" + html[j:]
print(f"  ok: module swapped ({old_len} -> {len(M.encode())+1} bytes)")

# swap controller (marker region)
one(html, SI_HEAD, "SI head (post-module-swap)")
i = html.find(V6); j = html.find(SI_HEAD) + len(SI_HEAD)
old_len = j - i
html = html[:i] + V6 + C.encode() + b"\n" + SI_HEAD + html[j:]
print(f"  ok: controller swapped ({old_len} -> {len(V6)+len(C.encode())+1+len(SI_HEAD)} bytes)")

r = subprocess.run(["node", "--check", str(M6)], capture_output=True, text=True)
if r.returncode != 0:
    print("SYNTAX FAIL module:\n", r.stderr[:1500]); sys.exit(1)
r = subprocess.run(["node", "--check", str(C6)], capture_output=True, text=True)
if r.returncode != 0:
    print("SYNTAX FAIL controller:\n", r.stderr[:1500]); sys.exit(1)
print("  ok: node --check module + controller")

i = html.rfind(b"<script>"); j = html.rfind(b"</script>")
js = html[i + 8:j]
(ROOT / "report/_syntax_check.js").write_bytes(js)
r = subprocess.run(["node", "--check", str(ROOT / "report/_syntax_check.js")], capture_output=True, text=True)
if r.returncode != 0:
    print("SYNTAX FAIL main script:\n", r.stderr[:2000]); sys.exit(1)
print("  ok: node --check full main script")

for probe, want, name in [
    (b"spiderman-animations-trim.gltf", 0, "trim gltf regression"),
    (b'fetch(P3+"spiderman-animations.gltf")', 1, "original gltf fetch"),
    (b"SPIDER_SYSTEM_V5", 0, "v5 marker resurfaced"),
    (b"var SPDUR=", 1, "SPDUR bank present"),
    (b"var T2=", 1, "TASM2 engine constant table present"),
    (b"crossFadeFrom(B.current,R,!1)", 1, "warp=false transitions"),
    (b"climbN===4?\"climb3b\"", 2, "climb3b mapping"),
]:
    c = html.count(probe)
    if c != want:
        sys.exit(f"REGRESSION [{name}]: found {c}, want {want}")
print("  ok: all regression probes")

MOD.write_bytes(html)
print(f"output: {len(html)} bytes  sha256 {hashlib.sha256(html).hexdigest()}")
