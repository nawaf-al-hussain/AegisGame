#!/usr/bin/env python3
"""Build Spider-System v6.5 - the dossier mechanics pass.

Source: ASM2_SpiderMan_Animation_Mechanics.pdf (2026-12-22 edition) +
ASM2_spiderman_animation_catalog.xlsx. Closes the remaining 1:1 gaps:
  M1  ground melee ladder C1->C3->C4->C5->C6->C7 (ch.6.1, C2 not a link)
  M2  air fb ladder fb1->fb3->fb4->fb5->fb6 (ch.9) + MCAerialCombo
      attack01..05 + stormpunch_end + float-fall landing catch (ch.6.3)
  M3  counter near/far by aim distance (Table 9 radii 15.276948/15.148748)
      + range->direct follow-up + pre-counter BB/BF variants (ch.6.3)
  M4  StraightUp double-tap pull-up with per-tier magnitudes (ch.4/10/12.2)
  M5  Super Status tiers 50/80/100, one-hit, persists until down (ch.10/13);
      heavy d7 + ultimate g7 gated on Super Status (UI_Need_Skill)
  M6  web fluid limit + regen + Range-skill extend (Web_Shoot_Restrict)
  M7  seal variant picked by target position + super seal (ch.6.4)
  M8  crouch stance + crouch grapple casts (ch.8)
  M9  catapult get_ready -> ready_loop -> shoot_start -> shoot -> air chain
  M10 FailSwing on ceiling/break (ch.5.2), AutoEdgeJump wall_run_to_roof_air
      at speed (ch.5.3), MCFarToTarget far_attack (ch.6.1)
  M11 anim LOD frame-skip (Anim_FrameSkip_* ch.3/12) + T2G graphml payload
      constant layer (Table 9 + Appendix C, values [D])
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
    (b"var T2G=", 1, "v6.5 graphml payload layer present"),
    (b"crossFadeFrom(B.current,R,!1)", 1, "warp=false transitions"),
    (b"climbN===4?\"climb3b\"", 2, "climb3b mapping"),
    # v6.5 mechanic probes
    (b'LN=[1,3,4,5,6,7]', 1, "melee ladder skips C2"),
    (b"float_fight_fallon", 5, "float-fall catch family wired"),
    (b"crouch_basic", 2, "crouch stance bound"),
    (b"spiderman_catapult_get_ready", 1, "catapult get_ready bound"),
    (b"spiderman_catapult_shoot_start", 1, "catapult shoot_start bound"),
    (b"ground_fight_counter_range_to_direct", 1, "range->direct follow-up bound"),
    (b"UI_Need_Skill", 2, "Super Status refusal toasts"),
    (b"__spSeal", 2, "seal variant picker wired"),
    (b"function lodSkip(", 1, "anim LOD helper present"),
    (b"stUp1:[-35.0,-38.0,-40.0,-42.0]", 1, "StraightUp_1 tier magnitudes"),
    (b"stUp2:[-54.0,-58.0,-60.0,-62.0]", 1, "StraightUp_2 tier magnitudes"),
    (b"attachR:15.276948", 1, "T2G attach radius verbatim"),
    (b"combo1:50,combo2:80,combo3:100", 1, "Super Status thresholds"),
    (b"webAmmo", 7, "web fluid system wired"),
]:
    c = html.count(probe)
    if c != want:
        sys.exit(f"REGRESSION [{name}]: found {c}, want {want}")
print("  ok: all regression probes")

MOD.write_bytes(html)
print(f"output: {len(html)} bytes  sha256 {hashlib.sha256(html).hexdigest()}")
