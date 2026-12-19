#!/usr/bin/env python3
"""Derive scripts/spider_v6_unittest.js from the v5 suite:
paths v5->v6, assertions updated for virtual-anchor/no-reel/2-type-landing,
plus new v6 blocks (auto-release chain, air dodge, web pull, seal, ultAlt,
counter windup, swing kinds, state exports)."""
import pathlib

SRC = pathlib.Path("/home/z/my-project/AegisGame/scripts/spider_v5_unittest.js")
DST = pathlib.Path("/home/z/my-project/AegisGame/scripts/spider_v6_unittest.js")
s = SRC.read_text()

def rep(old, new):
    global s
    if s.count(old) != 1:
        raise SystemExit(f"TEST PATCH FAIL: count={s.count(old)} for {old[:80]!r}")
    s = s.replace(old, new)

rep("spider_controller_v5.js", "spider_controller_v6.js")
rep("spider_module_v5.js", "spider_module_v6.js")
rep('/* Spider-System v5 logic verification', '/* Spider-System v6 logic verification')
rep("== v5 swing: conservative pendulum", "== v6 swing: virtual sky anchor + conservative pendulum")
rep("== v5 swing: release phase boost", "== v6 swing: release phase boost")
rep("== v5 swing: cast kinds & fail", "== v6 swing: cast kinds & always-cast")
rep("== v5 swing: rope control + descend", "== v6 swing: rope control + descend")
rep("== v5 animMachine: swing states", "== v6 animMachine: swing states")
rep("== v5 animMachine: landings & jumps", "== v6 animMachine: landings & jumps")
rep("== v5 animMachine: combat sequences", "== v6 animMachine: combat sequences")
rep("== v5 controller: dodge sets chainB", "== v6 controller: dodge sets chainB")
rep("== v5 controller: b-chain damage + timings", "== v6 controller: b-chain damage + timings")

# virtual anchor cast checks
rep('''  check("cast attaches with a 20 m steep anchor", attachSwing(15), C.SP.sw.attached);
  check("rope ~= 20", Math.abs(C.SP.sw.rope - 20) < 0.5, C.SP.sw.rope);''',
'''  check("cast attaches (virtual sky anchor, no raycast)", attachSwing(15), C.SP.sw.attached);
  check("anchor is a virtual sky point 34.5 m above the eye", Math.abs(C.SP.sw.anchor.y - 36) < .01, C.SP.sw.anchor.y);
  check("anchor sits 13.5 m ahead of travel", Math.abs(C.SP.sw.anchor.x - 13.5) < .01, C.SP.sw.anchor.x);
  check("rope spans to the virtual anchor", Math.abs(C.SP.sw.rope - Math.hypot(13.5, 34.5)) < .2, C.SP.sw.rope);''')

# always-cast replaces low-anchor rejection
rep('''  // empty cast (anchor too low) -> swFail overlay, no attach
  resetState(); G.b = false; C.SP.lmb = true;
  ray({ at: 5, normal: new V3(0, -1, 0) });   // 5m up probe1 (~4.9 gain < 8)
  step(); step();
  check("low anchor rejected", !C.SP.sw.attached, C.SP.sw.attached);
  check("swFail overlay on empty cast", C.SP.ov === "swFail", C.SP.ov);
  C.SP.lmb = false;''',
'''  // v6 fact fix: casting ALWAYS succeeds - the web goes to the sky, never swFail
  resetState(); G.b = true; C.SP.lmb = true; C.SP.sw.first = false;
  step(); step();
  check("cast from standstill always attaches (TASM2)", C.SP.sw.attached, C.SP.sw.attached);
  check("no swFail overlay in v6", C.SP.ov !== "swFail", C.SP.ov);
  check("ground cast kind", C.SP.sw.kind === "ground" || C.SP.sw.kind === "groundUp", C.SP.sw.kind);
  C.SP.lmb = false; C.__spDetach(false);''')

# W no longer reels
rep('  check("W reels the rope in", C.SP.sw.rope < rope0 - 1, C.SP.sw.rope.toFixed(1) + " vs " + rope0);',
    '  check("v6: W no longer reels (TASM2 has no reel)", Math.abs(C.SP.sw.rope - rope0) < .01, C.SP.sw.rope.toFixed(1) + " vs " + rope0);')

# landing: two types via landT/landRoll/hSpd
rep('''  check("light landing -> landS", AM.animMachine(A({ landVy: -12 })) === "landS");
  check("heavy landing -> landB", AM.animMachine(A({ landVy: -20 })) === "landB");
  check("crash landing -> roll", AM.animMachine(A({ landVy: -30 })) === "roll");
  check("dive straight landing -> diveStraight", AM.animMachine(A({ landVy: -20, diveLand: true })) === "diveStraight");''',
'''  check("normal landing -> landS", AM.animMachine(A({ landT: .4, landRoll: false, hSpd: 4 })) === "landS");
  check("fast touchdown -> crouch roll", AM.animMachine(A({ landT: .4, landRoll: true, hSpd: 14 })) === "roll");
  check("landing lock expired -> locomotion states", ["landS", "roll"].indexOf(AM.animMachine(A({ landT: 0 }))) < 0, AM.animMachine(A({ landT: 0 })));''')

# v6 new blocks before the RESULT line
NEW = r'''
console.log("== v6 controller: touchdown arms the landing lock ==");
{
  resetState();
  G.b = false; G.T.set(0, 3, 0); G.k.set(2, 0, 0); C.SP.prevB = false;
  for (let i = 0; i < 40 && !G.b; i++) step();
  check("touchdown detected", G.b === true, G.b);
  check("touchdown arms the landT lock (~0.62 s)", C.SP.landT > .5, +C.SP.landT.toFixed(2));
  check("slow touchdown -> normal landing (no roll)", C.SP.landRoll === false, C.SP.landRoll);
}

console.log("== v6 swing: auto-release + hold-to-chain (TASM2 cadence) ==");
{
  check("attach for auto-release test", attachSwing(15), true);
  C.SP.sw.anchor.set(0, 30, 0); C.SP.sw.rope = 12;
  G.T.set(6, 17.9, 0); G.k.set(20, 0, 0);
  C.SP.lmb = true;
  let released = false, reattached = false;
  for (let i = 0; i < 400 && !reattached; i++) {
    step();
    if (!C.SP.sw.attached) released = true;
    if (released && C.SP.sw.attached) reattached = true;
  }
  check("web auto-releases at the end of the arc", released, released);
  check("holding the button chains the next cast", reattached, reattached);
  C.SP.lmb = false; C.__spDetach(false);
}

console.log("== v6 swing: cast kinds back/para + straight-up ==");
{
  resetState(); G.b = false; G.k.set(10, 0, 0); KEYS.add("KeyS");
  C.SP.lmb = true; C.SP.sw.first = false; C.SP.sw.cool = 0; C.SP.webCastT = 0;
  step();
  check("backward cast -> swing_back_special", C.SP.sw.kind === "back", C.SP.sw.kind);
  KEYS.delete("KeyS"); C.SP.lmb = false; C.__spDetach(false);
  resetState(); G.b = false; G.k.set(6, -16, 0);
  C.SP.lmb = true; C.SP.sw.first = false; C.SP.sw.cool = 0; C.SP.webCastT = 0;
  step();
  check("fast-fall cast -> parachute-start kind", C.SP.kind === undefined && C.SP.sw.kind === "para", C.SP.sw.kind);
  C.SP.lmb = false; C.__spDetach(false);
  check("straight-up hang -> swVert1", AM.animMachine({ mode: "swing", speed: 10, vy: 0, swVert: true, swVertAlt: false, sw: { t: 1, quitT: 0, attached: true, kind: "basic" } }) === "swVert1");
  check("straight-up hang alt -> swVert2", AM.animMachine({ mode: "swing", speed: 10, vy: 0, swVert: true, swVertAlt: true, sw: { t: 1, quitT: 0, attached: true, kind: "basic" } }) === "swVert2");
  check("back start maps to clip", AM.animMachine({ mode: "swing", speed: 0, sw: { t: .1, quitT: 0, kind: "back" } }) === "swBackSp");
  check("parachute start maps to clip", AM.animMachine({ mode: "swing", speed: 0, sw: { t: .1, quitT: 0, kind: "para" } }) === "swStartPara");
}

console.log("== v6 combat: counter windup + range variants ==");
{
  check("pre-counter state", AM.animMachine({ ctrT: 1.3, ctrPre: "BL", ctrDir: "L" }) === "preCtBL");
  check("counter direct after windup", AM.animMachine({ ctrT: .8, ctrDir: "F" }) === "ctrF");
  check("counter range variant", AM.animMachine({ ctrT: .8, ctrDir: "LRg" }) === "ctrLRg");
  resetState(); C.SP.dodgeDir = "L"; C.__spCounter();
  check("counter arms 1.48 s with BL windup", C.SP.ctrT > 1.4 && C.SP.ctrPre === "BL", [C.SP.ctrT, C.SP.ctrPre]);
}

console.log("== v6 combat: seal finisher chain ==");
{
  resetState(); G.b = true;
  C.__spFinisher();
  check("finisher arms the seal chain", C.SP.finUsed === 1, C.SP.finUsed);
  for (let i = 0; i < 200 && C.SP.finT > 0; i++) step();
  check("seal chain starts when the finisher ends", C.SP.sealT > 1.9, +C.SP.sealT.toFixed(2));
  check("seal part 1 state", AM.animMachine(C.__spState()) === "seal1", AM.animMachine(C.__spState()));
}

console.log("== v6 combat: ultimate energy z-chain alt ==");
{
  resetState(); G.b = true;
  C.__spKey({ preventDefault() {}, repeat: false }, "KeyZ");
  const alt0 = C.SP.ultAlt;
  check("ultimate fires", C.SP.ultT > 3, C.SP.ultT);
  check("z-chain on alt cast", AM.animMachine(Object.assign(C.__spState(), { ultT: 2.0 })) === (alt0 ? "z1" : "ult"), AM.animMachine(Object.assign(C.__spState(), { ultT: 2.0 })));
}

console.log("== v6 movement: air dodge / web pull / zip landing ==");
{
  resetState();
  G.b = false; G.k.set(0, -2, 0); C.SP.dodgeT = 0;
  C.__spKey({ preventDefault() {}, repeat: false }, "KeyC");
  check("air dodge fires (dir A)", C.SP.dodgeT > 0 && C.SP.dodgeDir === "A", [C.SP.dodgeT, C.SP.dodgeDir]);
  check("air dodge overlays the TASM2 air-dodge clip", C.SP.ov === "airDodR" || C.SP.ov === "airDodL", C.SP.ov);
  check("air dodge adds lateral impulse", Math.abs(G.k.x) > 7, +G.k.x.toFixed(2));

  resetState();
  C.__spKey({ preventDefault() {}, repeat: false }, "KeyV");
  check("web pull with no target -> fail", C.SP.pullFailT > 0, C.SP.pullFailT);
  check("fail plays wPullFail", AM.animMachine(C.__spState()) === "wPullFail", AM.animMachine(C.__spState()));
  resetState();
  ray({ at: 10, normal: new V3(0, 0, 1) });
  C.__spKey({ preventDefault() {}, repeat: false }, "KeyV");
  check("web pull with target -> pull state", C.SP.pullT > 0 && C.SP.pullOK, [C.SP.pullT, C.SP.pullOK]);
  check("pull plays wPull", AM.animMachine(C.__spState()) === "wPull", AM.animMachine(C.__spState()));

  resetState();
  C.SP.zip.on = true; C.SP.zip.target.set(20, 0, 0); G.T.set(0, 0, 0); G.k.set(20, 0, 0);
  C.__spZipCancel();
  check("fast zip landing -> run kind", C.SP.zip.endK === "run", C.SP.zip.endK);
  C.SP.zip.on = true; C.SP.zip.target.set(20, 0, 0); G.k.set(3, 0, 0);
  C.__spZipCancel();
  check("slow zip landing -> crouch kind", C.SP.zip.endK === "crouch", C.SP.zip.endK);
  check("zip run kind -> zip2Run clip", AM.animMachine({ mode: "zip", zip: { endT: .3, endK: "run", t: 1, kind: "short" } }) === "zip2Run");
}

console.log("== v6 state exports ==");
{
  resetState(); G.k.set(3, -1, 4);
  const st = C.__spState();
  check("state exports hSpd", Math.abs(st.hSpd - 5) < 1e-6, st.hSpd);
  check("state exports landT/landRoll/pullT", st.landT === 0 && st.landRoll === false && st.pullT === 0, [st.landT, st.landRoll, st.pullT]);
}
'''
rep('''  C.SP.sw.first = true; C.SP.sw.groundAlt = false;''',
'''  C.SP.sw.first = true; C.SP.sw.groundAlt = false; C.SP.sw.hasBot = false;
  Object.assign(C.SP, { sealT: 0, finUsed: 0, pullT: 0, pullFailT: 0, landT: 0, landRoll: false,
    dodgeAlt: false, ultAlt: false, gfiSet: false, catAirQ: 0, idleFxT: 3, swVert: false, swVertAlt: false });
  delete C.SP.zip.endK;''')

rep('console.log("\\nRESULT: ', NEW + '\nconsole.log("\\nRESULT: ')

DST.write_text(s)
print("wrote", DST.name, len(s), "bytes")
