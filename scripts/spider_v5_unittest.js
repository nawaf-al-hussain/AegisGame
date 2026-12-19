#!/usr/bin/env node
/* Spider-System v5 logic verification (no renderer).
   Focus of v5: the TASM2 swing core must be CONSERVATIVE (no per-frame
   energy pump), rope-constrained, phase-aware on release, and the full
   clip bank must back every state the anim machine can emit. */
"use strict";
const fs = require("fs");

/* ---------------- minimal engine mocks (same harness as v4) ---------------- */
class V3 {
  constructor(x = 0, y = 0, z = 0) { this.x = x; this.y = y; this.z = z; }
  set(x, y, z) { this.x = x; this.y = y; this.z = z; return this; }
  copy(v) { this.x = v.x; this.y = v.y; this.z = v.z; return this; }
  clone() { return new V3(this.x, this.y, this.z); }
  add(v) { this.x += v.x; this.y += v.y; this.z += v.z; return this; }
  sub(v) { this.x -= v.x; this.y -= v.y; this.z -= v.z; return this; }
  multiplyScalar(s) { this.x *= s; this.y *= s; this.z *= s; return this; }
  divideScalar(s) { s = s || 1; this.x /= s; this.y /= s; this.z /= s; return this; }
  addScaledVector(v, s) { this.x += v.x * s; this.y += v.y * s; this.z += v.z * s; return this; }
  lengthSq() { return this.x * this.x + this.y * this.y + this.z * this.z; }
  length() { return Math.hypot(this.x, this.y, this.z); }
  setLength(l) { return this.normalize().multiplyScalar(l); }
  normalize() { return this.divideScalar(this.length() || 1); }
  dot(v) { return this.x * v.x + this.y * v.y + this.z * v.z; }
  lerp(v, a) { this.x += (v.x - this.x) * a; this.y += (v.y - this.y) * a; this.z += (v.z - this.z) * a; return this; }
  negate() { this.x = -this.x; this.y = -this.y; this.z = -this.z; return this; }
  distanceTo(v) { return Math.hypot(this.x - v.x, this.y - v.y, this.z - v.z); }
}
const QD = (v, a, b) => Math.max(a, Math.min(b, v));
const Og = (v, t, rate, dt) => t + (v - t) * Math.exp(-rate * dt);
const XA = { clamp: (v, a, b) => Math.max(a, Math.min(b, v)), smoothstep: (x, a, b) => { const t = Math.max(0, Math.min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t); } };
const og = (yaw, pitch) => new V3(-Math.sin(yaw) * Math.cos(pitch), Math.sin(pitch), -Math.cos(yaw) * Math.cos(pitch));

const G = {};
const KEYS = new Set();
const H = (...codes) => codes.some(c => KEYS.has(c));
G.H = H; G.gE = V3; G.QD = QD; G.Og = Og; G.XA = XA; G.og = og;
G.QE = new V3(0, 1, 0); G.C0 = new V3(0, -1, 0);
G.T = new V3(0, 0, 0); G.k = new V3(0, 0, 0);
G.b = true; G.V = 0; G.BA = 0.02; G.sA = 0; G.p = false;
G.m = 27; G.J = "play"; G.ZA = { dead: false, incidents: { area: (...a) => G.areas.push(a) } };
G.LA = { damage: 1 };
G.WB = new V3(0, 0, 1); G.dB = new V3(1, 0, 0);
G.M = { ground: () => 0 }; G.M.ground.isWater = () => false;
G.uQ = () => new V3(G.T.x, G.T.y + 1.5, G.T.z);
G.Cf = 500;
G.FA = { hover: () => false }; G.KA = { reject: () => false };
G.areas = []; G.hits = [];
G.s = { hit: (...a) => G.hits.push(a) };
G.sounds = [];
G.e = { combat: t => G.sounds.push("combat:" + t), impact: t => G.sounds.push("impact"), click: () => G.sounds.push("click") };
G.fx = [];
G.i = { scuff: (...a) => G.fx.push("scuff"), wave: (...a) => G.fx.push("wave"), flash: () => {}, wash: () => {} };
G.toasts = [];
G.gQ = (t, d) => G.toasts.push(t);
G.HA = {}; G.XI = {};
G.MB = 0; G.S = 0; G.x = 0; G.JA = 0; G.RA = 0; G.OA = 0; G.aA = 0; G.mQ = 0; G.AQ = 2; G.rQ = 0; G.sB = 2; G.VA = 0; G.IB = 0; G.GA = 0; G.uA = 0; G.gA = 0; G.PA = false; G.Xg = 0; G.hg = 0; G.KB = false; G.CB = 0; G.O = 0; G.Y = 0; G._ = 0; G.tA = 0;

let rayQueue = [];
G.Eg = (origin, dir, dist, radius) => {
  // peek semantics: a queued hit beyond this probe's max distance is a miss
  // for THIS probe but stays queued (real engine: each ray is independent)
  if (rayQueue.length) {
    const r = rayQueue[0];
    if (r === null) { rayQueue.shift(); return null; }
    if (r.at != null && r.at > dist) return null;
    rayQueue.shift();
    const point = origin.clone().addScaledVector(dir, r.at != null ? r.at : dist);
    return { point, normal: r.normal.clone(), distance: r.at != null ? r.at : dist, building: r.building };
  }
  return null;
};
const ray = (...rs) => { rayQueue = rs; };

/* ---------------- load controller v5 ---------------- */
const ctlSrc = fs.readFileSync("/home/z/my-project/AegisGame/scripts/spider_controller_v5.js", "utf8");
const bridgeScalars = ["T", "k", "b", "V", "BA", "x", "sA", "p", "m", "J", "mQ", "MB", "S", "JA", "RA",
  "OA", "aA", "AQ", "rQ", "sB", "VA", "IB", "GA", "uA", "gA", "PA", "Xg", "hg", "KB", "CB", "O", "Y", "_", "tA"];
const bridgeObjs = { gE: V3, QD, Og, XA, og, H, QE: G.QE, C0: G.C0, WB: G.WB, dB: G.dB, M: G.M,
  uQ: G.uQ, Eg: G.Eg, s: G.s, e: G.e, i: G.i, gQ: G.gQ, ZA: G.ZA, LA: G.LA, HA: G.HA, XI: G.XI,
  Cf: 500, FA: G.FA, KA: G.KA };
for (const nm of bridgeScalars) {
  Object.defineProperty(globalThis, nm, { get() { return G[nm]; }, set(v) { G[nm] = v; }, configurable: true });
}
for (const [nm, val] of Object.entries(bridgeObjs)) globalThis[nm] = val;
const exposed = ["SP", "__spActive", "__spCy", "__spCp", "__spLookMark", "__spCamYaw", "__spCamPitch", "__spCamSide",
  "__spOv", "__spDetach", "__spZipCancel", "__spZipCast", "__spWebShot", "__spComboHit", "__spFinisher", "__spFinPulse",
  "__spUltimate", "__spUltPulse", "__spDodge", "__spCounter", "__spWallOff", "__spWallBasis", "__spWallJump",
  "__spCatapult", "__spVault", "__spKey", "__spKeyUp", "__spMouse", "__spStance", "__spState", "__spCamFov", "__spCamBoom", "__spStep"];
const wrapped = ctlSrc + "\nmodule.exports = {" + exposed.join(",") + "};";
const m = new module.constructor("controller");
m._compile(wrapped, "controller.js");
const C = m.exports;

/* ---------------- module v5: animMachine + tsFor + CL ---------------------- */
const modSrc = fs.readFileSync("/home/z/my-project/AegisGame/scripts/spider_module_v5.js", "utf8");
const AM = (() => {
  const s = modSrc;
  const a0 = s.indexOf("function animMachine(U){");
  const a2 = s.indexOf("let y2=!1;");
  const code = s.slice(a0, a2) + "\nmodule.exports={animMachine,tsFor};";
  const mm = new module.constructor("am");
  mm._compile("const XA={clamp:(v,a,b)=>Math.max(a,Math.min(b,v))};\n" + code, "am.js");
  return mm.exports;
})();
// CL map straight from the module source
const CL = (() => {
  const a0 = modSrc.indexOf("var CL={");
  const a1 = modSrc.indexOf("};", a0);
  const map = {};
  const re = /(\w+):"([^"]+)"/g; let mm2;
  const block = modSrc.slice(a0, a1);
  while ((mm2 = re.exec(block))) map[mm2[1]] = mm2[2];
  return map;
})();

/* ---------------- helpers ---------------- */
let pass = 0, fail = 0;
function check(name, cond, extra) {
  if (cond) { pass++; console.log("  ok  " + name); }
  else { fail++; console.log("  FAIL " + name + (extra != null ? "  -> " + JSON.stringify(extra) : "")); }
}
const wrap = a => Math.atan2(Math.sin(a), Math.cos(a));
function resetState() {
  C.SP.mode = "ground"; C.SP.myaw = null; C.SP.cy = null; C.SP.cp = null; C.SP.idleT = 9; C.SP.lean = 0;
  C.SP.sw.attached = false; C.SP.sw.cool = 0; C.SP.zip.on = false; C.SP.zip.cool = 0;
  C.SP.lmb = false; C.SP.attackT = 0; C.SP.combo = 0; C.SP.comboT = 9; C.SP.shotCool = 0; C.SP.shootT = 0;
  C.SP.finT = 0; C.SP.finCool = 0; C.SP.ultT = 0; C.SP.ultCool = 0; C.SP.ultHits = [0, 0, 0];
  C.SP.dodgeT = 0; C.SP.ctrT = 0; C.SP.ctrCool = 0; C.SP.vaultCool = 0; C.SP.spDn = 0;
  C.SP.ov = null; C.SP.ovT = 0; C.SP.ovCool = 0; C.SP.shotEvt = []; C.SP.chainB = 0; C.SP.webCastT = 0;
  C.SP.sw.first = true; C.SP.sw.groundAlt = false;
  Object.assign(C.SP.wall, { on: false, mode: "crawl", runDir: 1, t: 0, cool: 0, charge: 0, mvT: 0, mantleT: 0 });
  C.SP.wall.n.set(0, 0, 0);
  KEYS.clear(); G.b = true; G.V = 0; G.BA = 0.02; G.T.set(0, 0, 0); G.k.set(0, 0, 0);
  G.sA = 0; G.areas.length = 0; G.hits.length = 0; G.sounds.length = 0; G.fx.length = 0; G.toasts.length = 0;
  rayQueue = [];
}
const step = (dt = 1 / 60) => C.__spStep(dt);
// attach for physics tests: anchor 20m along the steep-up probe
function attachSwing(entrySpeed) {
  resetState();
  G.b = false;                        // airborne
  G.k.set(entrySpeed, 0, 0);          // horizontal entry
  C.SP.lmb = true; C.SP.webCastT = 0; C.SP.sw.cool = 0;
  ray({ at: 20, normal: new V3(0, -1, 0) });
  step();                             // cast attaches here
  C.SP.lmb = false;
  return C.SP.sw.attached;
}

/* ================= TESTS ================= */
console.log("== v5 swing: conservative pendulum (the 'bad swinging' fix) ==");
{
  check("cast attaches with a 20 m steep anchor", attachSwing(15), C.SP.sw.attached);
  check("rope ~= 20", Math.abs(C.SP.sw.rope - 20) < 0.5, C.SP.sw.rope);
  // high pendulum: anchor 62 m up, player released 20 m above the arc bottom
  C.SP.sw.anchor.set(0, 62, 0);
  C.SP.sw.rope = 32;
  G.T.set(0, 50, 0);
  G.k.set(5, 0, 0);
  let maxSpeed = 0, maxR = 0;
  for (let i = 0; i < 600; i++) {
    step();
    maxSpeed = Math.max(maxSpeed, G.k.length());
    if (C.SP.sw.attached) {
      const r = G.T.clone().addScaledVector(G.QE, 1.05).sub(C.SP.sw.anchor).length();
      maxR = Math.max(maxR, r);
    } else break;
  }
  check("max speed stays under the 39 cap without touching it (no pump)", maxSpeed < 36, +maxSpeed.toFixed(2));
  check("gravity-powered arc reaches real speed (>=26 at the bottom)", maxSpeed >= 26, +maxSpeed.toFixed(2));
  check("rope constraint held (r <= rope + .5)", maxR <= C.SP.sw.rope + .5, +maxR.toFixed(2) + " vs rope " + C.SP.sw.rope);
}
{
  // forced overspeed gets clamped to 39
  check("attach for cap test", attachSwing(15), true);
  G.k.set(50, 0, 0);
  step();
  check("speed cap 39", G.k.length() <= 39.01, +G.k.length().toFixed(2));
}
console.log("== v5 swing: release phase boost ==");
{
  check("attach for release test", attachSwing(15), true);
  // hang directly below the anchor moving forward: bottom half of arc
  C.SP.sw.anchor.set(0, 21, 0);
  G.T.set(0, 0, 0); G.k.set(25, 0, 0);
  const before = G.k.length();
  C.__spDetach(true);
  check("release in bottom half boosts speed >= +8%", G.k.length() >= before * 1.08, (+G.k.length().toFixed(2)) + " vs " + before);
  check("release adds upward pop", G.k.y >= 3, +G.k.y.toFixed(2));
}

console.log("== v5 swing: cast kinds & fail ==");
{
  // empty cast (anchor too low) -> swFail overlay, no attach
  resetState(); G.b = false; C.SP.lmb = true;
  ray({ at: 5, normal: new V3(0, -1, 0) });   // 5m up probe1 (~4.9 gain < 8)
  step(); step();
  check("low anchor rejected", !C.SP.sw.attached, C.SP.sw.attached);
  check("swFail overlay on empty cast", C.SP.ov === "swFail", C.SP.ov);
  C.SP.lmb = false;
  // air casts cycle rh1..rh4
  const kinds = [];
  C.SP.sw.rhN = 0;
  for (let n = 0; n < 5; n++) {
    resetState(); G.b = false; G.k.set(12, 0, 0);
    C.SP.lmb = true; C.SP.sw.first = false; C.SP.sw.cool = 0; C.SP.webCastT = 0;
    ray({ at: 20, normal: new V3(0, -1, 0) });
    step();
    kinds.push(C.SP.sw.kind);
    C.SP.lmb = false;
    C.__spDetach(false);
  }
  check("rh kinds cycle 1..4 then repeat", kinds.join(",") === "rh1,rh2,rh3,rh4,rh1", kinds.join(","));
}

console.log("== v5 swing: rope control + descend ==");
{
  check("attach for rope test", attachSwing(15), true);
  const rope0 = C.SP.sw.rope;
  KEYS.add("KeyW");
  for (let i = 0; i < 30; i++) step();
  KEYS.delete("KeyW");
  check("W reels the rope in", C.SP.sw.rope < rope0 - 1, C.SP.sw.rope.toFixed(1) + " vs " + rope0);
  KEYS.add("KeyS");
  const rope1 = C.SP.sw.rope;
  for (let i = 0; i < 20; i++) step();
  check("S pays the rope out", C.SP.sw.rope > rope1 + 1, C.SP.sw.rope.toFixed(1));
  check("S sets swDown (move-down state)", C.SP.swDown === true);
  KEYS.delete("KeyS");
}

console.log("== v5 animMachine: swing states ==");
{
  const U = (o) => Object.assign({ mode: "swing", speed: 12, vy: 0, sw: { t: 1, quitT: 0, attached: true, kind: "basic" }, grounded: false }, o);
  check("start kinds map to variant clips", AM.animMachine(U({ sw: { t: .1, quitT: 0, kind: "rh2" } })) === "swRh2");
  check("both-hands start", AM.animMachine(U({ sw: { t: .1, quitT: 0, kind: "both" } })) === "swBoth");
  check("ground-up start", AM.animMachine(U({ sw: { t: .1, quitT: 0, kind: "groundUp" } })) === "swStartGUp");
  check("low speed -> hang loop", AM.animMachine(U({ speed: 4 })) === "swIdle");
  check("rising -> swUp", AM.animMachine(U({ vy: 4 })) === "swUp");
  check("falling fast -> swDown", AM.animMachine(U({ vy: -12 })) === "swDown");
  check("fast forward -> swHead", AM.animMachine(U({ speed: 30, vy: -1 })) === "swHead");
  check("S held -> swMoveDown", AM.animMachine(U({ swDown: true })) === "swMoveDown");
  check("quit window -> swEnd", AM.animMachine(U({ sw: { t: 1, quitT: .2, attached: false, kind: "basic" } })) === "swEnd");
}

console.log("== v5 animMachine: landings & jumps ==");
{
  const A = (o) => Object.assign({ mode: "ground", grounded: true, groundedT: .1, landVy: 0, jumpT: 9, moveT: 9, stoppedT: 9, speed: 0, speedPrev: 0, airT: 0, vy: 0, attackT: 0, comboT: 9, combo: 0, chainB: 0, diveLand: false, sw: {}, zip: {}, wall: null }, o);
  check("light landing -> landS", AM.animMachine(A({ landVy: -12 })) === "landS");
  check("heavy landing -> landB", AM.animMachine(A({ landVy: -20 })) === "landB");
  check("crash landing -> roll", AM.animMachine(A({ landVy: -30 })) === "roll");
  check("dive straight landing -> diveStraight", AM.animMachine(A({ landVy: -20, diveLand: true })) === "diveStraight");
  check("sprint jump -> jumpDeep", AM.animMachine(A({ jumpT: .1, speedPrev: 14 })) === "jumpDeep");
  const Uair = Object.assign(A({ grounded: false, airT: .1, landVy: 0, vy: -2, speedPrev: 9 }), { mode: "air" });
  check("air takeoff -> jump", AM.animMachine(Uair) === "jump");
}

console.log("== v5 animMachine: combat sequences ==");
{
  const F = (o) => Object.assign({ mode: "ground", grounded: true, attackT: .4, combo: 1, comboT: .1, chainB: 0, finT: 0, ultT: 0, ctrT: 0, dodge: { t: 0 }, shootT: 0, sw: {}, zip: {}, wall: null, speed: 0, vy: 0, airT: 9, groundedT: 9, landVy: 0, jumpT: 9, moveT: 9, stoppedT: 9, speedPrev: 0 }, o);
  check("chain A hit 1", AM.animMachine(F({ combo: 1 })) === "c1");
  check("chain A hit 7", AM.animMachine(F({ combo: 7 })) === "c7");
  check("chain B hit 1 (dodge->F)", AM.animMachine(F({ combo: 1, chainB: 1 })) === "b11");
  check("chain B hit 2 = transition clip", AM.animMachine(F({ combo: 2, chainB: 1 })) === "b1t2");
  check("chain B chain2 hit 2", AM.animMachine(F({ combo: 2, chainB: 2 })) === "b2t2");
  check("chain B chain3 hit 3", AM.animMachine(F({ combo: 3, chainB: 3 })) === "b33b");
  check("finisher part 1", AM.animMachine(F({ attackT: 0, finT: 2.8 })) === "fin1");
  check("finisher transition", AM.animMachine(F({ attackT: 0, finT: 1.8 })) === "fin1t2");
  check("finisher part 3", AM.animMachine(F({ attackT: 0, finT: .5 })) === "fin3");
  check("ult pre window", AM.animMachine(F({ attackT: 0, finT: 0, ultT: 3.7 })) === "ultPre");
  check("ult main", AM.animMachine(F({ attackT: 0, finT: 0, ultT: 2.5 })) === "ult");
  check("combat stance after chain", AM.animMachine(F({ attackT: 0, comboT: .8, moveT: 9, stoppedT: 9, speed: 0, speedPrev: 0, jumpT: 9, groundedT: 9, landVy: 0 })) === "gFIdle");
  check("counter front", AM.animMachine(F({ attackT: 0, comboT: 9, ctrT: .8, ctrDir: "F" })) === "ctrF");
}

console.log("== v5 bank integrity: every emittable state has a clip ==");
{
  // sweep the animMachine with a wide state grid and require CL coverage
  const states = new Set();
  const modes = ["swing", "zip", "ground", "air", "wall"];
  for (const mode of modes) {
    for (const speed of [0, 4, 10, 20, 30]) {
      for (const vy of [-14, -6, 0, 4]) {
        for (const combo of [0, 1, 3, 5, 7]) {
          for (const chainB of [0, 1, 2, 3]) {
            for (const finT of [0, 2.8, 1.8, .5]) {
              for (const ultT of [0, 3.7, 2.5]) {
                for (const kind of ["first", "basic", "ground", "groundUp", "left", "right", "both", "rh1", "rh2", "rh3", "rh4"]) {
                  const U = {
                    mode, speed, vy, combo, chainB, finT, ultT,
                    attackT: finT || ultT ? 0 : .4,
                    grounded: mode === "ground", groundedT: mode === "ground" ? .5 : 9,
                    landVy: mode === "ground" ? -12 : 0,
                    jumpT: 9, moveT: mode === "ground" ? 9 : .1, stoppedT: 9, speedPrev: 8,
                    airT: mode === "air" ? .5 : 9, dive: false, diveLand: false, swDown: false,
                    shootT: 0, ctrT: 0, dodge: { t: 0 },
                    sw: { t: .5, quitT: 0, attached: mode === "swing", kind },
                    zip: { t: 1, endT: 0, on: mode === "zip", kind: "short" },
                    wall: mode === "wall" ? { on: true, mode: "crawl", charge: 0, mvT: 0, mantleT: 0 } : null,
                  };
                  const st = AM.animMachine(U);
                  if (st) states.add(st);
                }
              }
            }
          }
        }
      }
    }
  }
  const missing = [...states].filter(s => !(s in CL));
  check("animMachine emitted " + states.size + " distinct states, all mapped", missing.length === 0, missing);
  check("bank holds >=140 mapped states", Object.keys(CL).length >= 140, Object.keys(CL).length);
  // duplicate clip names in CL would waste bank slots
  const seen = new Set(), dups = [];
  for (const [k, v] of Object.entries(CL)) { if (seen.has(v)) dups.push(k + "->" + v); seen.add(v); }
  check("no duplicate clip assignments", dups.length === 0, dups);
}

console.log("== v5 controller: dodge sets chainB ==");
{
  resetState();
  C.__spDodge();
  check("dodge arms the b-chain", C.SP.chainB === 1, C.SP.chainB);
  C.__spDodge(); C.__spDodge();
  check("chainB cycles 1..3", C.SP.chainB === 3, C.SP.chainB);
}

console.log("== v5 controller: b-chain damage + timings ==");
{
  resetState();
  G.b = true;
  C.__spDodge();
  for (let i = 0; i < 40 && C.SP.dodgeT > 0; i++) step(); // let the dodge end
  C.__spKey({ preventDefault() {}, repeat: false }, "KeyF");
  check("b-chain hit 1 damage 26", G.areas.length === 1 && Math.abs(G.areas[0][2] - 26) < 1e-6, G.areas[0] && G.areas[0][2]);
  check("b-chain hit 1 window .75", Math.abs(C.SP.attackT - .75) < 1e-9, C.SP.attackT);
}

console.log("\nRESULT: " + pass + " passed, " + fail + " failed");
process.exit(fail ? 1 : 0);
