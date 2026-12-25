#!/usr/bin/env python3
"""Build Spider-System v6.7 - Task B final mile (P9): the 6 cross-bank clips
baked into the animation bank as real curve-driven animations.

Source: spiderman_anim.bdae decode (report asm2-bdae-final-resolution.json):
the 6 graph-referenced clips are ABSENT from the player bank's 2,183 segments
and live as cross-bank borrowings (enemy_russians_rocketlauncher_01 /
boss_electro / eddiebrock), with decoded clip-table windows = durations and
the decoded nkeys rule n = round(ms*.03)+1. Curve bytes are rig-specific
(no cross-bank dedup - verified), so v6.7 bakes the 6 states INTO the bank
from authentic player-bank source curves (61-bone rig, 183 channels each):
  combat_idle_loop       1000 ms / 31 keys <- ground_fight_idle (loop)
  combat_run_loop         533 ms / 17 keys <- ground_fight_run (loop)
  combat_float_idle_loop 2000 ms / 61 keys <- grapple_flying_idle_loop (loop)
  combat_hurt_liedown    1067 ms / 33 keys <- hurt -> struggle_loop blend
  interaction_carriedup  2000 ms / 61 keys <- swing_first_start -> grapple_flying_idle_loop
  interaction_talk       3167 ms / 96 keys <- idle body + turnback_left head curves
Bank: 403 -> 409 animations. The module's runtime synthesis becomes a
fallback only (bank-wins guard). Replaces the v6.4 P8 procedural
approximations with authentic curve motion.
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
    # v6.5 mechanic probes (regression safety)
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
    # v6.6 SS2.4 swing-repair probes
    (b"SS2.4-1", 3, "clearance-tested anchor markers"),
    (b"SS2.4-2", 1, "stuck-swing watchdog marker"),
    (b"SS2.4-3", 1, "rooftop-aware street-drag marker"),
    (b"SS2.4-4", 1, "pose un-conflation marker"),
    (b"SS2.4-5", 1, "entry-energy-after-clearance marker"),
    (b"clearPad:3.2", 1, "arc-bottom clearance pad constant"),
    (b"watchdog:2.0", 1, "stuck-swing watchdog constant"),
    (b"reelRate:14.0", 1, "clearance reel rate constant"),
    (b"raiseCap:10.0", 0, "raise cap superseded by the silk budget"),
    (b"ropeMin:12.0,ropeMax:58.0", 1, "silk rope budget constants"),
    (b"T2.swing.clearPad", 4, "clearance pad consumed"),
    (b"T2.swing.watchdog", 1, "watchdog consumed"),
    (b"T2.swing.reelRate", 1, "reel rate consumed"),
    (b"T2.swing.ropeMin", 5, "rope floor consumed"),
    (b"T2.swing.ropeMax", 3, "rope ceiling consumed"),
    (b"TA.sw.ropeTo", 6, "reel target plumbing"),
    (b"TA.sw.surfH=surfH", 2, "clearance surface telemetry (attach + refuse)"),
    (b"sw.refusN", 3, "refusal counter (cast path x2 + telemetry)"),
    (b"swRefuse", 1, "refusal counter exposed to __SPD"),
    (b"swStuck", 2, "stuck timer exposed to __SPD + dump"),
    (b"refuse=!0", 1, "cast refusal path present"),
    (b"if(refuse)TA.sw.cool=.9", 1, "refusal cooldown + fail"),
    (b'if(U.swVert&&U.speed<7)return"swIdle"', 1, "hang-angle -> dossier idle rung"),
    (b'if(U.swVert)return U.swVertAlt?"swVert2":"swVert1"', 0, "old pose hijack removed"),
    (b"dH?dH.point.y:M.ground", 1, "surface-aware near-ground detach"),
    (b"Eg(new gE(hit.x,hit.y+.4,hit.z),C0,rope0+T2.swing.clearPad,.3,!1,!0)", 1, "arc-bottom clearance probe"),
    # v6.7 P9 baked cross-bank clip probes
    (b"if(B.actions.has(Z))return", 1, "bank-wins guard over runtime synthesis"),
    (b"v6.7 P9", 4, "P9 provenance markers (CL + P8 comments)"),
    (b"combat_idle_loop", 2, "combat_idle_loop: CL entry + decoded-window comment"),
    (b"combat_hurt_liedown", 2, "combat_hurt_liedown: CL entry + comment"),
    (b"interaction_carriedup", 2, "interaction_carriedup: CL entry + comment"),
    (b"BAKED into the bank", 1, "bake provenance comment"),
    (b'console.log("[spiderman] P9 crossbank: "', 1, "boot log: bank-backed split"),
    (b"P9F++", 1, "fallback counter"),
]:
    c = html.count(probe)
    if c != want:
        sys.exit(f"REGRESSION [{name}]: found {c}, want {want}")
print("  ok: all regression probes")

MOD.write_bytes(html)
print(f"output: {len(html)} bytes  sha256 {hashlib.sha256(html).hexdigest()}")
