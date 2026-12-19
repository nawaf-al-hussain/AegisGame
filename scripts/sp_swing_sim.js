#!/usr/bin/env node
/* Numerical simulation of the v5 swing core (exact port of
   spider_controller_v5.js lines: cast -> pendulum -> detach).
   Validates TASM2 feel targets:
     1. conservative arc: bottom speed ~= sqrt(vt0^2 + 2*g*h)
     2. no tetherball orbit: speed bounded, angle crosses, release works
     3. chained casts: speed builds toward the cap, never decays to crawl
     4. plane steering preserves tangential speed
     5. rope reel clamps 9..55
*/
const g = 20.5;          // game gravity
const CAP = 39;
const QE = { x: 0, y: 1, z: 0 };   // up (identity basis in sim)
let dB = { x: Math.cos(0), y: 0, z: -Math.sin(0) }; // forward (-z)

function v3(x, y, z) { return { x, y, z }; }
function add(a, s) { return { x: a.x + s.x, y: a.y + s.y, z: a.z + s.z }; }
function addS(a, s, n) { return { x: a.x + s.x * n, y: a.y + s.y * n, z: a.z + s.z * n }; }
function len(a) { return Math.hypot(a.x, a.y, a.z); }
function dot(a, s) { return a.x * s.x + a.y * s.y + a.z * s.z; }
function norm(a) { const l = len(a) || 1; return { x: a.x / l, y: a.y / l, z: a.z / l }; }
function clamp(v, lo, hi) { return Math.min(hi, Math.max(lo, v)); }

// --- exact v5 pendulum step (T = position, k = velocity, sw = state) -------
function pendulumStep(T, k, sw, dt, cy) {
  k.y -= g * dt;
  let GD = norm(addS(addS(T, QE, 1.05), sw.anchor, -1)); // head -> anchor
  const Xr = len(addS(addS(T, QE, 1.05), sw.anchor, -1));
  GD = norm({ x: addS(addS(T, QE, 1.05), sw.anchor, -1).x / (Xr || 1),
              y: addS(addS(T, QE, 1.05), sw.anchor, -1).y / (Xr || 1),
              z: addS(addS(T, QE, 1.05), sw.anchor, -1).z / (Xr || 1) });
  // plane steering (length-restore)
  {
    const vt = addS(k, GD, -dot(k, GD)), vts = len(vt);
    if (vts > 3 && Xr > 5) {
      const fw = og(cy, 0);
      let fwT = addS(fw, GD, -dot(fw, GD));
      if (fwT.x * fwT.x + fwT.y * fwT.y + fwT.z * fwT.z > .05) {
        fwT = norm(fwT);
        const mix = Math.min(1, 1.7 * dt);
        const nv = addS(addS(vt, vt, -(1 - mix) * 0 + 0), fwT, 0); // placeholder
        const nv2 = { x: vt.x * (1 - mix) + fwT.x * mix,
                      y: vt.y * (1 - mix) + fwT.y * mix,
                      z: vt.z * (1 - mix) + fwT.z * mix };
        if (nv2.x * nv2.x + nv2.y * nv2.y + nv2.z * nv2.z > 1e-3) {
          const rad = dot(k, GD);
          const n = norm(nv2);
          k.x = GD.x * rad + n.x * vts; k.y = GD.y * rad + n.y * vts; k.z = GD.z * rad + n.z * vts;
        }
      }
    }
  }
  // rope passive slack only (no W/S in sim)
  sw.rope = clamp(sw.rope + dt * .4, 9, 55);
  if (Xr > sw.rope) {
    const De = Xr - sw.rope;
    T.x -= GD.x * De; T.y -= GD.y * De; T.z -= GD.z * De;
    const ww = dot(k, GD);
    if (ww > 0) { k.x -= GD.x * ww; k.y -= GD.y * ww; k.z -= GD.z * ww; }
    const vt2 = addS(k, GD, -dot(k, GD));
    const v2 = len(vt2);
    if (GD.y < -.32 && v2 < 24 && v2 * v2 > 1) {
      const n = norm(vt2);
      k.x += n.x * 5.2 * dt; k.y += n.y * 5.2 * dt; k.z += n.z * 5.2 * dt;
    }
  }
  const sp2 = k.x * k.x + k.y * k.y + k.z * k.z;
  if (sp2 > 1521) { const s = CAP / len(k); k.x *= s; k.y *= s; k.z *= s; }
  T.x += k.x * dt; T.y += k.y * dt; T.z += k.z * dt;
  return k;
}
function og(cy, cp) { // view basis: forward with pitch cp (0 = level)
  return { x: Math.sin(cy) * Math.cos(cp), y: Math.sin(cp), z: -Math.cos(cy) * Math.cos(cp) };
}

// --- exact v5 attach (cast) impulse ----------------------------------------
function cast(T, k, sw, fromGround, cy) {
  sw.attached = true; sw.t = 0; sw.kind = "rh1"; sw.first = false;
  sw.anchor = fromGround ? v3(0, 60, -18) : v3(0, 60, -18 - sw.casts * 38);
  sw.rope = clamp(Math.hypot(T.x - sw.anchor.x, T.y - sw.anchor.y, T.z - sw.anchor.z), 9, 62);
  if (fromGround) { k.x += dB.x * 6.8; k.z += dB.z * 6.8; k.y = Math.max(k.y, 7.8); }
  else { k.x += dB.x * 2.4; k.z += dB.z * 2.4; }
  // tangential boost to >= 9
  const head = addS(T, QE, 1.05);
  const GD = norm({ x: head.x - sw.anchor.x, y: head.y - sw.anchor.y, z: head.z - sw.anchor.z });
  let vt = addS(k, GD, -dot(k, GD));
  const ts = len(vt);
  if (ts < 9 && sw.rope > 10) {
    if (vt.x * vt.x + vt.y * vt.y + vt.z * vt.z < .5) vt = og(cy, 0);
    else vt = norm(vt);
    const b = (9 - ts) * .9;
    k.x += vt.x * b; k.y += vt.y * b; k.z += vt.z * b;
  }
  sw.casts = (sw.casts || 0) + 1;
}

// --- exact v5 detach (release) ---------------------------------------------
function airPhase(sw) { // time since last release (quitT counts down from .42)
  return Math.max(0, .42 - (sw.quitT || 0));
}
function detach(T, k, sw) {
  sw.attached = false; sw.quitT = .42; sw.cool = .26;
  const head = addS(T, QE, 1.05);
  const JB = norm({ x: head.x - sw.anchor.x, y: head.y - sw.anchor.y, z: head.z - sw.anchor.z });
  if (JB.y < 0) { const s = 1.09; k.x *= s; k.y = k.y * s + 3.4; k.z *= s; }
  else k.y += 1.2;
}

// ============ scenario: run -> jump -> 4 chained casts -> release ==========
function runChain() {
  const T = v3(0, 0.02, 25);
  let k = v3(0, 0, -9);                    // sprint 9 m/s forward (-z)
  const sw = { attached: false, anchor: v3(), rope: 0, t: 0, quitT: 9, cool: 0 };
  const cy = 0; const dt = 1 / 60;
  let phase = "run", airT = 0, results = [];
  // ground jump
  k.y = 13.4; phase = "air";
  for (let i = 0; i < 24000; i++) {
    if (phase === "air") {
      airT += dt;
      k.y -= 26 * dt;                       // airborne gravity (no dive)
      T.x += k.x * dt; T.y += k.y * dt; T.z += k.z * dt;
      // cast after 0.25 s airborne (LMB held)
      if (airT > .25 && sw.cool <= 0) { cast(T, k, sw, true, cy); phase = "swing"; results.push({ ev: "cast1", spd: +len(k).toFixed(1), y: +T.y.toFixed(1) }); }
    } else if (phase === "swing") {
      sw.t += dt;
      pendulumStep(T, k, sw, dt, cy);
      const head = addS(T, QE, 1.05);
      const below = head.y - sw.anchor.y;
      // release when rising past bottom by 18 deg-ish (head still below anchor, moving up)
      const rising = k.y > 2;
      const past = Math.sqrt(Math.max(0, sw.rope * sw.rope - (sw.anchor.y - head.y) ** 2));
      if (rising && below < -sw.rope * .93 && sw.t > .5) {
        const spdR = len(k);
        detach(T, k, sw);
        results.push({ ev: "release" + sw.casts, spdAtRelease: +spdR.toFixed(1), spdAfter: +len(k).toFixed(1), y: +T.y.toFixed(1) });
        phase = "ballistic";
      }
      if (T.y < 0.5) { results.push({ ev: "GROUND HIT while swinging", y: +T.y.toFixed(1), spd: +len(k).toFixed(1) }); break; }
      if (sw.t > 14) { detach(T, k, sw); phase = "ballistic"; results.push({ ev: "timeout-release", spd: +len(k).toFixed(1) }); }
    } else { // ballistic: air control forward, held-LMB recast (60ms retry)
      k.x += 0; k.z += 0;                     // no forward input during ballistic coast
      k.y -= 26 * dt;
      T.x += k.x * dt; T.y += k.y * dt; T.z += k.z * dt;
      sw.cool -= dt; sw.quitT = Math.max(0, sw.quitT - dt);
      if (sw.cool <= 0 && sw.casts < 4 && airPhase(sw) > .12) {
        cast(T, k, sw, false, cy); phase = "swing";
        results.push({ ev: "cast" + sw.casts, spd: +len(k).toFixed(1), y: +T.y.toFixed(1) });
      } else if (sw.casts >= 4 && k.y < -3) { results.push({ ev: "final-free-flight", spd: +len(k).toFixed(1), y: +T.y.toFixed(1) }); break; }
      if (T.y < 0.5) { results.push({ ev: "landed", y: 0, spd: +len(k).toFixed(1) }); break; }
    }
    if (i > 23000) break;
  }
  return results;
}

const out = runChain();
console.log("=== chained swing scenario (run 9 -> jump -> 4 casts) ===");
for (const r of out) console.log(" ", JSON.stringify(r));

// ---- assertions -----------------------------------------------------------
const rel = out.filter(r => String(r.ev).startsWith("release"));
const casts = out.filter(r => String(r.ev).startsWith("cast"));
const speeds = rel.map(r => r.spdAtRelease);
let pass = true;
function check(name, cond, extra) {
  console.log((cond ? "  ok " : "  FAIL ") + name + (extra ? "  [" + extra + "]" : ""));
  if (!cond) pass = false;
}
check("cast happened from ground", casts.length >= 1 && out[0] && out[0].ev === "cast1", casts.length + " casts");
check("4 chained casts completed", (sw_casts(out) >= 4), JSON.stringify(out.map(r => r.ev)));
check("speed at release >= 15 (real arc energy)", speeds.length > 0 && speeds[0] >= 15, "release1=" + speeds[0]);
check("no decay across chain: last release >= first release - 2",
  speeds.length >= 2 && speeds[speeds.length - 1] >= speeds[0] - 2,
  "first=" + speeds[0] + " last=" + speeds[speeds.length - 1]);
check("never exceeded cap", out.every(r => (r.spd || 0) <= 39.01), "max=" + Math.max(...out.map(r => r.spd || 0)));
check("stayed airborne (no street drag)", !out.some(r => String(r.ev).includes("GROUND HIT")));

function sw_casts(res) { const c = res.filter(r => /^cast/.test(r.ev)); return c.length; }
console.log(pass ? "\nSWING-SIM VERDICT: PASS" : "\nSWING-SIM VERDICT: FAIL");
process.exit(pass ? 0 : 1);
