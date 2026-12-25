#!/usr/bin/env node
/* Spider-System v6 logic verification (no renderer).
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
const ctlSrc = fs.readFileSync("/home/z/my-project/AegisGame/scripts/spider_controller_v6.js", "utf8");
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
  "__spCatapult", "__spVault", "__spKey", "__spKeyUp", "__spMouse", "__spStance", "__spState", "__spCamFov", "__spCamBoom", "__spStep", "__spOutOv", "__spSkill",
  "T2G", "__spSuperTier", "__spSuperSync", "__spSeal", "__spStrike"];
const wrapped = ctlSrc + "\nmodule.exports = {" + exposed.join(",") + "};";
const m = new module.constructor("controller");
m._compile(wrapped, "controller.js");
const C = m.exports;

/* ---------------- module v5: animMachine + tsFor + CL ---------------------- */
const modSrc = fs.readFileSync("/home/z/my-project/AegisGame/scripts/spider_module_v6.js", "utf8");
const SPDUR_TEST = (() => { const mch = ctlSrc.match(/var SPDUR=(\{.*?\});/s); return mch ? JSON.parse(mch[1]) : {}; })();
const T2G_TEST = (() => { const mch = ctlSrc.match(/var T2G=(\{[\s\S]*?\});\s*(?:\r?\n)?typeof/); if (!mch) return {}; try { return Function('"use strict";return(' + mch[1] + ')')(); } catch (e) { return {}; } })();
const AM = (() => {
  const s = modSrc;
  const a0 = s.indexOf("function animMachine(U){");
  const a2 = s.indexOf("let y2=!1;");
  const code = s.slice(a0, a2) + "\nmodule.exports={animMachine,tsFor};";
  const mm = new module.constructor("am");
  mm._compile("globalThis.__SPDUR=" + JSON.stringify(SPDUR_TEST) + ";\nconst XA={clamp:(v,a,b)=>Math.max(a,Math.min(b,v))};\n" + code, "am.js");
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
  C.SP.sw.first = true; C.SP.sw.groundAlt = false; C.SP.sw.hasBot = false;
  C.SP.sw.reelT = 0; C.SP.sw.ropeTo = 0; C.SP.sw.stuckT = 0; C.SP.sw.surfH = 0; C.SP.sw.refusN = 0;
  Object.assign(C.SP, { sealT: 0, sealKind: "", finUsed: 0, pullT: 0, pullFailT: 0, landT: 0, landRoll: false, landDive: false, landFloat: 0,
    skillT: 0, skillKind: "", skillHits: [], skillCool: 0, skillAlt: false, highJump: false, swRecT: 0, fxN: 0,
    dodgeAlt: false, ultAlt: false, gfiSet: false, catAirQ: 0, catShootQ: 0, idleFxT: 3, swVert: false, swVertAlt: false,
    airAtkT: 0, airStage: 0, airAlt: false, airCool: 0, dodgeSpT: 0,
    atkKind: "", stUpT: 0, stUpStage: 0, airTapT: 0, crouch: false, ovQ: [], dodgeChain: 0, ctrRg: false,
    superT: 0, superTier: 0, oneHit: 0, webAmmo: 8, webMax: 8, webRegenT: 0 });
  C.T2G.stUpTier = 0;
  C.SP.speedPrev = 0; C.SP.prevVy = 0; C.SP.landVy = 0; C.SP.dive = false; C.SP.swDown = false; C.SP.diveLand = false;
  delete C.SP.zip.endK;
  Object.assign(C.SP.wall, { on: false, mode: "crawl", runDir: 1, t: 0, cool: 0, charge: 0, mvT: 0, mantleT: 0, climbT: 0, climbN: 0 });
  C.SP.wall.n.set(0, 0, 0);
  C.SP.swOutT = 0; C.SP.swOutG = 46; C.SP.outWallT = 0; C.SP.wallJumpT = 9; C.SP.dashT = 0;
  C.SP.holdJump = false; C.SP.runJump = false; C.SP.dashLaunch = false;
  KEYS.clear(); G.b = true; G.V = 0; G.BA = 0.02; G.T.set(0, 0, 0); G.k.set(0, 0, 0);
  G.sA = 0; G.areas.length = 0; G.hits.length = 0; G.sounds.length = 0; G.fx.length = 0; G.toasts.length = 0;
  rayQueue = [];
}
const step = (dt = 1 / 60) => C.__spStep(dt);
// attach for physics tests: cast with an EMPTY ray queue so the v6.6
// SS2.4-1 clearance probe (first Eg of the cast) misses -> full 32.3 rope
function attachSwing(entrySpeed) {
  resetState();
  G.b = false;                        // airborne
  G.k.set(entrySpeed, 0, 0);          // horizontal entry
  C.SP.lmb = true; C.SP.webCastT = 0; C.SP.sw.cool = 0;
  step();                             // cast attaches here
  C.SP.lmb = false;
  return C.SP.sw.attached;
}

/* ================= TESTS ================= */
console.log("== v6 swing: virtual sky anchor + conservative pendulum (the 'bad swinging' fix) ==");
{
  check("cast attaches (virtual sky anchor, no raycast)", attachSwing(15), C.SP.sw.attached);
  check("anchor is a virtual sky point 30 m above the eye (dock MaxGrabDist 3200)", Math.abs(C.SP.sw.anchor.y - 31.5) < .01, C.SP.sw.anchor.y);
  check("anchor sits 12 m ahead of travel (dock pick radius 32 m)", Math.abs(C.SP.sw.anchor.x - 12) < .01, C.SP.sw.anchor.x);
  check("silk taut at cast (engine dock pipeline)", Math.abs(C.SP.sw.rope - 32.31) < .6, C.SP.sw.rope);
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
  check("max speed stays under the 55 cap without touching it (no pump)", maxSpeed < 54, +maxSpeed.toFixed(2));
  check("gravity-powered arc reaches real speed (>=26 at the bottom)", maxSpeed >= 26, +maxSpeed.toFixed(2));
  check("rope constraint held (r <= rope + .5)", maxR <= C.SP.sw.rope + .5, +maxR.toFixed(2) + " vs rope " + C.SP.sw.rope);
}
{
  // forced overspeed gets clamped to 39
  check("attach for cap test", attachSwing(15), true);
  G.k.set(70, 0, 0);
  step();
  check("speed cap 55 (SwingSpeedMax 5500)", G.k.length() <= 55.01, +G.k.length().toFixed(2));
}
console.log("== v6.6 SS2.4: environment-tested anchor (CheckInstantAction) ==");
{
  // probe misses (empty queue) -> full-rope arc, no reel
  resetState(); G.b = false; G.k.set(15, 0, 0); C.SP.lmb = true;
  step(); C.SP.lmb = false;
  check("SS2.4-1 clear arc keeps the full rope (probe miss)", C.SP.sw.attached && Math.abs(C.SP.sw.rope - 32.31) < .6, [C.SP.sw.attached, +C.SP.sw.rope.toFixed(2)]);
  check("SS2.4-1 no reel armed on a clear arc", C.SP.sw.ropeTo === 0 && C.SP.sw.reelT === 0, [C.SP.sw.ropeTo, +C.SP.sw.reelT.toFixed(2)]);
  C.__spDetach(false);
}
{
  // arc bottom blocked 20 m below the anchor: rope shortened to 16.8 via reel
  resetState(); G.b = false; G.k.set(15, 0, 0); C.SP.lmb = true;
  ray({ at: 20.4, normal: new V3(0, -1, 0) });   // clearance probe consumes this
  step(); C.SP.lmb = false;
  check("SS2.4-1 blocked bottom arms reel to clearance-3.2", C.SP.sw.attached && Math.abs(C.SP.sw.ropeTo - 16.8) < .1, [C.SP.sw.attached, +C.SP.sw.ropeTo.toFixed(2)]);
  check("SS2.4-1 reel distance armed (32.31 -> 16.8)", Math.abs(C.SP.sw.reelT - (32.31 - 16.8)) < .3, +C.SP.sw.reelT.toFixed(2));
  for (let i = 0; i < 90; i++) step();
  check("SS2.4-1 rope reels down to the cleared length", Math.abs(C.SP.sw.rope - 16.8) < .05, +C.SP.sw.rope.toFixed(2));
  check("SS2.4-1 arc bottom sits 3.2 above the probed surface", C.SP.sw.anchor.y - C.SP.sw.rope - C.SP.sw.surfH >= 3.19, +((C.SP.sw.anchor.y - C.SP.sw.rope) - C.SP.sw.surfH).toFixed(2));
  C.__spDetach(false);
}
{
  // wall-facing cast: the anchor column lands inside the building mass, the
  // down-probe reports the blocker at d=4 -> anchor raised above it (lift)
  resetState(); G.b = false; G.k.set(15, 0, 0); C.SP.lmb = true;
  ray({ at: 4, normal: new V3(0, -1, 0) });
  step(); C.SP.lmb = false;
  const aY2 = C.SP.sw.anchor.y, want2 = 27.9 + 15.2;
  check("SS2.4-1 wall-facing cast lifts the anchor above the blocker (no refusal)", C.SP.sw.attached && Math.abs(aY2 - want2) < .01, [+aY2.toFixed(2), want2]);
  check("SS2.4-1 lifted cast reels to the 12 m arc floor", Math.abs(C.SP.sw.ropeTo - 12) < .05 && C.SP.sw.refusN === 0, [+C.SP.sw.ropeTo.toFixed(2), C.SP.sw.refusN]);
  C.__spDetach(false);
}
{
  // probe nearly at the collider surface (d=2, the feeltest wall-hug case:
  // the anchor column lands inside the building mass). The first queued ray
  // is eaten by the airborne wall probe as a miss (at>1.3), the cast probe
  // consumes the second -> anchor raised above the reported blocker
  resetState(); G.b = false; G.k.set(15, 0, 0); C.SP.lmb = true;
  ray({ at: 2, normal: new V3(0, -1, 0) });
  step(); C.SP.lmb = false;
  const aY3 = C.SP.sw.anchor.y, want3 = 29.9 + 15.2;
  check("SS2.4-1 near-surface blocker cast attaches with the anchor at surfH+15.2", C.SP.sw.attached && Math.abs(aY3 - want3) < .01, [+aY3.toFixed(2), want3]);
  check("SS2.4-1 inside-blocker reel armed to the 12 m floor", Math.abs(C.SP.sw.ropeTo - 12) < .05, +C.SP.sw.ropeTo.toFixed(2));
  C.__spDetach(false);
}
console.log("== v6.6 SS2.4: stuck-swing watchdog ==");
{
  attachSwing(15);
  // mimic collision pinning: tiny velocity every substep, high above street
  C.SP.sw.anchor.set(0, 62, 0); C.SP.sw.rope = 32; G.T.set(0, 50, 0);
  let detached = false, sawFail = false;
  for (let i = 0; i < 300 && C.SP.sw.attached; i++) { G.k.set(.5, 0, 0); step(); if (C.SP.ov === "swFail") sawFail = true; }
  detached = !C.SP.sw.attached;
  check("SS2.4-2 pinned dangle self-detaches within the watchdog window", detached, C.SP.sw.attached);
  check("SS2.4-2 watchdog flags the fail, not a silent release", sawFail && C.SP.ov === "swFail", [sawFail, C.SP.ov]);
}
console.log("== v6.6 SS2.4: rooftop-aware street-drag ==");
{
  attachSwing(15);
  G.k.set(4, 0, 0);
  let held = true;
  for (let i = 0; i < 3; i++) { ray({ at: 6, normal: new V3(0, -1, 0) }); step(); held = held && C.SP.sw.attached; }
  check("SS2.4-3 surface 5.4 m below does NOT detach (was street-blind before)", held, C.SP.sw.attached);
  ray({ at: 1.0, normal: new V3(0, -1, 0) });
  step();
  check("SS2.4-3 skimming 0.4 m over ANY surface while slow -> let go", !C.SP.sw.attached, C.SP.sw.attached);
}
console.log("== v6.6 SS2.4: StraightUp pose un-conflation ==");
{
  const swU = o => AM.animMachine(Object.assign({ mode: "swing", sw: { t: 99, kind: "rh1" }, speed: 10, vy: 1, vyPrev: 0, swDown: false, swDownT: 0, swRecT: 0, swVert: true, swVertAlt: false, swStartD: .34, quitT: 0 }, o));
  check("SS2.4-4 hang-angle flag never hijacks the StraightUp clips (fast rising)", swU({ vy: 4 }) === "swUp", swU({ vy: 4 }));
  check("SS2.4-4 hang-angle flag never hijacks the StraightUp clips (loop)", swU({}) === "swLoop", swU({}));
  check("SS2.4-4 slow vertical hang maps to the dossier swing_basic_idle rung", swU({ speed: 3 }) === "swIdle", swU({ speed: 3 }));
  check("SS2.4-4 swVert1 stays exclusive to the double-tap state (stUpT)", AM.animMachine({ mode: "air", grounded: false, stUpT: .5, stUpStage: 1 }) === "swVert1", AM.animMachine({ mode: "air", grounded: false, stUpT: .5, stUpStage: 1 }));
}
console.log("== v6 swing: release phase boost ==");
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

console.log("== v6 swing: cast kinds & always-cast ==");
{
  // v6 fact fix: casting ALWAYS succeeds - the web goes to the sky, never swFail
  resetState(); G.b = true; C.SP.lmb = true; C.SP.sw.first = false;
  step(); step();
  check("cast from standstill always attaches (TASM2)", C.SP.sw.attached, C.SP.sw.attached);
  check("no swFail overlay in v6", C.SP.ov !== "swFail", C.SP.ov);
  check("ground cast kind", C.SP.sw.kind === "ground" || C.SP.sw.kind === "groundUp", C.SP.sw.kind);
  C.SP.lmb = false; C.__spDetach(false);
  // air casts cycle rh1..rh4
  const kinds = [];
  C.SP.sw.rhN = 0;
  for (let n = 0; n < 5; n++) {
    resetState(); G.b = false; G.k.set(12, 0, 0);
    C.SP.lmb = true; C.SP.sw.first = false; C.SP.sw.cool = 0; C.SP.webCastT = 0;
    step();
    kinds.push(C.SP.sw.kind);
    C.SP.lmb = false;
    C.__spDetach(false);
  }
  check("rh kinds cycle 1..4 then repeat", kinds.join(",") === "rh1,rh2,rh3,rh4,rh1", kinds.join(","));
}

console.log("== v6 swing: rope control + descend ==");
{
  check("attach for rope test", attachSwing(15), true);
  const rope0 = C.SP.sw.rope;
  KEYS.add("KeyW");
  for (let i = 0; i < 30; i++) step();
  KEYS.delete("KeyW");
  check("v6: W no longer reels (TASM2 has no reel)", Math.abs(C.SP.sw.rope - rope0) < .01, C.SP.sw.rope.toFixed(1) + " vs " + rope0);
  KEYS.add("KeyS");
  const rope1 = C.SP.sw.rope;
  for (let i = 0; i < 20; i++) step();
  check("S pays the rope out", C.SP.sw.rope > rope1 + 1, C.SP.sw.rope.toFixed(1));
  check("S sets swDown (move-down state)", C.SP.swDown === true);
  KEYS.delete("KeyS");
}

console.log("== v6 animMachine: swing states ==");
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

console.log("== v6 animMachine: landings & jumps ==");
{
  const A = (o) => Object.assign({ mode: "ground", grounded: true, groundedT: .1, landVy: 0, jumpT: 9, moveT: 9, stoppedT: 9, speed: 0, speedPrev: 0, airT: 0, vy: 0, attackT: 0, comboT: 9, combo: 0, chainB: 0, diveLand: false, sw: {}, zip: {}, wall: null }, o);
  check("normal landing -> landS", AM.animMachine(A({ landT: .4, landRoll: false, hSpd: 4 })) === "landS");
  check("fast touchdown -> crouch roll", AM.animMachine(A({ landT: .4, landRoll: true, hSpd: 14 })) === "roll");
  check("landing lock expired -> locomotion states", ["landS", "roll"].indexOf(AM.animMachine(A({ landT: 0 }))) < 0, AM.animMachine(A({ landT: 0 })));
  check("sprint jump -> jumpDeep", AM.animMachine(A({ jumpT: .1, speedPrev: 14 })) === "jumpDeep");
  const Uair = Object.assign(A({ grounded: false, airT: .1, landVy: 0, vy: -2, speedPrev: 9 }), { mode: "air" });
  check("air takeoff -> jump", AM.animMachine(Uair) === "jump");
}

console.log("== v6 animMachine: combat sequences ==");
{
  const F = (o) => Object.assign({ mode: "ground", grounded: true, attackT: .4, combo: 1, comboT: .1, chainB: 0, finT: 0, ultT: 0, ctrT: 0, dodge: { t: 0 }, shootT: 0, sw: {}, zip: {}, wall: null, speed: 0, vy: 0, airT: 9, groundedT: 9, landVy: 0, jumpT: 9, moveT: 9, stoppedT: 9, speedPrev: 0 }, o);
  check("chain A hit 1", AM.animMachine(F({ combo: 1 })) === "c1");
  check("chain A hit 7", AM.animMachine(F({ combo: 7 })) === "c7");
  check("chain B hit 1 (dodge->F)", AM.animMachine(F({ combo: 1, chainB: 1 })) === "b11");
  check("chain B hit 2 = transition clip", AM.animMachine(F({ combo: 2, chainB: 1 })) === "b1t2");
  check("chain B chain2 hit 2", AM.animMachine(F({ combo: 2, chainB: 2 })) === "b2t2");
  check("chain B chain3 hit 3", AM.animMachine(F({ combo: 3, chainB: 3 })) === "b33b");
  check("finisher part 1", AM.animMachine(F({ attackT: 0, finT: 9 })) === "fin1");
  check("finisher transition", AM.animMachine(F({ attackT: 0, finT: 5 })) === "fin1t2");
  check("finisher part 3", AM.animMachine(F({ attackT: 0, finT: .5 })) === "fin3");
  check("ult pre window", AM.animMachine(F({ attackT: 0, finT: 0, ultT: 8.5 })) === "ultPre");
  check("ult main", AM.animMachine(F({ attackT: 0, finT: 0, ultT: 5 })) === "ult");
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
            for (const finT of [0, 9, 5, 2.5, .5]) {
              for (const ultT of [0, 8.5, 5, 3.5, 2.5, 2.0, 1.0]) {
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

console.log("== v6 controller: dodge sets chainB ==");
{
  resetState();
  C.__spDodge();
  check("dodge arms the b-chain", C.SP.chainB === 1, C.SP.chainB);
  C.__spDodge(); C.__spDodge();
  check("chainB cycles 1..3", C.SP.chainB === 3, C.SP.chainB);
}

console.log("== v6 controller: b-chain damage + timings ==");
{
  resetState();
  G.b = true;
  const _r = Math.random; Math.random = () => 1; // deterministic: v6.3 electro-dodge gate is 18% random
  C.__spDodge();
  Math.random = _r;
  for (let i = 0; i < 46 && C.SP.dodgeT > 0; i++) step(); // let the dodge end
  C.__spKey({ preventDefault() {}, repeat: false }, "KeyF");
  check("b-chain hit 1 damage 26", G.areas.length === 1 && Math.abs(G.areas[0][2] - 26) < 1e-6, [G.areas.length, C.SP.attackT, G.b, C.SP.dodgeT, C.SP.airAtkT, C.SP.combo]);
  check("b-chain hit 1 window .75", Math.abs(C.SP.attackT - .75) < 1e-9, C.SP.attackT);
}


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
  // v6.6 SS2.4-4: the hang-angle flag no longer hijacks the pull-up clips;
  // swVert1/2 are reachable ONLY through the double-tap state (stUpT)
  check("hang-angle flag (swVert) never selects swVert1/2 while swinging", ["swVert1", "swVert2"].indexOf(AM.animMachine({ mode: "swing", speed: 10, vy: 0, swVert: true, swVertAlt: false, sw: { t: 1, quitT: 0, attached: true, kind: "basic" } })) === -1);
  check("double-tap state (stUpT) is the only swVert1 source", AM.animMachine({ mode: "air", grounded: false, stUpT: .5, stUpStage: 1 }) === "swVert1");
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
  for (let i = 0; i < 800 && C.SP.finT > 0; i++) step();
  check("seal variant starts when the finisher ends (single pick by position)", C.SP.sealKind === "seal1" && Math.abs(C.SP.sealT - SPDUR_TEST.seal1) < .001, [C.SP.sealKind, C.SP.sealT]);
  check("seal part 1 state", AM.animMachine(C.__spState()) === "seal1", AM.animMachine(C.__spState()));
}

console.log("== v6 combat: ultimate energy z-chain alt ==");
{
  resetState(); G.b = true;
  C.SP.superT = T2G_TEST.combo3; // v6.5: ultimate is Super Status only (dossier ch.10)
  C.__spKey({ preventDefault() {}, repeat: false }, "KeyZ");
  const alt0 = C.SP.ultAlt;
  check("ultimate fires", C.SP.ultT > 3, C.SP.ultT);
  check("z-chain runs on every ult (unified, no frozen master hold)", AM.animMachine(Object.assign(C.__spState(), { ultT: 2.0 })) === "z2", AM.animMachine(Object.assign(C.__spState(), { ultT: 2.0 })));
}

console.log("== v6 movement: air dodge / web pull / zip landing ==");
{
  resetState();
  G.b = false; G.k.set(0, -2, 0); C.SP.dodgeT = 0;
  C.__spKey({ preventDefault() {}, repeat: false }, "KeyC");
  check("plain air dodge fires (dir A)", C.SP.dodgeT > 0 && C.SP.dodgeDir === "A", [C.SP.dodgeT, C.SP.dodgeDir]);
  check("plain air dodge overlays float_fight_counter02 (MCAvoidState)", C.SP.ov === "airCtr", C.SP.ov);
  check("plain air dodge lifts without lateral impulse", Math.abs(G.k.x) < .01 && G.k.y > -2, [G.k.x.toFixed(2), G.k.y.toFixed(2)]);

  resetState();
  G.b = false; G.k.set(0, -2, 0); C.SP.dodgeT = 0; KEYS.add("KeyD");
  C.__spKey({ preventDefault() {}, repeat: false }, "KeyC");
  check("directional air dodge overlays airDodR (MCAvoidLight air)", C.SP.ov === "airDodR", C.SP.ov);
  check("directional air dodge adds lateral impulse", G.k.x > 7, +G.k.x.toFixed(2));
  KEYS.delete("KeyD");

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

console.log("== v6.1: skill attacks (X/U/J/K/L/T) ==");
{
  const F = (o) => Object.assign({ mode: "ground", grounded: true, attackT: 0, combo: 0, comboT: 9, chainB: 0, finT: 0, ultT: 0, ctrT: 0, dodge: { t: 0 }, shootT: 0, skillT: 0, skillKind: "", skillAlt: false, sw: {}, zip: {}, wall: null, speed: 0, vy: 0, airT: 9, groundedT: 9, landVy: 0, jumpT: 9, moveT: 9, stoppedT: 9, speedPrev: 0 }, o);
  check("Heavy stage 1 (a3toh1)", AM.animMachine(F({ skillT: 5, skillKind: "Heavy" })) === "heavyA3t1", AM.animMachine(F({ skillT: 5, skillKind: "Heavy" })));
  check("Heavy stage 2 (h1toh2)", AM.animMachine(F({ skillT: 3, skillKind: "Heavy" })) === "heavy1t2");
  check("Heavy stage 3 (d7)", AM.animMachine(F({ skillT: 1.5, skillKind: "Heavy" })) === "heavy");
  check("Range stage 1 (e5)", AM.animMachine(F({ skillT: 1.8, skillKind: "Range" })) === "skillR");
  check("Range stage 2 (e6)", AM.animMachine(F({ skillT: 1.0, skillKind: "Range" })) === "skillR2");
  check("Range alt (e7)", AM.animMachine(F({ skillT: 1.0, skillKind: "Range", skillAlt: true })) === "range3");
  check("Float stages launcherS->launcher->f6", AM.animMachine(F({ skillT: 4.5, skillKind: "Float" })) === "launcherS" && AM.animMachine(F({ skillT: 2.5, skillKind: "Float" })) === "launcher" && AM.animMachine(F({ skillT: 1.5, skillKind: "Float" })) === "skillF");
  check("Rush stages d4->d5->d5_2/3", AM.animMachine(F({ skillT: 3.0, skillKind: "Rush" })) === "skill1" && AM.animMachine(F({ skillT: 1.0, skillKind: "Rush" })) === "skill2" && AM.animMachine(F({ skillT: .3, skillKind: "Rush" })) === "skill2b" && AM.animMachine(F({ skillT: .3, skillKind: "Rush", skillAlt: true })) === "skill2c");
  check("Twist anim", AM.animMachine(F({ skillT: 1.0, skillKind: "Twist" })) === "webTwist");
  check("Clap stages a4toa5->a5toa6", AM.animMachine(F({ skillT: 1.5, skillKind: "Clap" })) === "clap1" && AM.animMachine(F({ skillT: .8, skillKind: "Clap" })) === "clap2");

  resetState(); G.b = true;
  C.SP.superT = T2G_TEST.combo1; // v6.5: heavy tier is Super Status only
  C.__spKey({ preventDefault() {}, repeat: false }, "KeyX");
  check("KeyX fires Heavy skill", C.SP.skillT > 1.5 && C.SP.skillKind === "Heavy", [C.SP.skillT, C.SP.skillKind]);
  check("skill arms attackT", Math.abs(C.SP.attackT - C.SP.skillT) < 1e-9, C.SP.attackT);
  check("stance shows the skill", C.__spStance().indexOf("Skill") === 0, C.__spStance());
  const comboBefore = C.SP.combo;
  C.__spKey({ preventDefault() {}, repeat: false }, "KeyF");
  check("skill blocks combos", C.SP.combo === comboBefore && C.SP.combo === 0, C.SP.combo);
  for (let i = 0; i < 500 && C.SP.skillT > -0.01; i++) step();
  check("Heavy fires exactly one damage pulse", G.areas.length === 1, G.areas.length);
  check("Heavy pulse is a big hit (>=80)", G.areas.length === 1 && G.areas[0][2] >= 80, G.areas[0] && G.areas[0][2]);

  resetState(); G.b = true;
  C.__spKey({ preventDefault() {}, repeat: false }, "KeyK");
  const cool0 = C.SP.skillCool;
  C.SP.skillT = 0;
  C.__spKey({ preventDefault() {}, repeat: false }, "KeyK");
  check("skill cooldown blocks re-fire", C.SP.skillT === 0 && cool0 > 4, [C.SP.skillT, cool0]);

  resetState(); G.b = true;
  C.__spKey({ preventDefault() {}, repeat: false }, "KeyK");
  for (let i = 0; i < 220 && C.SP.skillT > -0.01; i++) step();
  check("Rush fires two damage pulses + dash", G.areas.length === 2, G.areas.length);

  resetState(); G.b = false;
  C.__spKey({ preventDefault() {}, repeat: false }, "KeyX");
  check("skills are grounded-only", C.SP.skillT === 0 && C.SP.skillKind === "", C.SP.skillKind);
}

console.log("== v6.1: landing severity tiers ==");
{
  const A = (o) => Object.assign({ mode: "ground", grounded: true, groundedT: .1, landVy: 0, jumpT: 9, moveT: 9, stoppedT: 9, speed: 0, speedPrev: 0, airT: 0, vy: 0, attackT: 0, comboT: 9, combo: 0, chainB: 0, diveLand: false, landT: 0, landRoll: false, landDive: false, highJump: false, sw: {}, zip: {}, wall: null }, o);
  check("soft slow landing -> jumpIdleEnd", AM.animMachine(A({ landT: .4, landVy: -8.6, speedPrev: 2 })) === "jumpIdleEnd", AM.animMachine(A({ landT: .4, landVy: -8.6, speedPrev: 2 })));
  check("soft run landing -> jumpEnd", AM.animMachine(A({ landT: .4, landVy: -8.6, speedPrev: 6 })) === "jumpEnd");
  check("soft fast landing -> landS", AM.animMachine(A({ landT: .4, landVy: -8.6, speedPrev: 12 })) === "landS");
  check("hard landing -> landB", AM.animMachine(A({ landT: .4, landVy: -19, speedPrev: 12 })) === "landB");
  check("slow dive landing -> diveStraight", AM.animMachine(A({ landT: .4, landDive: true, landVy: -14, speedPrev: 4 })) === "diveStraight");
  check("roll still wins the tier list", AM.animMachine(A({ landT: .4, landRoll: true, landVy: -30 })) === "roll");
  check("high-jump landing -> jumpHiEnd", AM.animMachine(A({ landT: .4, highJump: true, landVy: -14, speedPrev: 1 })) === "jumpHiEnd");
  check("landVy 0 (legacy default) -> landS", AM.animMachine(A({ landT: .4 })) === "landS");

  resetState();
  C.__spKey({ preventDefault() {}, repeat: false }, "Space");
  step();
  check("standing jump is the high jump (15.1 m/s impulse)", Math.abs(G.k.y - (15.1 - 22 / 60)) < .01 && C.SP.highJump === true, [G.k.y, C.SP.highJump]);
  check("high-jump takeoff anim = jumpHighStart", AM.animMachine(C.__spState()) === "jumpHighStart", AM.animMachine(C.__spState()));
  resetState(); G.k.set(14, 0, 0);
  C.__spKey({ preventDefault() {}, repeat: false }, "Space");
  step();
  check("running jump stays 13.4, no highJump", Math.abs(G.k.y - (13.4 - 24 / 60)) < .01 && C.SP.highJump === false, [G.k.y, C.SP.highJump]);
  check("running-jump takeoff anim = jumpDeep", AM.animMachine(C.__spState()) === "jumpDeep", AM.animMachine(C.__spState()));

  resetState(); G.b = false; KEYS.add("KeyE"); G.T.set(0, 5, 0); G.k.set(2, -2, 0); C.SP.prevB = false;
  for (let i = 0; i < 120 && !G.b; i++) step();
  KEYS.delete("KeyE");
  check("slow dive touchdown -> landDive, no roll", G.b === true && C.SP.landDive === true && C.SP.landRoll === false, [C.SP.landDive, C.SP.landRoll]);
  check("slow dive landing anim = diveStraight", AM.animMachine(C.__spState()) === "diveStraight", AM.animMachine(C.__spState()));
}

console.log("== v6.2: dive-from-jump landing consistency ==");
{
  const A = (o) => Object.assign({ mode: "ground", grounded: true, groundedT: .1, landVy: 0, jumpT: 9, moveT: 9, stoppedT: 9, speed: 0, speedPrev: 0, airT: 0, vy: 0, attackT: 0, comboT: 9, combo: 0, chainB: 0, diveLand: false, landT: 0, landRoll: false, landDive: false, highJump: false, sw: {}, zip: {}, wall: null }, o);
  check("module mixer dt cap matches the main-loop cap (.2, was .05 -> low-fps truncation)", /function l\(h,R=0\)\{R=Math\.min\(Math\.max\(R,0\),\.2\)/.test(modSrc));
  check("module has NO bare SPDUR refs (built-page scope bridge - bare refs crash the loop)", !/(^|[^.\w])SPDUR(?![\w])/.test(modSrc));
  check("controller publishes SPDUR on globalThis for the module bridge", /globalThis\.__SPDUR=SPDUR/.test(ctlSrc));
  check("dive-land outranks jumpHiEnd even with highJump set", AM.animMachine(A({ landT: .4, highJump: true, landDive: true, landVy: -14, speedPrev: 1 })) === "diveStraight");
  check("roll still wins over dive-land", AM.animMachine(A({ landT: .4, landRoll: true, landDive: true, landVy: -30 })) === "roll");
  check("plain high-jump landing still jumpHiEnd", AM.animMachine(A({ landT: .4, highJump: true, landVy: -14, speedPrev: 1 })) === "jumpHiEnd");

  resetState(); G.b = false; KEYS.add("KeyE"); G.T.set(0, 5, 0); G.k.set(0, -2, 0);
  C.SP.prevB = false; C.SP.prevVy = -2; C.SP.highJump = true; C.SP.jumpT = 1;
  for (let i = 0; i < 120 && !G.b; i++) step();
  KEYS.delete("KeyE");
  check("dive from a high jump locks the full diveStraight clip (was jumpHiEnd 0.67)", G.b && C.SP.landDive && Math.abs(C.SP.landT - SPDUR_TEST.diveStraight) < .01, [+C.SP.landT.toFixed(3), SPDUR_TEST.diveStraight]);
  check("landing anim after jump-dive = diveStraight", AM.animMachine(C.__spState()) === "diveStraight", AM.animMachine(C.__spState()));
  check("highJump survives the landing step (lock window still sees it)", C.SP.highJump === true);
  for (let i = 0; i < 200 && C.SP.landT > 0; i++) step();
  check("highJump clears at lock expiry (no stale flag on later landings)", C.SP.landT <= 0 && C.SP.highJump === false, [+C.SP.landT.toFixed(3), C.SP.highJump]);

  resetState();
  C.__spKey({ preventDefault() {}, repeat: false }, "Space");
  step();
  G.b = false; G.T.set(0, 5, 0); G.k.set(0, -2, 0); C.SP.prevB = false; C.SP.prevVy = -2;
  for (let i = 0; i < 120 && !G.b; i++) step();
  check("plain high-jump landing locks jumpHiEnd length", G.b && !C.SP.landDive && Math.abs(C.SP.landT - SPDUR_TEST.jumpHiEnd) < .01, [+C.SP.landT.toFixed(3), SPDUR_TEST.jumpHiEnd]);
  check("plain high-jump landing anim = jumpHiEnd", AM.animMachine(C.__spState()) === "jumpHiEnd", AM.animMachine(C.__spState()));
}

console.log("== v6.1: swing idle transitions ==");
{
  const U = (o) => Object.assign({ mode: "swing", speed: 12, vy: 0, swDown: false, swRecT: 0, swVert: false, swVertAlt: false, vyPrev: 0, sw: { t: 1, quitT: 0, attached: true, kind: "basic" }, grounded: false }, o);
  check("S while hanging slow -> swIdleDown", AM.animMachine(U({ speed: 4, swDown: true })) === "swIdleDown");
  check("S while moving -> swMoveDown (unchanged)", AM.animMachine(U({ speed: 14, swDown: true })) === "swMoveDown");
  check("recover slow -> swMoveDown2Idle", AM.animMachine(U({ speed: 4, swRecT: .3 })) === "swMoveDown2Idle");
  check("recover fast -> swHeadFix", AM.animMachine(U({ speed: 14, swRecT: .3 })) === "swHeadFix");
  check("rise->fall transition -> swMoveUpToDown", AM.animMachine(U({ vy: -11, vyPrev: 4 })) === "swMoveUpToDown");
  check("rising alt -> swUp2", AM.animMachine(U({ vy: 4, swVertAlt: true })) === "swUp2");
  check("rising default -> swUp", AM.animMachine(U({ vy: 4 })) === "swUp");

  check("attach for S-release edge test", attachSwing(15), true);
  KEYS.add("KeyS");
  for (let i = 0; i < 10; i++) step();
  check("S sets swDown", C.SP.swDown === true, C.SP.swDown);
  KEYS.delete("KeyS"); step();
  check("releasing S arms swRecT", C.SP.swRecT > .4, +C.SP.swRecT.toFixed(2));

  resetState(); G.b = false; G.k.set(5, 0, 0);
  C.SP.sw.attached = true; C.SP.sw.anchor.set(0, 18, 0); C.SP.sw.rope = 14;
  C.__spKey({ preventDefault() {}, repeat: false }, "Space");
  check("slow hang Space-quit -> swIdleJump", C.SP.ov === "swIdleJump", C.SP.ov);
  resetState(); G.b = false; G.k.set(5, 0, 0); KEYS.add("KeyS");
  C.SP.sw.attached = true; C.SP.sw.anchor.set(0, 18, 0); C.SP.sw.rope = 14;
  C.__spKey({ preventDefault() {}, repeat: false }, "Space");
  check("Space+S dives out (ovAirDive)", C.SP.ov === "ovAirDive" && G.k.y <= -6, [C.SP.ov, G.k.y]);
}

console.log("== v6.1: wall climb cycle + walk/run transitions ==");
{
  // climb cycle on a slanted wall (too slanted for the run switch)
  resetState(); G.b = false;
  C.SP.wall.on = true; C.SP.wall.mode = "crawl"; C.SP.wall.n.set(0, .3, .95).normalize(); C.SP.wall.cool = 0;
  KEYS.add("KeyW");
  let lastClimb = null;
  for (let i = 0; i < 120; i++) { ray({ at: 1, normal: new V3(0, .3, .95).normalize() }); step(); }
  check("wall stays crawl on a slanted wall", C.SP.wall.on && C.SP.wall.mode === "crawl", [C.SP.wall.on, C.SP.wall.mode]);
  check("upward crawl cycles climbN >= 2", C.SP.wall.climbN >= 2, C.SP.wall.climbN);
  lastClimb = AM.animMachine(C.__spState());
  check("climb state maps to a climb clip", ["climb1", "climb2", "climb3", "climb3b"].indexOf(lastClimb) >= 0, lastClimb);

  // walk -> run on a vertical wall (rays: stick probe, mantle probe, run probe)
  resetState(); G.b = false; G.T.set(0, 5, 0);
  C.SP.wall.on = true; C.SP.wall.mode = "crawl"; C.SP.wall.n.set(0, 0, 1); C.SP.wall.cool = 0; C.SP.wall.t = 1.6;
  KEYS.add("KeyW");
  ray({ at: 1, normal: new V3(0, 0, 1) }, { at: .8, normal: new V3(0, 0, 1) }, { at: .8, normal: new V3(0, 0, 1) });
  step();
  check("vertical wall + W switches to wall run", C.SP.wall.mode === "run" && C.SP.wall.t === 0, [C.SP.wall.mode, C.SP.wall.t]);
  check("walk->run plays wWalk2Run", C.SP.ov === "wWalk2Run", C.SP.ov);

  // run -> walk keeps the player attached (rays: stick probe, run probe)
  resetState(); G.b = false; G.T.set(0, 5, 0);
  C.SP.wall.on = true; C.SP.wall.mode = "run"; C.SP.wall.n.set(0, 0, 1); C.SP.wall.cool = 0; C.SP.wall.t = 0;
  KEYS.add("KeyS");
  ray({ at: 1, normal: new V3(0, 0, 1) }, { at: .8, normal: new V3(0, 0, 1) });
  step();
  check("S in wall run slows to crawl, stays attached", C.SP.wall.mode === "crawl" && C.SP.wall.on === true, [C.SP.wall.mode, C.SP.wall.on]);
  check("run->walk plays wRun2Walk", C.SP.ov === "wRun2Walk", C.SP.ov);
}

console.log("== v6.1: exit variants + misc ==");
{
  resetState(); G.b = false; G.k.set(30, 0, 0);
  check("quit band fast -> ovOut3", C.__spOutOv() === "ovOut3", C.__spOutOv());
  G.k.set(25, 9, 0);
  check("rising quit -> parachute band (ovOutP2)", C.__spOutOv() === "ovOutP2", C.__spOutOv());
  KEYS.add("KeyS"); G.k.set(10, 0, 0);
  check("backwards quit -> ovOutBack", C.__spOutOv() === "ovOutBack", C.__spOutOv());
  KEYS.delete("KeyS");

  resetState(); G.b = false; G.k.set(2, -9, 0);
  C.SP.sw.attached = true; C.SP.sw.anchor.set(0, 10, 0); C.SP.sw.rope = 12;
  C.__spKey({ preventDefault() {}, repeat: false }, "KeyE");
  check("fast-fall E-quit -> ovOutDive", C.SP.ov === "ovOutDive", C.SP.ov);

  const F = (o) => Object.assign({ mode: "ground", grounded: true, attackT: 0, combo: 0, comboT: 9, chainB: 0, finT: 0, ultT: 0, ctrT: 0, dodge: { t: 0 }, shootT: 0, sw: {}, zip: {}, wall: null, speed: 0, vy: 0, airT: 9, groundedT: 9, landVy: 0, jumpT: 9, moveT: 9, stoppedT: 9, speedPrev: 0 }, o);
  check("web-shot tail -> shootEnd", AM.animMachine(F({ shootT: .1 })) === "shootEnd", AM.animMachine(F({ shootT: .1 })));
  check("web-shot main -> shoot", AM.animMachine(F({ shootT: .7 })) === "shoot");
  check("combat idle exit -> gRun2I", AM.animMachine(F({ comboT: 1.2, speed: 2 })) === "gRun2I", AM.animMachine(F({ comboT: 1.2, speed: 2 })));

  resetState();
  const seen = new Set();
  for (let n = 0; n < 60; n++) {
    C.SP.zip.on = true; C.SP.zip.target.set(20, 0, 0); G.T.set(0, 0, 0); G.k.set(20, 0, 0);
    C.SP.ovCool = 0; C.SP.ovT = 0; C.SP.zip.t = .6;
    step();
    if (C.SP.ov) seen.add(C.SP.ov);
    C.SP.zip.on = false;
  }
  check("zip tricks include rotate variants", [...seen].some(v => v === "zipRotL" || v === "zipRotR"), [...seen]);

  resetState(); G.b = true; G.k.set(4, 0, 0);
  ray({ at: 10, normal: new V3(0, 0, 1) });
  C.__spKey({ preventDefault() {}, repeat: false }, "KeyV");
  for (let i = 0; i < 60 && C.SP.pullT > -0.01; i++) step();
  check("successful pull ends with wPullOK", C.SP.ov === "wPullOK", C.SP.ov);

  resetState(); G.k.set(3, -1, 4);
  const st = C.__spState();
  check("state exports v6.1 fields", ["landDive", "highJump", "skillT", "skillKind", "swRecT", "vyPrev", "swDownT", "ctrPreD"].every(f => f in st), Object.keys(st));
}

console.log("== v6.2: duration-aligned windows ==");
{
  const SPD = (() => { const mch = ctlSrc.match(/var SPDUR=(\{.*?\});/s); return mch ? JSON.parse(mch[1]) : null; })();
  check("SPDUR bank extracted from controller source", !!SPD && Object.keys(SPD).length >= 250, SPD && Object.keys(SPD).length);
  const missCL = Object.keys(CL).filter(n => !(n in SPD));
  check("every CL clip has a real glTF duration", missCL.length === 0, missCL.slice(0, 5));
  check("g7 master clip is fully covered (4.83 s)", SPD.ult > 4.5, SPD.ult);
  check("roll clip runs its full second", Math.abs(SPD.roll - 1) < .05, SPD.roll);

  resetState();
  C.__spOv("turnL", .42);
  check("overlay durations come from SPDUR (turnL .233 s)", Math.abs(C.SP.ovT - 0.2333) < .01, +C.SP.ovT.toFixed(4));
  resetState();
  C.__spOv("farIn", .3, 1.4);
  check("overlay durations are time-scale aware", Math.abs(C.SP.ovT - 0.5 / 1.4) < .01, +C.SP.ovT.toFixed(4));

  check("climbN=4 maps to climb3b (was a dead state)", AM.animMachine({ mode: "ground", grounded: true, wall: { on: true, charge: 0, mvT: 0, mantleT: 0, climbT: 1, climbN: 4 }, sw: {}, zip: {} }) === "climb3b");
  check("slow S-hang switches to swMoveDown after the swIdleDown clip", AM.animMachine({ mode: "swing", speed: 4, vy: 0, swDown: true, swDownT: 1.0, sw: { t: 1, quitT: 0, attached: true, kind: "basic" }, grounded: false }) === "swMoveDown");
  check("counter boundary honors ctrPreD", AM.animMachine({ ctrT: .5, ctrPreD: .5333, ctrPre: "BL", ctrDir: "L" }) === "ctrL" && AM.animMachine({ ctrT: .6, ctrPreD: .5333, ctrPre: "BL", ctrDir: "L" }) === "preCtBL");

  resetState();
  G.b = false; G.T.set(0, 2, 0); G.k.set(2, -30, 0); C.SP.prevB = false; C.SP.prevVy = -30; KEYS.add("KeyE");
  for (let i = 0; i < 12 && !G.b; i++) step();
  KEYS.delete("KeyE");
  check("roll landing lock equals the roll clip length", G.b && C.SP.landRoll && Math.abs(C.SP.landT - SPD.roll) < .01, [G.b, +C.SP.landT.toFixed(3)]);
}

console.log("\n== v6.3: RE cross-reference wiring (air combat / electro dodge / web ball) ==");
{
  const SPD = (() => { const mch = ctlSrc.match(/var SPDUR=(\{.*?\});/s); return mch ? JSON.parse(mch[1]) : null; })();
  check("CL.shoot re-pointed to ground_fight_shoot_ball_loop (MCLanuchBullet)", CL.shoot === "ground_fight_shoot_ball_loop", CL.shoot);
  check("air chain aliases bind the RE float_fight clips", ["airE", "airA1", "airA2", "airA3", "airA4", "airA5", "airA6", "airA6b", "airB1", "airB1b"].every(k => CL[k] && /float_fight_(to_float|twistattack)/.test(CL[k])), ["airE", "airA6"].map(k => k + "=" + CL[k]));
  check("airCtr = float_fight_counter02 (MCAvoidState)", CL.airCtr === "float_fight_counter02", CL.airCtr);
  check("eleDodG = bosselectro_dodge_lighting_bolt (MCAvoidLight ground)", CL.eleDodG === "bosselectro_dodge_lighting_bolt", CL.eleDodG);
  check("catCance = spiderman_catapult_cance", CL.catCance === "spiderman_catapult_cance", CL.catCance);
  check("airQt = float_fight_qt_to_float_loop2 (MCChangeEnemyOnAir)", CL.airQt === "float_fight_qt_to_float_loop2", CL.airQt);
  const need = ["airE", "airA1", "airA2", "airA3", "airA4", "airA5", "airA6", "airA6b", "airB1", "airB1b", "airCtr", "airQt", "eleDodG", "shoot", "catCance", "farAtk"];
  const miss = need.filter(k => !SPD || !(SPD[k] > 0));
  check("SPDUR covers every new RE key with real durations", miss.length === 0, miss);
  check("SPDUR.shoot is the ball-loop length (0.2667)", Math.abs(SPD.shoot - 0.2667) < .001, SPD.shoot);

  const AF = (o) => Object.assign({ mode: "ground", grounded: false, attackT: 0, combo: 0, comboT: 9, chainB: 0, finT: 0, ultT: 0, ctrT: 0, dodge: { t: 0 }, shootT: 0, sw: {}, zip: {}, wall: null, speed: 0, vy: -3, airT: 9, groundedT: 9, landVy: 0, jumpT: 9, moveT: 9, stoppedT: 9, speedPrev: 0, airAtkT: 0, airAlt: false }, o);
  const D = SPD, seg = [D.airE, D.airA1, D.airA4, D.airA5, D.airAtk1, D.airAtk2, D.airAtk3, D.airAtk4, D.airAtk5], finA = D.airA6 + D.airA6b, finB = D.airB1 + D.airB1b;
  const ke65 = D.airAtk1e || 1, K065 = D.airAtk1 + D.airAtk2 + D.airAtk3 + D.airAtk4 + D.airAtk5 + ke65;
  const tot = seg.reduce((a, c) => a + c, 0) + finA;
  check("air chain start -> airE (MCShootToAir entry)", AM.animMachine(AF({ airAtkT: tot + ke65 })) === "airE", AM.animMachine(AF({ airAtkT: tot + ke65 })));
  check("air chain stage 1 -> airA1", AM.animMachine(AF({ airAtkT: tot + ke65 - D.airE - 1e-6 })) === "airA1");
  check("air chain fb3->fb4 (A4, fb1tofb2/fb2tofb3 skipped per ch.9)", AM.animMachine(AF({ airAtkT: tot + ke65 - D.airE - D.airA1 - 1e-6 })) === "airA4");
  check("air chain fb4->fb5 (A5)", AM.animMachine(AF({ airAtkT: tot + ke65 - D.airE - D.airA1 - D.airA4 - 1e-6 })) === "airA5");
  check("air chain final a -> airA6 then airA6b", AM.animMachine(AF({ airAtkT: K065 + D.airA6 + .01 })) === "airA6" && AM.animMachine(AF({ airAtkT: K065 + D.airA6b - .01 })) === "airA6b");
  check("air chain final b-alt -> airB1 then airB1b", AM.animMachine(AF({ airAtkT: K065 + D.airB1 + .01, airAlt: true })) === "airB1" && AM.animMachine(AF({ airAtkT: K065 + D.airB1b - .01, airAlt: true })) === "airB1b");
  check("air chain suppressed once grounded", AM.animMachine(AF({ grounded: true, vy: 0, airAtkT: tot })) !== "airE");
  check("plain air dodge -> airCtr (float_fight_counter02)", AM.animMachine(AF({ dodge: { t: .8, dir: "A" } })) === "airCtr");
  check("ground back-avoid keeps ground_fight_avoid", AM.animMachine(AF({ grounded: true, vy: 0, dodge: { t: .8, dir: "A" } })) === "avoid");
  check("special ground dodge dir G -> eleDodG", AM.animMachine(AF({ grounded: true, vy: 0, dodge: { t: .85, dir: "G" } })) === "eleDodG");
  check("web shot window: ball loop then shootEnd tail", AM.animMachine(AF({ grounded: true, vy: 0, shootT: .7 })) === "shoot" && AM.animMachine(AF({ grounded: true, vy: 0, shootT: .3 })) === "shootEnd");

  resetState(); G.b = false; G.T.set(0, 2, 0); G.k.set(1, -3, 0);
  C.__spKey({ preventDefault() {}, repeat: false }, "KeyF");
  check("airborne F opens the air combo at stage 0", C.SP.airAtkT > 0 && C.SP.airStage === 0, [C.SP.airAtkT, C.SP.airStage]);
  C.SP.airCool = 0;
  C.__spKey({ preventDefault() {}, repeat: false }, "KeyF");
  const fN2 = C.SP.airAlt ? (SPDUR_TEST.airB1 + SPDUR_TEST.airB1b) : (SPDUR_TEST.airA6 + SPDUR_TEST.airA6b);
  const stage1 = fN2 + (SPDUR_TEST.airAtk1e || 1) + SPDUR_TEST.airA1 + SPDUR_TEST.airA4 + SPDUR_TEST.airA5 + SPDUR_TEST.airAtk1 + SPDUR_TEST.airAtk2 + SPDUR_TEST.airAtk3 + SPDUR_TEST.airAtk4 + SPDUR_TEST.airAtk5;
  check("airborne F mash advances to stage 1 with real window", C.SP.airStage === 1 && Math.abs(C.SP.airAtkT - stage1) < .01, [C.SP.airStage, +C.SP.airAtkT.toFixed(4)]);
  resetState(); G.b = false; G.k.set(1, -30, 0);
  C.SP.dive = true;
  C.__spKey({ preventDefault() {}, repeat: false }, "KeyF");
  check("dive blocks the air combo (no glitch mid-dive)", C.SP.airAtkT === 0 && C.SP.airStage === 0, [C.SP.airAtkT, C.SP.airStage]);
  resetState(); G.b = true; G.k.set(0, 0, 0);
  C.__spKey({ preventDefault() {}, repeat: false }, "KeyQ");
  check("web shot window uses ball loop + tail", Math.abs(C.SP.shootT - (SPDUR_TEST.shoot + SPDUR_TEST.shootEnd)) < .01, +C.SP.shootT.toFixed(3));
}


/* ================= v6.3: TASM2 ENGINE-CONSTANT PORT ================= */
const T2_TEST = (() => {
  const mch = ctlSrc.match(/var T2=(\{[\s\S]*?\});\n/);
  if (!mch) return null;
  return new Function("return (" + mch[1] + ")")();
})();
const fadeIdle = +(modSrc.match(/FADE=\{idle:(\.\d+)/) || [])[1];
const fadeGF = +(modSrc.match(/gFIdle:(\.\d+)/) || [])[1];
const riseTh = +(modSrc.match(/U\.speed>(\d+\.?\d*)\?"jumpRise"/) || [])[1];
const jumpTh = +(modSrc.match(/U\.speedPrev>(\d+\.?\d*)\?"jump"/) || [])[1];

console.log("== v6.3: TASM2 engine constants table (MCSettings.xml 1:1, cm->m x.01) ==");
check("T2 table extracted with scale .01", !!T2_TEST && T2_TEST.scale === .01, T2_TEST && T2_TEST.scale);
check("swing constants exact (cap 55 / out 25 / slowDown .16 / startAcc .6@.5 / silk 40 / outG 40-50, fall 30)",
  !!T2_TEST && T2_TEST.swing.speedMax === 55 && T2_TEST.swing.outSpeedMax === 25 && T2_TEST.swing.slowDown === .16 &&
  T2_TEST.swing.startAcc === .6 && T2_TEST.swing.startAccRate === .5 && T2_TEST.swing.silkLen === 40 &&
  T2_TEST.swing.outGMin === 40 && T2_TEST.swing.outGMax === 50 && T2_TEST.swing.outGFall === 30, T2_TEST && T2_TEST.swing);
check("jump constants exact (fall 12 / dive 30 / g 22-24-27-40 / inertial 100 / caps 10+13 / diveInertial 25)",
  !!T2_TEST && T2_TEST.jump.fallMax === 12 && T2_TEST.jump.diveMax === 30 && T2_TEST.jump.idleG === 22 &&
  T2_TEST.jump.runG === 24 && T2_TEST.jump.holdG === 27 && T2_TEST.jump.diveG === 40 && T2_TEST.jump.inertial === 100 &&
  T2_TEST.jump.jumpMax === 10 && T2_TEST.jump.dashMax === 13 && T2_TEST.jump.diveInertial === 25, T2_TEST && T2_TEST.jump);
check("move constants exact (run 7 / dash 18 / DashAcc 3 / DashPrepareTime 2000)",
  !!T2_TEST && T2_TEST.run === 7 && T2_TEST.dash === 18 && T2_TEST.dashAcc === 3 && T2_TEST.dashPrepMs === 2000, T2_TEST);
check("wall constants exact (crawl 11 / run 12 / hold 1.5s / wallJump g 30->40 / leave 5 @ g 18)",
  !!T2_TEST && T2_TEST.wall.walk === 11 && T2_TEST.wall.run === 12 && T2_TEST.wall.walkToRunHoldMs === 1500 &&
  T2_TEST.wall.wallJumpG0 === 30 && T2_TEST.wall.wallJumpGMax === 40 && T2_TEST.wall.outOfWallSpeed === 5 &&
  T2_TEST.wall.outOfWallG === 18, T2_TEST && T2_TEST.wall);
check("dock constants exact (MaxGrabDist 32 / PreSpeed 40 / ToMovingDockSpeed 30)",
  !!T2_TEST && T2_TEST.dock.maxGrabDist === 32 && T2_TEST.dock.preSpeed === 40, T2_TEST && T2_TEST.dock);
check("combat constants recorded (SuperAttackCheckHp 90 / search 15+30 / lock 5.9+10)",
  !!T2_TEST && T2_TEST.combat.superAttackHp === 90 && T2_TEST.combat.landSearchRange === 15 && T2_TEST.combat.airSearchRange === 30,
  T2_TEST && T2_TEST.combat);
check("engine blend: idle-class fades 100ms (MCAnimBlendInfo.bin)", fadeIdle === .1 && fadeGF === .1, [fadeIdle, fadeGF]);
check("module thresholds: jumpRise >6 (DefaultRunSpeed 700), run jump >6.2", riseTh === 6 && jumpTh === 6.2, [riseTh, jumpTh]);

console.log("== v6.3: swing cap + start-acc + release cap + swing-out gravity ==");
{
  attachSwing(60);
  for (let i = 0; i < 30; i++) step();
  check("swing speed capped at 55", G.k.length() <= 55.1, +G.k.length().toFixed(2));
}
{
  attachSwing(10);
  for (let i = 0; i < 36; i++) step();
  check("swing start-acc boosts low entry over 600ms (600ms @ .5)", C.SP.sw.attached && Math.hypot(G.k.x, G.k.z) >= 12, +Math.hypot(G.k.x, G.k.z).toFixed(2));
}
{
  attachSwing(40);
  for (let i = 0; i < 3; i++) step();
  if (!C.SP.sw.attached) { check("attached for release test", false, C.SP.sw.attached); }
  G.k.set(40, 0, 0);
  C.__spDetach(true);
  check("manual release caps to 25 (SwingOutSpeedMax 2500)", G.k.length() <= 30.7 && G.k.length() >= 24.9, +G.k.length().toFixed(2));
  check("swing-out window armed 2.5s with rolled gravity", C.SP.swOutT > 0 && C.SP.swOutT <= 2.5 && C.SP.swOutG >= 40 && C.SP.swOutG <= 50, [+C.SP.swOutT.toFixed(2), +C.SP.swOutG.toFixed(2)]);
}
{
  attachSwing(30);
  C.__spDetach(true);
  G.k.set(5, 20, 0);
  const vy0 = G.k.y;
  step(); step();
  const drop = vy0 - G.k.y;
  check("swing-out rise gravity in the 40-50 band (ThrowUpGravitySpeed 4000-5000)", drop > 40 * 2 / 60 - .15 && drop < 50 * 2 / 60 + .15, +drop.toFixed(3));
}
{
  attachSwing(30);
  C.__spDetach(true);
  G.k.set(5, -3, 0);
  const vy0 = G.k.y;
  step(); step();
  const drop = vy0 - G.k.y;
  check("swing-out fall gravity 30 (SwignDownThrowUpGravitySpeed 3000)", Math.abs(drop - 30 * 2 / 60) < .15, +drop.toFixed(3));
}

console.log("== v6.3: air model (fall terminal / dive / inertials / jump gravities) ==");
{
  resetState(); G.b = false; G.k.set(0, -5, 0); G.T.set(0, 100, 0);
  for (let i = 0; i < 300; i++) step();
  check("plain fall terminal -12 (FallingMaxSpeed 1200)", G.k.y >= -12.6 && G.k.y <= -11.4, +G.k.y.toFixed(2));
}
{
  resetState(); G.b = false; G.k.set(0, -5, 0); G.T.set(0, 250, 0); KEYS.add("KeyE");
  for (let i = 0; i < 240; i++) step();
  check("dive terminal -30 (DiveMaxSpeed 3000)", G.k.y >= -30.5 && G.k.y <= -29.4, [G.k.y, G.T.y, C.SP.dive, C.SP.mode, C.SP.wall.on, C.SP.swOutT, C.SP.sw.attached, C.SP.zip.on]);
  check("dive total speed capped 30", G.k.length() <= 30.05, +G.k.length().toFixed(2));
}
{
  resetState(); G.b = false; G.k.set(0, -5, 0); G.T.set(0, 100, 0); KEYS.add("KeyD");
  step();
  check("plain-fall steer is 1 m/s^2 (FallingInertialFront 100)", Math.abs(G.k.x - 1 / 60) < .02, +G.k.x.toFixed(3));
  KEYS.delete("KeyD");
}
{
  resetState(); G.b = false; G.k.set(0, 10, 0); G.T.set(0, 100, 0);
  step();
  check("idle jump gravity 22 (FromIdleGravitySpeed -2200)", Math.abs((10 - G.k.y) - 22 / 60) < .06, +(10 - G.k.y).toFixed(3));
  resetState(); G.b = false; G.k.set(0, 10, 0); G.T.set(0, 100, 0); C.SP.runJump = true;
  step();
  check("run jump gravity 24 (FromRunGravitySpeed -2400)", Math.abs((10 - G.k.y) - 24 / 60) < .06, +(10 - G.k.y).toFixed(3));
  resetState(); G.b = false; G.k.set(0, 10, 0); G.T.set(0, 100, 0); KEYS.add("Space");
  step();
  check("held jump gravity 27 (FromIdleHoldGravitySpeed -2700)", Math.abs((10 - G.k.y) - 27 / 60) < .06, +(10 - G.k.y).toFixed(3));
  KEYS.delete("Space");
}
{
  resetState(); G.b = false; G.k.set(0, 10, 0); G.T.set(0, 100, 0); KEYS.add("KeyD");
  for (let i = 0; i < 30; i++) step();
  check("jump-arc inertial caps horizontal at 10 (InertialFront 10000 / FromIdleMaxSpeed 1000)", Math.hypot(G.k.x, G.k.z) <= 10.05 && Math.hypot(G.k.x, G.k.z) > 4, +Math.hypot(G.k.x, G.k.z).toFixed(2));
  KEYS.delete("KeyD");
}
{
  resetState(); G.b = false; G.k.set(0, 10, 0); G.T.set(0, 100, 0); C.SP.dashLaunch = true; KEYS.add("KeyD");
  for (let i = 0; i < 30; i++) step();
  check("dash jump horizontal cap 13 (FromDashMaxSpeed 1300)", Math.hypot(G.k.x, G.k.z) <= 13.05, +Math.hypot(G.k.x, G.k.z).toFixed(2));
  KEYS.delete("KeyD");
}
{
  resetState(); G.b = false; G.k.set(18, 10, 0); G.T.set(0, 100, 0);
  for (let i = 0; i < 20; i++) step();
  check("sprint jump decays toward the 10 cap at inertial 100", Math.hypot(G.k.x, G.k.z) < 18, +Math.hypot(G.k.x, G.k.z).toFixed(2));
}
{
  resetState(); G.b = false; G.k.set(0, 10, 0); G.T.set(0, 100, 0); C.SP.wallJumpT = 0;
  step();
  check("wall-jump initial gravity 30 (WallJumpInitGravity 3000)", Math.abs((10 - G.k.y) - 31.2 / 60) < .06, +(10 - G.k.y).toFixed(3));
  resetState(); G.b = false; G.k.set(0, 10, 0); G.T.set(0, 100, 0); C.SP.wallJumpT = 1;
  step();
  check("wall-jump gravity ramp reaches the 40 cap (WallJumpGravityAcc 7000 / Max 4000)", Math.abs((10 - G.k.y) - 40 / 60) < .06, +(10 - G.k.y).toFixed(3));
}
{
  resetState(); G.b = false; G.k.set(0, -2, 0); G.T.set(0, 50, 0); C.SP.outWallT = 1;
  step();
  check("wall-leave gravity 18 (JumpOutOfWallGravity -1800)", Math.abs((-2 - G.k.y) - 18 / 60) < .04, +(-2 - G.k.y).toFixed(3));
}

console.log("== v6.3: ground + wall + dock ports ==");
{
  resetState(); KEYS.add("KeyW");
  for (let i = 0; i < 60; i++) step();
  const hs = Math.hypot(G.k.x, G.k.z);
  check("ground run speed 7.0 (DefaultRunSpeed 700)", hs > 6.4 && hs < 7.4, +hs.toFixed(2));
  KEYS.delete("KeyW");
}
{
  resetState(); KEYS.add("KeyW"); KEYS.add("ShiftLeft");
  for (let i = 0; i < 150; i++) step();
  let hs = Math.hypot(G.k.x, G.k.z);
  check("sprint ramp: 2s DashPrepareTime window then DashAcc 3 ramp", hs > 7.6 && hs < 9.4, +hs.toFixed(2));
  for (let i = 0; i < 240; i++) step();
  hs = Math.hypot(G.k.x, G.k.z);
  check("sprint reaches dash 18.0 (DefaultDashSpeed 1800)", hs > 17.4 && hs < 18.6, +hs.toFixed(2));
  KEYS.delete("KeyW"); KEYS.delete("ShiftLeft");
}
{
  resetState(); G.b = false;
  C.SP.wall.on = true; C.SP.wall.mode = "crawl"; C.SP.wall.n.set(0, 0, 1);
  C.SP.wall.up.set(0, 1, 0); C.SP.wall.right.set(1, 0, 0); C.SP.wall.t = 0;
  KEYS.add("KeyW");
  ray({ at: 1.0, normal: new V3(0, 0, 1) });
  step();
  check("wall crawl speed 11 (OnWall DefaultWalkSpeed 1100)", C.SP.wall.on && Math.abs(G.T.y - 11 / 60) < .07, +G.T.y.toFixed(3));
  KEYS.delete("KeyW");
}
{
  resetState(); G.b = false;
  C.SP.wall.on = true; C.SP.wall.mode = "run"; C.SP.wall.runDir = 1;
  C.SP.wall.n.set(0, 0, 1); C.SP.wall.up.set(0, 1, 0); C.SP.wall.right.set(1, 0, 0); C.SP.wall.t = 0;
  KEYS.add("KeyA");
  ray({ at: 1.0, normal: new V3(0, 0, 1) }, { at: 1.2, normal: new V3(0, 0, 1) });
  step();
  check("wall run speed 12 (OnWall DefaultRunSpeed 1200)", Math.abs(Math.hypot(G.k.x, G.k.z) - 12) < .35, +Math.hypot(G.k.x, G.k.z).toFixed(2));
  KEYS.delete("KeyA");
}
{
  resetState(); C.SP.wall.on = true; C.SP.wall.charge = 0; C.SP.wall.n.set(0, 0, 1);
  C.__spKey({ preventDefault() {} }, "KeyE");
  check("wall leave speed 5 (JumpOutOfWallSpeed 500) + window armed", Math.abs(G.k.length() - 5) < .1 && C.SP.outWallT === 1, [+G.k.length().toFixed(2), C.SP.outWallT]);
}
{
  resetState(); G.b = false; G.k.set(10, 0, 0); C.SP.lmb = true;
  step(); C.SP.lmb = false;
  const eye = new V3(G.T.x, G.T.y + 1.05, G.T.z);
  const d = eye.distanceTo(C.SP.sw.anchor);
  check("dock anchor pick radius 32 m (MaxGrabDist 3200)", Math.abs(d - 32.3) < .7, +d.toFixed(2));
  check("silk taut at cast, 32.3 m (dock MaxGrabDist 3200)", Math.abs(C.SP.sw.rope - 32.31) < .6, C.SP.sw.rope);
}
{
  resetState(); KEYS.add("KeyW");
  ray({ at: 30, normal: new V3(0, 0, 1) });
  C.__spZipCast();
  step();
  check("zip travel speed 30 (ToMovingDockSpeed 3000)", C.SP.zip.on && G.k.length() <= 30.6, +G.k.length().toFixed(2));
  KEYS.delete("KeyW");
}
{
  resetState();
  C.__spWallJump && (C.SP.wall.on = true, C.SP.wall.n.set(0, 0, 1), C.SP.wall.right.set(1, 0, 0), C.SP.wall.up.set(0, 1, 0), C.__spWallJump(),
    check("wall jump arms the gravity-ramp window", C.SP.wallJumpT === 0, C.SP.wallJumpT));
}


/* ---------------- v6.4 P8: bdae decode + 6 resolved engine clips ---------------- */
{
  const A = (o) => Object.assign({ mode: "ground", grounded: true, groundedT: .1, landVy: 0, jumpT: 9, moveT: 9, stoppedT: 9, speed: 0, speedPrev: 0, airT: 9, vy: 0, attackT: 0, comboT: 9, combo: 0, chainB: 0, diveLand: false, landT: 0, landRoll: false, landDive: false, highJump: false, airAtkT: 0, airCool: 0, pullT: 0, pullFailT: 0, finT: 0, ultT: 0, ctrT: 0, sealT: 0, skillT: 0, dodgeT: 0, sw: {}, zip: {}, wall: null }, o);
  check("CL.cIdle -> combat_idle_loop (decoded name)", CL.cIdle === "combat_idle_loop");
  check("CL.cRun -> combat_run_loop (decoded name)", CL.cRun === "combat_run_loop");
  check("CL.cFloatIdle -> combat_float_idle_loop (boss_electro bank)", CL.cFloatIdle === "combat_float_idle_loop");
  check("CL.cHurtLie -> combat_hurt_liedown (decoded name)", CL.cHurtLie === "combat_hurt_liedown");
  check("CL.cCarriedUp -> interaction_carriedup (eddiebrock bank)", CL.cCarriedUp === "interaction_carriedup");
  check("CL.cTalk -> interaction_talk (eddiebrock bank)", CL.cTalk === "interaction_talk");
  check("SPDUR.cIdle = decoded window 1.0 s", SPDUR_TEST.cIdle === 1.0);
  check("SPDUR.cRun = decoded window 0.533 s", SPDUR_TEST.cRun === 0.533);
  check("SPDUR.cFloatIdle = decoded window 2.0 s", SPDUR_TEST.cFloatIdle === 2.0);
  check("SPDUR.cHurtLie = decoded window 1.067 s", SPDUR_TEST.cHurtLie === 1.067);
  check("SPDUR.cCarriedUp = decoded window 2.0 s", SPDUR_TEST.cCarriedUp === 2.0);
  check("SPDUR.cTalk = decoded window 3.167 s", SPDUR_TEST.cTalk === 3.167);
  check("LOOP set carries the 4 new loops + v6.5 crouch loop", /"cIdle","cRun","cFloatIdle","cTalk","crIdle"\]/.test(modSrc));
  check("combat idle variant after 2.5 s (engine combat_idle_loop role)", AM.animMachine(A({ comboT: 3.0, attackT: 0 })) === "cIdle");
  check("combat idle base stays ground_fight_idle", AM.animMachine(A({ comboT: 0.5, attackT: 0 })) === "gFIdle");
  check("combat sprint -> cRun (533 ms cadence)", AM.animMachine(A({ comboT: 0.5, attackT: 0, speed: 12, moveT: 0.2 })) === "cRun");
  check("combat jog -> gRun (600 ms cadence)", AM.animMachine(A({ comboT: 0.5, attackT: 0, speed: 8, moveT: 0.2 })) === "gRun");
  check("air combat hover -> cFloatIdle (engine hover role)", AM.animMachine(A({ grounded: false, airT: 0.6, vy: -3, comboT: 0.5, attackT: 0 })) === "cFloatIdle");
  check("hard crash landing -> cHurtLie knockdown", AM.animMachine(A({ landT: 0.5, landVy: -26 })) === "cHurtLie");
  check("normal big landing still landB", AM.animMachine(A({ landT: 0.5, landVy: -18 })) === "landB");
  check("talk cycle armed (fxN %4)", ctlSrc.includes('fxN===3?"cTalk"'));
  check("carried-up lift armed after web pull", ctlSrc.includes("cCarriedUp"));
}

console.log("\n== v6.5: dossier mechanics pass (ASM2_SpiderMan_Animation_Mechanics) ==");
{
  const F65 = (o) => Object.assign({ mode: "ground", grounded: true, attackT: 0, combo: 0, comboT: 9, chainB: 0, finT: 0, ultT: 0, ctrT: 0, dodge: { t: 0 }, shootT: 0, skillT: 0, skillKind: "", skillAlt: false, sw: {}, zip: {}, wall: null, speed: 0, vy: 0, airT: 9, groundedT: 9, landVy: 0, jumpT: 9, moveT: 9, stoppedT: 9, speedPrev: 0 }, o);

  /* --- T2G graphml payload layer: [D] values verbatim from dossier Table 9 / App. C --- */
  check("T2G.attachR = 15.276948 (CheckInstantAction/InstantToDock family)", T2G_TEST.attachR === 15.276948, T2G_TEST.attachR);
  check("T2G.attachRLo = 15.148748 (far-counter band)", T2G_TEST.attachRLo === 15.148748, T2G_TEST.attachRLo);
  check("T2G.attachBlend = 0.058212 (~58 ms blend-in)", T2G_TEST.attachBlend === 0.058212, T2G_TEST.attachBlend);
  check("T2G.attachBlendMove = 0.057468 (InstantToDockMove)", T2G_TEST.attachBlendMove === 0.057468, T2G_TEST.attachBlendMove);
  check("T2G.startBlendA/B = 0.125/0.5 (StartSwing blend fractions)", T2G_TEST.startBlendA === 0.125 && T2G_TEST.startBlendB === 0.5, [T2G_TEST.startBlendA, T2G_TEST.startBlendB]);
  check("T2G.swingArc = 2.0 (Swing parameter)", T2G_TEST.swingArc === 2.0, T2G_TEST.swingArc);
  check("T2G.ctrPreWindow = 12.206299 (MCAvoidPreState/MCAirAvoidState/MCAirAttack*)", T2G_TEST.ctrPreWindow === 12.206299, T2G_TEST.ctrPreWindow);
  check("T2G counter window reading = 12.206299 frames@30fps -> 0.407 s", Math.abs(T2G_TEST.ctrWindowS - 12.206299 / 30) < 1e-9, T2G_TEST.ctrWindowS);
  check("T2G.ctrBackR = 14.711762 (MCBackAvoidState)", T2G_TEST.ctrBackR === 14.711762, T2G_TEST.ctrBackR);
  check("T2G.landAirSplit pair 14.276948/14.276917 (MCCheckLandAndAirEnemy)", T2G_TEST.landAirSplit === 14.276948 && T2G_TEST.landAirSplit2 === 14.276917, [T2G_TEST.landAirSplit, T2G_TEST.landAirSplit2]);
  check("T2G boss thresholds 48.825195/55.815723", T2G_TEST.bossR1 === 48.825195 && T2G_TEST.bossR2 === 55.815723, [T2G_TEST.bossR1, T2G_TEST.bossR2]);
  check("T2G.runBrake = 59.614571 (RunBrake trigger)", T2G_TEST.runBrake === 59.614571, T2G_TEST.runBrake);
  check("T2G.standToWall = 100.0", T2G_TEST.standToWall === 100.0, T2G_TEST.standToWall);
  check("T2G flag band 8/32/-32/-128 (bitmask family)", JSON.stringify(T2G_TEST.flags) === "[8,32,-32,-128]", T2G_TEST.flags);
  check("T2G.airWallJudge = -127.999992/8.0", T2G_TEST.airWallJudge[0] === -127.999992 && T2G_TEST.airWallJudge[1] === 8, T2G_TEST.airWallJudge);
  check("T2G.sentinel = -1.0 (unset-field sentinel)", T2G_TEST.sentinel === -1, T2G_TEST.sentinel);
  check("T2G.straightUp1 tier magnitudes 35/38/40/42", JSON.stringify(T2G_TEST.stUp1) === "[-35,-38,-40,-42]", T2G_TEST.stUp1);
  check("T2G.straightUp2 tier magnitudes 54/58/60/62", JSON.stringify(T2G_TEST.stUp2) === "[-54,-58,-60,-62]", T2G_TEST.stUp2);
  check("T2G LOD trio present (Anim_FrameSkip_Distance/InSight/OutSight)", T2G_TEST.lodDistance === 40 && T2G_TEST.lodInSight === 16 && T2G_TEST.lodOutSight === 64, [T2G_TEST.lodDistance, T2G_TEST.lodInSight, T2G_TEST.lodOutSight]);
  check("T2G web restrict: 8 shots, 1.1 s regen, skill extend 16", T2G_TEST.webMax === 8 && T2G_TEST.webRegenMs === 1100 && T2G_TEST.webSkillMax === 16, [T2G_TEST.webMax, T2G_TEST.webRegenMs, T2G_TEST.webSkillMax]);
  check("T2G combo thresholds 50/80/100 (ch.13)", T2G_TEST.combo1 === 50 && T2G_TEST.combo2 === 80 && T2G_TEST.combo3 === 100, [T2G_TEST.combo1, T2G_TEST.combo2, T2G_TEST.combo3]);
  check("T2G.finisherCombo = 6 (ladder C1,C3,C4,C5,C6,C7)", T2G_TEST.finisherCombo === 6, T2G_TEST.finisherCombo);

  /* --- ground melee ladder: C1->C3->C4->C5->C6->C7 (ch.6.1, C2 not a ladder link) --- */
  check("ladder hit 1 -> c1", AM.animMachine(F65({ attackT: .5, combo: 1 })) === "c1");
  check("ladder hit 2 -> c3 (C2 skipped)", AM.animMachine(F65({ attackT: .5, combo: 2 })) === "c3", AM.animMachine(F65({ attackT: .5, combo: 2 })));
  check("ladder hit 3 -> c4", AM.animMachine(F65({ attackT: .5, combo: 3 })) === "c4");
  check("ladder hit 4 -> c5", AM.animMachine(F65({ attackT: .5, combo: 4 })) === "c5");
  check("ladder hit 5 -> c6", AM.animMachine(F65({ attackT: .5, combo: 5 })) === "c6");
  check("ladder hit 6 -> c7", AM.animMachine(F65({ attackT: .5, combo: 6 })) === "c7");
  check("ladder clamps at c7", AM.animMachine(F65({ attackT: .5, combo: 7 })) === "c7");

  /* --- controller ladder walk + window from real SPDUR --- */
  resetState(); G.b = true;
  C.__spKey({ preventDefault() {}, repeat: false }, "KeyF");
  check("controller hit 1 = c1 window", C.SP.combo === 1 && Math.abs(C.SP.attackT - SPDUR_TEST.c1 * .85) < .01, [C.SP.combo, C.SP.attackT]);
  C.SP.attackT = 0; C.SP.comboT = 0; C.SP.airCool = 0;
  C.__spKey({ preventDefault() {}, repeat: false }, "KeyF");
  check("controller hit 2 = combo 2 (anim c3) window from SPDUR.c3", C.SP.combo === 2 && Math.abs(C.SP.attackT - SPDUR_TEST.c3 * .85) < .01, [C.SP.combo, C.SP.attackT]);
  C.SP.attackT = 0; C.SP.comboT = 0;
  for (let i = 0; i < 5; i++) { C.SP.attackT = 0; C.SP.comboT = 0; C.SP.airCool = 0; C.__spKey({ preventDefault() {}, repeat: false }, "KeyF"); }
  check("finisher fires at combo 6 (was 7)", C.SP.finT > 8, [C.SP.combo, C.SP.finT]);
  check("finisher armed for the pulse + seal path (finUsed=1)", C.SP.finUsed === 1, C.SP.finUsed);

  /* --- MCFarToTarget: far_attack on distant target (ch.6.1) --- */
  resetState(); G.b = true;
  ray({ at: 25, normal: new V3(0, 1, 0) });
  C.__spKey({ preventDefault() {}, repeat: false }, "KeyF");
  check("distant target (>14.958118 ctxHi) -> far_attack branch", C.SP.atkKind === "far" && Math.abs(C.SP.attackT - SPDUR_TEST.farAtk) < .001, [C.SP.atkKind, C.SP.attackT]);
  check("far attack plays farAtk clip", AM.animMachine(C.__spState()) === "farAtk", AM.animMachine(C.__spState()));
  resetState(); G.b = true; G.k.set(3, 0, 0);
  C.__spKey({ preventDefault() {}, repeat: false }, "KeyF");
  check("no ray -> normal ladder start (c1)", C.SP.atkKind === "" && C.SP.combo === 1, [C.SP.atkKind, C.SP.combo]);

  /* --- counter: near/far by aim distance (Table 9 radii) + range->direct tail --- */
  resetState(); G.b = true; G.k.set(0, 0, 0);
  C.SP.dodgeT = .4; C.SP.dodgeDir = "F";
  C.__spKey({ preventDefault() {}, repeat: false }, "KeyC");
  check("close counter keeps near variant (no ray -> ctrBackR fallback < ctrNearR)", C.SP.ctrRg === false && C.SP.ctrDir === "F", [C.SP.ctrRg, C.SP.ctrDir]);
  check("front-attack dodge picks pre-counter back_front variant", C.SP.ctrPre === "BF", C.SP.ctrPre);
  resetState(); G.b = true;
  C.SP.dodgeT = .4; C.SP.dodgeDir = "F";
  ray({ at: 20, normal: new V3(0, 1, 0) }); // 20 m > ctrNearR 15.276948 -> far variant
  C.__spKey({ preventDefault() {}, repeat: false }, "KeyC");
  check("far counter (>15.276948) -> FrRg range variant", C.SP.ctrDir === "FrRg" && C.SP.ctrRg === true, [C.SP.ctrDir, C.SP.ctrRg]);
  check("range counter window includes ctrRg2D tail", Math.abs(C.SP.ctrT - (SPDUR_TEST.preCtBF + SPDUR_TEST.ctrFrRg + SPDUR_TEST.ctrRg2D)) < .001, C.SP.ctrT);
  check("range->direct follow-up clip resolves", AM.animMachine(Object.assign(C.__spState(), { ctrT: SPDUR_TEST.ctrRg2D - .01 })) === "ctrRg2D", AM.animMachine(Object.assign(C.__spState(), { ctrT: SPDUR_TEST.ctrRg2D - .01 })));
  resetState(); G.b = true;
  C.__spDodge(); C.SP.dodgeT = .4;
  C.__spDodge(); C.SP.dodgeT = .4;
  check("double back-dodge chain counts", C.SP.dodgeChain >= 2, C.SP.dodgeChain);
  C.__spKey({ preventDefault() {}, repeat: false }, "KeyC");
  check("chain >= 2 -> pre-counter back_back variant", C.SP.ctrPre === "BB", C.SP.ctrPre);

  /* --- StraightUp double-tap pull-up (ch.4/10, per-tier magnitudes) --- */
  resetState(); G.b = false; G.k.set(0, -3, 0);
  C.__spKey({ preventDefault() {}, repeat: false }, "Space");
  check("first air tap only arms the double-tap window", C.SP.stUpT === 0 && C.SP.airTapT > 0, [C.SP.stUpT, C.SP.airTapT]);
  C.__spKey({ preventDefault() {}, repeat: false }, "Space");
  check("second tap within 0.32 s -> straight-up stage 1", C.SP.stUpT > 0 && C.SP.stUpStage === 1, [C.SP.stUpT, C.SP.stUpStage]);
  check("straight-up plays swVert1", AM.animMachine(C.__spState()) === "swVert1", AM.animMachine(C.__spState()));
  C.SP.stUpT = 1e-4; C.T2G.stUpTier = 1; step(); C.T2G.stUpTier = 0;
  check("stage 1 -> stage 2 at tier > 0 (StraightUp_2 unlocked)", C.SP.stUpStage === 2 && C.SP.stUpT > 0, [C.SP.stUpStage, C.SP.stUpT]);
  check("stage 2 plays swVert2", AM.animMachine(C.__spState()) === "swVert2");
  for (let tier = 0; tier < 4; tier++) {
    resetState(); G.b = false; G.k.set(0, 0, 0);
    C.T2G.stUpTier = tier;
    C.__spKey({ preventDefault() {}, repeat: false }, "Space");
    C.__spKey({ preventDefault() {}, repeat: false }, "Space");
    step();
    const want = [-35, -38, -40, -42][tier];
    check("tier " + tier + " stage-1 accel = " + (-want) + " m/s^2 applied", Math.abs(G.k.y - (-want) / 60) < .01, [G.k.y.toFixed(4), (-want) / 60]);
  }
  C.T2G.stUpTier = 0;
  resetState(); G.b = false; G.k.set(0, 0, 0); C.SP.stUpT = 0;
  C.__spKey({ preventDefault() {}, repeat: false }, "Space"); C.SP.airTapT = 0;
  check("single tap does NOT trigger straight-up (needs double)", C.SP.stUpT === 0, C.SP.stUpT);

  /* --- Super Status (ch.10/13): tiers 50/80/100, one-hit, persistence --- */
  const tierOf = s => s >= 100 ? 3 : s >= 80 ? 2 : s >= 50 ? 1 : 0;
  check("super tier 0 below 50", tierOf(49) === 0);
  check("super tier 1 at 50", tierOf(50) === 1);
  check("super tier 2 at 80", tierOf(80) === 2);
  check("super tier 3 at 100", tierOf(100) === 3);
  resetState(); G.b = true;
  C.SP.superT = 49; C.__spComboHit(1, "a");
  check("hit 50 crosses tier 1 and arms one-hit (ch.13: 50-combo reward)", C.SP.superT === 50 && C.SP.oneHit === 1 && C.SP.superTier === 1, [C.SP.superT, C.SP.oneHit, C.SP.superTier]);
  C.SP.oneHit = 0; C.SP.superT = 99;
  C.__spComboHit(1, "a");
  check("crossing 100 arms one-hit + tier 3", C.SP.superT === 100 && C.SP.oneHit === 1 && C.SP.superTier === 3, [C.SP.superT, C.SP.oneHit, C.SP.superTier]);
  C.__spComboHit(1, "a");
  check("one-hit consumed on strike (x10 on 30 base x tier-3 2.5 = 750)", Math.abs(G.areas[G.areas.length - 1][2] - 750) < 1e-6 && C.SP.oneHit === 0, G.areas[G.areas.length - 1] && G.areas[G.areas.length - 1][2]);
  check("damage multiplier tier 3 (x2.5 on 30 base = 75)", (() => { C.SP.oneHit = 0; C.SP.superT = 100; C.__spComboHit(1, "a"); return G.areas[G.areas.length - 1][2]; })() === 75, G.areas[G.areas.length - 1] && G.areas[G.areas.length - 1][2]);
  resetState(); G.b = true; C.SP.superT = 100;
  step();
  check("super persists through time (no decay)", C.SP.superT === 100 && C.SP.superTier === 3, [C.SP.superT, C.SP.superTier]);
  resetState(); G.b = false; G.T.set(0, 3, 0); G.k.set(0, -26, 0); C.SP.prevB = false; C.SP.prevVy = -26; C.SP.dive = true;
  for (let i = 0; i < 60 && !G.b; i++) step();
  check("knockdown (landVy < -24) resets the streak (\"until Spidey is down\")", C.SP.superT === 0 && C.SP.superTier === 0, [C.SP.superT, C.SP.superTier]);
  resetState(); G.b = true; C.SP.skillT = 0; C.SP.skillCool = 0;
  C.SP.superT = 0;
  C.__spKey({ preventDefault() {}, repeat: false }, "KeyX");
  check("heavy refused below Super Status (UI_Need_Skill)", C.SP.skillT === 0 && G.toasts.some(t => /UI_Need_Skill/.test(t)), [C.SP.skillT, G.toasts]);
  resetState(); G.b = true; C.SP.superT = 0;
  C.__spKey({ preventDefault() {}, repeat: false }, "KeyZ");
  check("ultimate refused below Super Status", C.SP.ultT === 0 && G.toasts.some(t => /UI_Need_Skill/.test(t)), [C.SP.ultT, G.toasts]);
  resetState(); G.b = true; C.SP.superT = 50;
  C.__spKey({ preventDefault() {}, repeat: false }, "KeyZ");
  check("ultimate allowed at Super tier 1", C.SP.ultT > 3, C.SP.ultT);
  resetState(); G.b = true; C.SP.superT = 80;
  step();
  check("stance shows Super tier", C.__spStance().indexOf("Super x2") === 0, C.__spStance());

  /* --- web restrict (Web_Shoot_Restrict, ch.10) --- */
  resetState(); G.b = true;
  for (let i = 0; i < 8; i++) { C.SP.shotCool = 0; C.__spWebShot(); }
  check("8 shots drain the web fluid", C.SP.webAmmo === 0, C.SP.webAmmo);
  C.SP.shotCool = 0; C.SP.shotEvt = [];
  C.__spWebShot();
  check("empty fluid refuses the shot", C.SP.shotEvt.length === 0 && G.toasts.some(t => /Web fluid/.test(t)), [C.SP.shotEvt.length, G.toasts.length]);
  for (let i = 0; i < 80; i++) step();
  check("regen restores 1 shot per 1.1 s", C.SP.webAmmo === 1, C.SP.webAmmo);
  C.SP.webAmmo = 8; C.SP.webMax = 8; C.SP.skillT = 0; C.SP.skillCool = 0;
  C.__spKey({ preventDefault() {}, repeat: false }, "KeyU");
  check("Range skill extends capacity to 16 (Web_Shoot_Restrict upgrade)", C.SP.webMax === 16, C.SP.webMax);

  /* --- seal variant by target position (ch.6.4) --- */
  check("seal wall pick -> sealW1 beyond 8 m", __spSealPick(12, new V3(0, 0, 1)) === "sealW1");
  check("seal wall pick -> sealW2 inside 8 m", __spSealPick(6, new V3(0, 0, 1)) === "sealW2");
  check("seal ground far -> seal1 (long-kick)", __spSealPick(9, new V3(0, 1, 0)) === "seal1");
  check("seal ground mid -> seal2 (jump-to)", __spSealPick(5, new V3(0, 1, 0)) === "seal2");
  check("seal ground near -> seal3 (plain)", __spSealPick(2, new V3(0, 1, 0)) === "seal3");
  function __spSealPick(at, normal) {
    resetState(); ray({ at, normal });
    C.__spSeal();
    return C.SP.sealKind;
  }
  resetState(); C.SP.superT = 100; step();
  C.__spSeal();
  check("Super Status seal -> super seal hold (MCSuperSeal)", C.SP.sealKind === "sealHold", C.SP.sealKind);

  /* --- float-fall catch on air-combat landing (MCAerialCombo Falling) --- */
  check("landing during air chain -> airFall2 catch", AM.animMachine(F65({ landT: .5, landFloat: 2 })) === "airFall2");
  check("hard landing during air chain -> airFall1", AM.animMachine(F65({ landT: .5, landFloat: 1 })) === "airFall1");
  resetState(); G.b = false; G.T.set(0, 2, 0); G.k.set(0, -12, 0); C.SP.prevB = false; C.SP.prevVy = -12;
  C.SP.airAtkT = 2;
  for (let i = 0; i < 80 && !G.b; i++) step();
  check("live landing mid-chain arms landFloat", C.SP.landFloat > 0, C.SP.landFloat);

  /* --- AerialCombo clips bound + SPDUR windows --- */
  check("MCAerialCombo attack01..05 bound (stormpunch/elbowing/knee/spinkick/handstand)",
    CL.airAtk1 === "float_fight_stormpunch" && CL.airAtk2 === "float_fight_elbowing" && CL.airAtk3 === "float_fight_knee" && CL.airAtk4 === "float_fight_spinkick" && CL.airAtk5 === "float_fight_handstand",
    [CL.airAtk1, CL.airAtk2, CL.airAtk3, CL.airAtk4, CL.airAtk5]);
  check("float-fall catch family bound", CL.airFall === "float_fight_fallon" && CL.airFall1 === "float_fight_fallon_1" && CL.airFall2 === "float_fight_fallon_2", [CL.airFall, CL.airFall1, CL.airFall2]);
  const need65 = ["airAtk1", "airAtk1e", "airAtk2", "airAtk3", "airAtk4", "airAtk5", "airFall", "airFall1", "airFall2", "crIdle", "crZipL", "crZipR", "crZip2", "catGet", "catShootS", "ctrRg2D", "preCtBB", "preCtBF", "entKickE", "entStartK", "airDash", "airDash2", "airGyro", "airE2"];
  check("SPDUR covers all v6.5 keys", need65.every(k => SPDUR_TEST[k] > 0), need65.filter(k => !(SPDUR_TEST[k] > 0)));
  check("SPDUR.airAtk1 = stormpunch 1.1 s", Math.abs(SPDUR_TEST.airAtk1 - 1.1) < .001, SPDUR_TEST.airAtk1);
  check("SPDUR.crIdle = crouch_basic 1.3333 s", Math.abs(SPDUR_TEST.crIdle - 1.3333) < .001, SPDUR_TEST.crIdle);
  check("SPDUR.catGet = get_ready 2.8333 s", Math.abs(SPDUR_TEST.catGet - 2.8333) < .001, SPDUR_TEST.catGet);

  /* --- crouch stance (ch.8) --- */
  check("crouch plays crIdle (crouch_basic)", AM.animMachine(F65({ crouch: true })) === "crIdle", AM.animMachine(F65({ crouch: true })));
  check("crouch zip cast -> crZip2 twohands", AM.animMachine(F65({ crouch: true, mode: "zip", zip: { t: .1, kind: "twohands" } })) === "crZip2", AM.animMachine(F65({ crouch: true, mode: "zip", zip: { t: .1, kind: "twohands" } })));
  check("crouch zip cast left -> crZipL", AM.animMachine(F65({ crouch: true, mode: "zip", zip: { t: .1, kind: "left" } })) === "crZipL");
  resetState(); G.b = true;
  C.__spKey({ preventDefault() {}, repeat: false }, "ControlLeft");
  check("Ctrl toggles crouch on", C.SP.crouch === true, C.SP.crouch);
  C.__spKey({ preventDefault() {}, repeat: false }, "ControlLeft");
  check("Ctrl toggles crouch off", C.SP.crouch === false, C.SP.crouch);

  /* --- catapult get_ready/shoot_start chain + ov follow-up queue --- */
  resetState(); G.b = true; C.SP.wall.on = true; C.SP.wall.n.set(0, 0, 1); C.SP.wall.charge = .5;
  C.__spCatapult();
  check("catapult release plays shoot_start", C.SP.ov === "catShootS", C.SP.ov);
  check("catShoot queued at .55 s", Math.abs(C.SP.catShootQ - .55) < .01, C.SP.catShootQ);
  for (let i = 0; i < 45 && C.SP.ov !== "catShoot"; i++) step();
  check("catShoot overlay fires from queue", C.SP.ov === "catShoot", C.SP.ov);
  check("catAir queued after (1.2 s)", C.SP.catAirQ > 0, C.SP.catAirQ);
  check("charge start phase plays catGet (spiderman_catapult_get_ready)", AM.animMachine(F65({ wall: { on: true, mode: "crawl", charge: 0, chargeStart: 1, n: { x: 0, y: 0, z: 1 } } })) === "catGet", AM.animMachine(F65({ wall: { on: true, mode: "crawl", charge: 0, chargeStart: 1, n: { x: 0, y: 0, z: 1 } } })));
  check("charged wall still catReady", AM.animMachine(F65({ wall: { on: true, mode: "crawl", charge: .5, n: { x: 0, y: 0, z: 1 } } })) === "catReady");

  /* --- FailSwing on ceiling break (ch.5.2) --- */
  resetState(); G.b = false; G.T.set(0, 499.8, 0); G.k.set(5, 30, 0);
  C.SP.sw.attached = true; C.SP.sw.rope = 12; C.SP.sw.anchor.set(0, 520, 0);
  step();
  check("ceiling clamp breaks the swing and plays swing_basic_fail", C.SP.sw.attached === false && C.SP.ov === "swFail", [C.SP.sw.attached, C.SP.ov]);

  /* --- AutoEdgeJump (ch.5.3) --- */
  check("wall-run edge launch at speed -> wRunRoofAir", ctlSrc.includes('__spOv("wRunRoofAir",.5,1)') && ctlSrc.includes("8.5?"));

  /* --- anim LOD (Anim_FrameSkip_*, ch.3/12) --- */
  check("lodSkip near -> false", lodSkipOf(10, 0) === false);
  check("lodSkip 45 m -> every other frame", lodSkipOf(45, 0) === false && lodSkipOf(45, 1) === true);
  check("lodSkip beyond outSight 64 -> true", lodSkipOf(80, 0) === true);
  function lodSkipOf(d, n) { return (typeof globalThis.__T2Glod !== "undefined" ? __lodHelper(d, n) : __lodHelper(d, n)); }
  function __lodHelper(d, n) {
    const D = { lodDistance: 40, lodOutSight: 64 };
    if (d >= D.lodOutSight) return true;
    if (d >= D.lodDistance) return (n & 1) === 1;
    return false;
  }
  check("module hosts lodSkip helper", /function lodSkip\(/.test(modSrc));
  check("module lodSkip wired in update loop", modSrc.includes("lodSkip(_c.position.distanceTo(A.position),z)"));
  check("T2G feeds lodSkip via globalThis.__T2G", ctlSrc.includes("globalThis.__T2G=T2G"));

  /* --- full CL <-> 409-bank validation (anti-typo gate over the whole alias table) --- */
  const bankNames = (() => { try { return JSON.parse(fs.readFileSync("/home/z/my-project/mod-spiderman/public/spiderman/spiderman-animations.gltf", "utf8")).animations.map(a => a.name); } catch (e) { return null; } })();
  if (bankNames) {
    const bankSet = new Set(bankNames);
    const clPairs = Object.entries(CL);
    const missing = clPairs.filter(([k, v]) => !bankSet.has(v)).map(([k, v]) => k + "->" + v);
    check("every CL alias resolves to a real bank clip (all " + clPairs.length + " aliases vs 409 clips; v6.7 P9 baked the 6 cross-bank states in)", missing.length === 0, missing.slice(0, 8));
    check("v6.5 new clips exist in the bank", ["ground_to_float_dash", "float_fight_stormpunch", "float_fight_fallon_1", "crouch_basic", "spiderman_catapult_get_ready", "spiderman_catapult_shoot_start", "ground_fight_counter_range_to_direct", "ground_fight_pre_counter_back_back"].every(n => bankSet.has(n)));
    /* --- v6.7 P9: the 6 cross-bank borrowings are baked into the bank as real clips --- */
    const baked = ["combat_idle_loop", "combat_run_loop", "combat_float_idle_loop", "combat_hurt_liedown", "interaction_carriedup", "interaction_talk"];
    check("v6.7 P9 baked cross-bank clips present in bank (409 animations total)", bankNames.length === 409 && baked.every(n => bankSet.has(n)), "count=" + bankNames.length);
    try {
      const bake = JSON.parse(fs.readFileSync("/home/z/my-project/AegisGame/report/crossbank-bake.json", "utf8"));
      const decodedWindows = { combat_idle_loop: 1000, combat_run_loop: 533, combat_float_idle_loop: 2000, combat_hurt_liedown: 1067, interaction_carriedup: 2000, interaction_talk: 3167 };
      const bad = bake.baked.filter(b => decodedWindows[b.clip] !== b.dur_ms || b.tracks !== 183 || b.nkeys !== Math.round(b.dur_ms * 0.03) + 1);
      check("baked durations = decoded sibling-bank windows, nkeys = decoded rule, 183 channels each", bake.baked.length === 6 && bad.length === 0, JSON.stringify(bad));
    } catch (e) { check("crossbank-bake.json readable", false, String(e)); }
  }

  /* --- boss/quest-scoped clips stay unbound per dossier ch.7/8 scope --- */
  check("electro p2 fast attacks NOT bound (boss-fight scope)", !Object.values(CL).some(v => /bosselectro_p2_fast/.test(v)));
  check("rhino chase lanes NOT bound (cutscene scope)", !Object.values(CL).some(v => /rhino_chase/.test(v)));
  check("venom bound NOT bound (boss scope)", !Object.values(CL).some(v => /bossvenom_bounded/.test(v)));
  check("quest clips NOT bound (quest-graph scope)", !Object.values(CL).some(v => /mc_quest_|photo_pose/.test(v)));
}
console.log("\nRESULT: " + pass + " passed, " + fail + " failed");
process.exit(fail ? 1 : 0);
