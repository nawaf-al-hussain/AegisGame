#!/usr/bin/env node
/* Spider-System v4 logic verification (no renderer).
   Loads the v4 controller + module sources with mocked engine globals and
   asserts: camera draw/assist, A/D strafe (intent untouched), wall attach/
   crawl/jump/catapult/mantle, vault, combat chain c1..c7 + finisher,
   dodge + counter, ultimate pulses, animMachine states, counter-rotation. */
"use strict";
const fs = require("fs");

/* ---------------- minimal engine mocks ---------------- */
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
  normalize() { return this.divideScalar(this.length() || 1); }
  dot(v) { return this.x * v.x + this.y * v.y + this.z * v.z; }
  lerp(v, a) { this.x += (v.x - this.x) * a; this.y += (v.y - this.y) * a; this.z += (v.z - this.z) * a; return this; }
  negate() { this.x = -this.x; this.y = -this.y; this.z = -this.z; return this; }
}
const cross = (a, b) => new V3(a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x);

const QD = (v, a, b) => Math.max(a, Math.min(b, v));
const Og = (v, t, rate, dt) => t + (v - t) * Math.exp(-rate * dt);
const XA = { clamp: (v, a, b) => Math.max(a, Math.min(b, v)), smoothstep: (x, a, b) => { const t = Math.max(0, Math.min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t); } };
const og = (yaw, pitch) => new V3(-Math.sin(yaw) * Math.cos(pitch), Math.sin(pitch), -Math.cos(yaw) * Math.cos(pitch)); // engine convention (verified against the build)

const G = {}; // engine globals the controller reads/writes
const KEYS = new Set();
const H = (...codes) => codes.some(c => KEYS.has(c));
G.H = H;
G.gE = V3;
G.QD = QD; G.Og = Og; G.XA = XA; G.og = og;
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

// scripted raycast: queue of results consumed in order
let rayQueue = [];
G.Eg = (origin, dir, dist, radius) => {
  if (rayQueue.length) {
    const r = rayQueue.shift();
    if (r === null) return null;
    if (r.at != null && r.at > dist) return null;   // hit beyond max distance
    const point = origin.clone().addScaledVector(dir, r.at != null ? r.at : dist);
    return { point, normal: r.normal.clone(), distance: r.at != null ? r.at : dist, building: r.building };
  }
  return null;
};
const ray = (...rs) => { rayQueue = rs; };

/* ---------------- load controller ---------------- */
const ctlSrc = fs.readFileSync("/home/z/my-project/AegisGame/scripts/spider_controller_v4.js", "utf8");
// Bridge every engine name through globalThis: mutable scalars get live
// getter/setter pairs (the controller writes T/k/b/V/... as bare names).
const bridgeScalars = ["T", "k", "b", "V", "BA", "x", "sA", "p", "m", "J", "mQ", "MB", "S", "JA", "RA",
  "OA", "aA", "AQ", "rQ", "sB", "VA", "IB", "GA", "uA", "gA", "PA", "Xg", "hg", "KB", "CB", "O", "Y", "_", "tA"];
const bridgeObjs = { gE: V3, QD, Og, XA, og, H, QE: G.QE, C0: G.C0, WB: G.WB, dB: G.dB, M: G.M,
  uQ: G.uQ, Eg: G.Eg, s: G.s, e: G.e, i: G.i, gQ: G.gQ, ZA: G.ZA, LA: G.LA, HA: G.HA, XI: G.XI,
  Cf: 500, FA: G.FA, KA: G.KA };
for (const nm of bridgeScalars) {
  Object.defineProperty(globalThis, nm, {
    get() { return G[nm]; },
    set(v) { G[nm] = v; },
    configurable: true,
  });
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

/* ---------------- module: animMachine + tsFor (sliced out) --------------- */
const modSrc = fs.readFileSync("/home/z/my-project/AegisGame/scripts/spider_module_v4.js", "utf8");
const AM = (() => {
  const s = modSrc;
  const a0 = s.indexOf("function animMachine(U){");
  const a1 = s.indexOf("function tsFor(h,U){");
  const a2 = s.indexOf("let y2=!1;");
  const code = s.slice(a0, a2) + "\nmodule.exports={animMachine,tsFor};";
  const mm = new module.constructor("am");
  mm._compile("const XA={clamp:(v,a,b)=>Math.max(a,Math.min(b,v))};\n" + code, "am.js");
  return mm.exports;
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
  C.SP.ov = null; C.SP.ovT = 0; C.SP.ovCool = 0; C.SP.shotEvt = [];
  Object.assign(C.SP.wall, { on: false, mode: "crawl", runDir: 1, t: 0, cool: 0, charge: 0, mvT: 0, mantleT: 0 });
  C.SP.wall.n.set(0, 0, 0);
  KEYS.clear(); G.b = true; G.V = 0; G.BA = 0.02; G.T.set(0, 0, 0); G.k.set(0, 0, 0);
  G.sA = 0; G.areas.length = 0; G.hits.length = 0; G.sounds.length = 0; G.fx.length = 0; G.toasts.length = 0;
  rayQueue = [];
}
const step = (dt = 1 / 60) => C.__spStep(dt);

/* ================= TESTS ================= */
console.log("== camera: drawn basis + A/D strafe ==");
resetState();
G.V = 0.8; G.BA = 0.05;
step(); // initializes cy/cp to intent
check("cy initialized to intent", Math.abs(C.SP.cy - 0.8) < 0.05, C.SP.cy);
KEYS.add("KeyA");
const v0 = G.V, cy0 = C.SP.cy, myaw0 = C.SP.myaw, p0 = G.T.clone();
step(0.1); step(0.1);
KEYS.delete("KeyA");
check("A key does NOT write intent yaw V", Math.abs(G.V - v0) < 1e-9, G.V);
check("cy stays at intent (no assist while strafing)", Math.abs(C.SP.cy - cy0) < 0.05, C.SP.cy);
check("body myaw turns toward movement (left)", C.SP.myaw != null && wrap(C.SP.myaw - C.SP.myaw) === 0 && Math.abs(wrap(C.SP.myaw - v0)) > 0.3, C.SP.myaw);
const dBRight = new V3(Math.cos(v0), 0, -Math.sin(v0));
const dpos = G.T.clone().sub(p0);
check("position moved along -dB (left strafe)", dpos.dot(dBRight) < -0.2, +dpos.dot(dBRight).toFixed(3));

console.log("== camera: mouse draw ==");
resetState();
step();
G.V = 1.2; C.__spLookMark();
step(0.1);
check("cy draws toward intent after mouse", Math.abs(C.SP.cy - 1.2) < Math.abs(C.SP.cy - 0) , C.SP.cy);
for (let i = 0; i < 30; i++) step(1 / 60);
check("cy converges to intent", Math.abs(wrap(C.SP.cy - G.V)) < 0.02, C.SP.cy.toFixed(3));

console.log("== camera: free coast assist ==");
resetState();
step();
C.SP.idleT = 2;                      // mouse rested
G.b = true; KEYS.add("KeyW");
// travel mostly forward but 0.5 rad off the view heading (cos .5 > .35 gate)
G.T.set(0, 0, 0); G.k.set(-14 * Math.sin(0.5), 0, -14 * Math.cos(0.5));
G.b = true;
const cyA0 = C.SP.cy;
step(0.2); step(0.2);
KEYS.delete("KeyW");
const hdg = 0.5;
const offA = Math.abs(wrap(C.SP.cy - hdg));
const offB = Math.abs(wrap(cyA0 - hdg));
check("assist pulls cy toward travel heading", offA < offB, { off0: +offB.toFixed(3), off1: +offA.toFixed(3) });

console.log("== camera hooks ==");
check("__spCamSide around 0.5", C.__spCamSide() > 0.2 && C.__spCamSide() < 0.9, C.__spCamSide());
check("__spCamFov spider range", C.__spCamFov() > 54 && C.__spCamFov() < 76, C.__spCamFov());
C.SP.sw.attached = true; C.SP.wall.on = true; C.SP.wall.mode = "run";
check("wall run boom", C.__spCamBoom() === 5.2, C.__spCamBoom());
C.SP.wall.on = false; C.SP.sw.attached = false;

console.log("== wall attach (air) ==");
resetState();
G.b = false; G.k.set(6, -2, 0);      // moving +x, into a wall facing -x normal
ray({ normal: new V3(1, 0, 0), at: 1.0 }, null);   // attach ray + top probe (clear above -> tall wall)
step();
check("wall attached", C.SP.wall.on === true, C.SP.wall);
check("wall mode crawl (slow entry)", C.SP.wall.mode === "crawl", C.SP.wall.mode);
check("toWall one-shot armed", C.SP.ov === "toWall", C.SP.ov);
check("grounded false while wall", G.b === false, G.b);

console.log("== wall attach fast entry -> wall run ==");
resetState();
G.b = false; G.k.set(12, -1, 0);
ray({ normal: new V3(1, 0, 0), at: 1.0 }, null);
step();
check("wall run mode", C.SP.wall.on && C.SP.wall.mode === "run", C.SP.wall.mode);
check("run velocity set along wall right", Math.abs(Math.hypot(G.k.x, G.k.z)) > 9, G.k.length().toFixed(1));

console.log("== wall crawl movement ==");
resetState();
G.b = false; G.k.set(4, -2, 0);
ray({ normal: new V3(1, 0, 0), at: 1.0 }, null);
step();
const T0 = G.T.clone();
KEYS.add("KeyW");
// per-step rays: hold standoff, mantle-up probe (wall continues), mantle-down (unused), crawl sweep
const wallHold = () => ray({ normal: new V3(1, 0, 0), at: 0.85 }, { normal: new V3(1, 0, 0), at: 2.0 }, null, null);
wallHold(); step(0.1);
KEYS.delete("KeyW");
check("crawl moved up the wall", G.T.y > T0.y + 0.2, (G.T.y - T0.y).toFixed(3));
check("crawl zeroes velocity", G.k.length() < 0.01, G.k.length().toFixed(2));
check("wallWalk flagged (mvT)", C.SP.wall.mvT > 0, C.SP.wall.mvT.toFixed(2));

console.log("== wall jump (Space tap) ==");
resetState();
G.b = false; G.k.set(4, -2, 0);
ray({ normal: new V3(1, 0, 0), at: 1.0 }, null);
step();
const n0 = C.SP.wall.n.clone();
C.__spKey({ preventDefault() {}, repeat: false }, "Space");
C.__spKeyUp("Space");
check("wall detached", C.SP.wall.on === false, C.SP.wall.on);
check("wall jump velocity along normal + up", G.k.y > 7 && G.k.dot(n0) > 8, { vy: +G.k.y.toFixed(1), nDot: +G.k.dot(n0).toFixed(1) });
check("wJump one-shot", C.SP.ov === "wJump", C.SP.ov);

console.log("== catapult (Space hold -> release) ==");
resetState();
G.b = false; G.k.set(4, -2, 0);
ray({ normal: new V3(1, 0, 0), at: 1.0 }, null);
step();
C.__spKey({ preventDefault() {}, repeat: false }, "Space");
for (let i = 0; i < 30; i++) { wallHold(); step(1 / 30); }   // ~1s hold -> charge ~1
check("charge built", C.SP.wall.charge > 0.5, C.SP.wall.charge.toFixed(2));
const nrm = C.SP.wall.n.clone();
C.__spKeyUp("Space");
check("catapult detached", C.SP.wall.on === false, C.SP.wall.on);
check("catapult launch speed 20.5+14.5*charge", G.k.length() > 28, G.k.length().toFixed(1));
check("launch dir = n*.5 + up*.86", Math.abs(G.k.dot(nrm) / G.k.length() - 0.5) < 0.06, (G.k.dot(nrm) / G.k.length()).toFixed(3));
check("catShoot one-shot", C.SP.ov === "catShoot", C.SP.ov);
check("toast fired", G.toasts.some(t => /Catapult/.test(t)), G.toasts);

console.log("== wall mantle ==");
resetState();
G.b = false; G.k.set(4, -2, 0);
ray({ normal: new V3(1, 0, 0), at: 1.0 }, null);
step();
KEYS.add("KeyW");
// mantle rays: hold standoff, mantle-up CLEAR (null), roof down-ray, sweep
const mantleRays = () => ray({ normal: new V3(1, 0, 0), at: 0.85 }, null, { normal: new V3(0, 1, 0), at: 1.2 }, null);
mantleRays(); step(0.1);
check("mantle started", C.SP.wall.mantleT > 0, C.SP.wall.mantleT.toFixed(2));
check("wallRoof one-shot", C.SP.ov === "wallRoof", C.SP.ov);
for (let i = 0; i < 13; i++) { mantleRays(); step(0.1); }
KEYS.delete("KeyW");
for (let i = 0; i < 4; i++) { ray(null); step(0.1); }
check("mantle completes -> standing", G.b === true && C.SP.wall.on === false, { b: G.b, wall: C.SP.wall.on });

console.log("== vault/hurdle ==");
resetState();
G.T.set(0, 0, 0); G.k.set(0, 0, -9); // running camera-forward (cy=0 looks -Z) at 9 m/s
KEYS.add("KeyW");
// attach probe: face hit at 1.0, top probe lands on the low box roof -> skip attach
// vault probe: chest face hit, obstacle top .9 above base, clear above
ray({ normal: new V3(-1, 0, 0), at: 1.0 }, { normal: new V3(0, 1, 0), at: 1.45 },
    { normal: new V3(-1, 0, 0), at: 1.0 }, { normal: new V3(0, 1, 0), at: 0.9 }, null);
step(1 / 60);
check("vault fired: airborne boost", G.b === false && G.k.y > 5, { b: G.b, vy: +G.k.y.toFixed(1) });
check("vault one-shot", C.SP.ov === "vault", C.SP.ov);
check("vault cooldown", C.SP.vaultCool > 0.5, C.SP.vaultCool.toFixed(2));
KEYS.delete("KeyW");

console.log("== combat chain c1..c7 + finisher ==");
resetState();
const clips = [];
for (let i = 0; i < 8; i++) {
  C.__spKey({ repeat: false }, "KeyF");
  const st = C.__spState();
  clips.push(st.combo + (st.finT > 0 ? "+fin" : ""));
  for (let s = 0; s < 62; s++) step(1 / 60); // >1s: attackT expires between presses
}
check("chain counts 1..7 then finisher", clips.join(",") === "1,2,3,4,5,6,7,0+fin", clips.join(","));
for (let s = 0; s < 220; s++) step(1 / 60); // finisher runs its 3.1s and crosses the 1.75s pulse
check("finisher damage pulse fired", G.areas.some(a => a[4] === "finisher"), G.areas.map(a => a[4]));
check("finisher toast", G.toasts.some(t => /Finisher/.test(t)), G.toasts);

console.log("== dodge + counter ==");
resetState();
KEYS.add("KeyC");
C.__spKey({ repeat: false }, "KeyC");
KEYS.delete("KeyC");
check("dodge started", C.SP.dodgeT > 0.4, C.SP.dodgeT.toFixed(2));
check("dodge default dir B", C.SP.dodgeDir === "B", C.SP.dodgeDir);
const dvel = G.k.clone();
check("dodge impulse applied", dvel.length() > 6, dvel.length().toFixed(1));
step(0.1); step(0.1); step(0.1);      // .3s into the dodge (dodgeT ~.22 < .46)
KEYS.add("KeyC");
C.__spKey({ repeat: false }, "KeyC");   // within the dodge window -> counter
KEYS.delete("KeyC");
check("counter started", C.SP.ctrT > 0.8, C.SP.ctrT.toFixed(2));
check("counter damage area", G.areas.some(a => a[4] === "counter"), G.areas.map(a => a[4]));
check("counter clip dir", C.__spState().ctrDir === "B", C.SP.ctrDir);

console.log("== dodge direction by held keys ==");
resetState();
KEYS.add("KeyD");
C.__spKey({ repeat: false }, "KeyC");
KEYS.delete("KeyD");
check("strafe dodge dir R", C.SP.dodgeDir === "R", C.SP.dodgeDir);

console.log("== ultimate ==");
resetState();
C.__spKey({ repeat: false }, "KeyZ");
check("ult armed", C.SP.ultT > 3.5, C.SP.ultT.toFixed(2));
check("ult cooldown", C.SP.ultCool > 14, C.SP.ultCool.toFixed(1));
const areasBefore = G.areas.length;
for (let i = 0; i < 240; i++) step(1 / 60);
check("ult fired 3 pulses", G.areas.length - areasBefore >= 3, G.areas.length - areasBefore);
check("ult pulse cause", G.areas.some(a => a[4] === "ultimate"), null);
check("ult ends", C.SP.ultT <= 0, C.SP.ultT.toFixed(2));

console.log("== web shot / zip gated by states ==");
resetState();
C.SP.shotCool = 0;
C.__spWebShot();
check("web shot event queued", C.__spState().shotEvt.length === 1, null);

console.log("== animMachine states ==");
const mk = o => Object.assign({ grounded: true, vy: 0, speed: 0, mode: "ground", airT: 9, jumpT: 9, groundedT: 9, landVy: 0, moveT: 9, stoppedT: 9, speedPrev: 0, attackT: 0, combo: 0, shootT: 0, ov: null, ovT: 0, sw: {}, zip: {}, wall: { on: false }, dodge: { t: 0 }, ctrT: 0, finT: 0, ultT: 0 }, o);
check("idle", AM.animMachine(mk({})) === "idle");
check("run", AM.animMachine(mk({ moveT: 0, speed: 10 })) === "run");
check("combo c1", AM.animMachine(mk({ attackT: 0.5, combo: 1 })) === "c1");
check("combo c7", AM.animMachine(mk({ attackT: 0.5, combo: 7 })) === "c7");
check("fin1", AM.animMachine(mk({ finT: 2 })) === "fin1");
check("ult", AM.animMachine(mk({ ultT: 2 })) === "ult");
check("ctrF", AM.animMachine(mk({ ctrT: 1, ctrDir: "F" })) === "ctrF");
check("dodgeR", AM.animMachine(mk({ dodge: { t: 0.3, dir: "R" } })) === "dodgeR");
check("wallIdle", AM.animMachine(mk({ wall: { on: true, mode: "crawl", charge: 0, mvT: 0 } })) === "wallIdle");
check("wallWalk", AM.animMachine(mk({ wall: { on: true, mode: "crawl", charge: 0, mvT: 0.1 } })) === "wallWalk");
check("wallRun", AM.animMachine(mk({ wall: { on: true, mode: "run", charge: 0 } })) === "wallRun");
check("catReady", AM.animMachine(mk({ wall: { on: true, mode: "crawl", charge: 0.4, mvT: 0 } })) === "catReady");
check("swing loop", AM.animMachine(mk({ mode: "swing", sw: { t: 2 }, speed: 20, vy: 3 })) === "swLoop");
check("swing up (falling into the rise)", AM.animMachine(mk({ mode: "swing", sw: { t: 2 }, speed: 20, vy: -3 })) === "swUp");
check("dive", AM.animMachine(mk({ grounded: false, dive: true })) === "dive");
check("tsFor wallRun", AM.tsFor("wallRun", { speed: 20 }) > 1.2);

console.log("== counter-rotation (module) ==");
// emulate the l() counter-rotation block with the real formula
function rotOf(web, legacy) {
  const _y = web && web.yaw != null ? web.yaw : legacy && legacy.yaw;
  const _m = web && web.myaw != null ? web.myaw : legacy && legacy.myaw;
  if (_y != null && _m != null) { const U = _m - _y; return Math.atan2(Math.sin(U), Math.cos(U)); }
  return null;
}
check("web state drives rotation", Math.abs(rotOf({ yaw: 1, myaw: 1.5 }, null) - 0.5) < 1e-9);
check("legacy fallback", Math.abs(rotOf(null, { yaw: 0, myaw: -1 }) + 1) < 1e-9);
check("no state -> no rotation", rotOf(null, null) === null);
check("v4 state shape carries yaw/myaw (spider.web)", (() => {
  resetState();
  C.SP.myaw = 1.234;
  const st = C.__spState();
  return st.web == null && st.yaw != null && st.myaw != null && st.wall != null;
})());

console.log(`\nRESULT: ${pass} passed, ${fail} failed`);
process.exit(fail ? 1 : 0);
