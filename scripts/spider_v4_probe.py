#!/usr/bin/env python3
"""Spider-System v4 probe (crash-resilient, streaming SPLOG).

Two suites driven by one harness:
  --suite camera    A/D strafe must NOT move the camera intent (V) or the
                    drawn camera (cy); the BODY turns (myaw) and the visible
                    model counter-rotates (rotY == myaw-V) -> the camera no
                    longer dictates character direction. Mouse draw + coast
                    assist checks. Swing regression.
  --suite gameplay  wall attach -> crawl -> wall jump -> re-attach ->
                    catapult charge/release; combat chain c1..c7 -> finisher,
                    dodge, counter, ultimate.

The upstream headless renderer dies after ~1-2 min of play-mode rendering
(known swiftshader instability), so ONE evaluate installs an in-page runner
that dispatches inputs and STREAMS stage dumps over console ("SPLOG ...").
Evidence survives even if the renderer dies mid-run.
"""
import argparse, asyncio, json, pathlib, sys, threading, time
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.async_api import async_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
FLAGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
         "--disable-frame-rate-limit",
         "--disable-dev-shm-usage", "--disable-gpu-sandbox", "--no-zygote"]
HOOKS = """
try { localStorage.setItem("aegis.settings.32",
  JSON.stringify({video:{preset:"low",resolution:25,shadows:0,adaptive:false}})); } catch(e) {}

window.addEventListener('error',e=>{try{console.log('HOOKERR '+(e.message||'?')+' @'+(e.filename||'?')+':'+e.lineno+':'+e.colno)}catch(_){}});
window.addEventListener('unhandledrejection',e=>{try{console.log('HOOKREJ '+String(e.reason).slice(0,300))}catch(_){}});
window.addEventListener('console-error-probe',()=>{});

window.__frames=0;
window.requestAnimationFrame = (function(orig){
  return function(cb){ return orig(function(t){
    window.__frames++;
    setTimeout(function(){ cb(t); }, 100); }); };
})(window.requestAnimationFrame.bind(window));
const __origGetContext = HTMLCanvasElement.prototype.getContext;
HTMLCanvasElement.prototype.getContext = function(type, attrs){
  if (String(type).indexOf('webgl') === 0) {
    attrs = Object.assign({}, attrs || {}, {preserveDrawingBuffer: true});
  }
  return __origGetContext.call(this, type, attrs);
};
"""

CAMERA_RUNNER = r"""() => {
  const L = (tag, obj) => console.log("SPLOG " + tag + " " + JSON.stringify(obj));
  const D = () => globalThis.__SPD ? globalThis.__SPD() : null;
  const Y = () => globalThis.__spidey?.dump?.() || null;
  const key = (code, up) => (up ? window : document).dispatchEvent(
    new KeyboardEvent(up ? 'keyup' : 'keydown', {code, bubbles: true}));
  const look = (dx, dy) => window.dispatchEvent(
    new MouseEvent('mousemove', {movementX: dx, movementY: dy, bubbles: true}));
  const wait = ms => new Promise(r => setTimeout(r, ms));
  const wrap = a => Math.atan2(Math.sin(a), Math.cos(a));
  (async () => {
    // wait until the spider controller actually steps (myaw initialized);
    // the landing-pad cinematic hands control over on the first movement key,
    // so tap W periodically and keep the first-play guide dismissed
    for (let i = 0; i < 300; i++) {
      const s = D();
      if (s && s.myaw != null && s.jsMode === "play" && s.suit === 27) break;
      if (i % 16 === 0) console.log("SPLOG waiting " + JSON.stringify({i,
        jsMode: s ? s.jsMode : null, suit: s ? s.suit : null, myaw: s ? s.myaw : null,
        grounded: s ? s.grounded : null, hasSPD: !!s}));
      if (i % 10 === 7) { key("KeyW"); await wait(150); key("KeyW", true); }
      if (i % 10 === 3) { const g = document.getElementById('guide');
        if (g && g.open) window.dispatchEvent(new KeyboardEvent('keydown', {code: 'Escape', bubbles: true})); }
      await wait(500);
    }
    const guard = async () => {
      const g = document.getElementById('guide');
      if (g && g.open) { window.dispatchEvent(new KeyboardEvent('keydown', {code: 'Escape', bubbles: true})); await wait(400); }
    };
    await guard(); await wait(600); await guard();
    L("spawn", Object.assign(D() || {}, {clip: Y()?.clip, rotY: Y()?.rotY}));

    // --- P1: hold A. Camera intent V and drawn cy must stay put; the BODY
    //     turns (myaw) and the visible model counter-rotates (rotY=myaw-V)
    const s0 = D(), y0 = Y();
    const pos0 = s0.pos.slice();
    key("KeyA");
    await wait(700); const sM = D(), yM = Y();
    await wait(700); key("KeyA", true);
    const s1 = D(), y1 = Y();
    const dBx = Math.cos(s0.yaw), dBz = -Math.sin(s0.yaw);      // camera right at start
    const dl = (s1.pos[0]-pos0[0])*-dBx + (s1.pos[2]-pos0[2])*-dBz; // displacement along -right = left
    const rotErr = y1.rotY != null ? Math.abs(wrap((s1.myaw - s1.yaw) - y1.rotY)) : null;
    L("camA", {yaw0: s0.yaw, cy0: s0.cy, myaw0: s0.myaw, rotY0: y0.rotY,
      yawEnd: s1.yaw, cyEnd: s1.cy, myawEnd: s1.myaw, rotYEnd: y1.rotY, clipMid: yM.clip,
      yawDrift: Math.abs(s1.yaw - s0.yaw), cyDrift: Math.abs(s1.cy - s0.cy),
      bodyTurn: Math.abs(wrap(s1.myaw - s0.myaw)), rotErr,
      leftMove: +dl.toFixed(2), stance: s1.stance});

    // --- P2: a mouse flick owns the view; the drawn basis catches up ---
    const s2 = D();
    look(150, 0);
    const s2i = D();
    await wait(1600);
    const s3 = D();
    L("camMouse", {vBefore: s2.yaw, cyBefore: s2.cy, vAfter: s2i.yaw, cySnap: s2i.cy,
      vEnd: s3.yaw, cyEnd: s3.cy, drawn: Math.abs(s3.cy - s3.yaw), intentTurn: Math.abs(s2i.yaw - s2.yaw)});

    // --- P3: coast assist: hand off the view + fast run -> eye drifts behind
    key("ShiftLeft"); key("KeyW");
    await wait(1500);
    const s4 = D();
    // sample real travel heading from two positions
    const p4 = D().pos.slice();
    await wait(450);
    const s5 = D(); const p5 = s5.pos.slice();
    const hdg = Math.atan2(-(p5[0]-p4[0]), -(p5[2]-p4[2]));
    const off0 = Math.abs(wrap(s5.cy - hdg));
    await wait(2400);   // mouse idle, still running
    const s6 = D();
    const off1 = Math.abs(wrap(s6.cy - Math.atan2(-(s6.pos[0]-p5[0]), -(s6.pos[2]-p5[2]))));
    key("KeyW", true); key("ShiftLeft", true);
    L("camAssist", {speed: s5.vel, idleT: s6.idleT, off0: +off0.toFixed(3), off1: +off1.toFixed(3),
      cyMoved: +Math.abs(wrap(s6.cy - s5.cy)).toFixed(3), driftPx: +(p5[2]-p4[2]).toFixed(1)});

    // --- P4: swing regression (camera + ropes must still work) ---
    await guard();
    const gm = document.getElementById('game');
    gm.dispatchEvent(new MouseEvent('mousedown', {button: 0, bubbles: true}));
    await wait(2600);
    const s7 = D(), y7 = Y();
    gm.dispatchEvent(new MouseEvent('mouseup', {button: 0, bubbles: true}));
    L("swing", {on: s7.swing, clip: y7.clip, vel: s7.vel, rope: s7.rope});
    await wait(3000);
    L("land", {grounded: D().grounded, clip: Y()?.clip});
    console.log("SPLOG DONE");
  })();
  return "camera runner installed";
}"""

GAMEPLAY_RUNNER = r"""() => {
  const L = (tag, obj) => console.log("SPLOG " + tag + " " + JSON.stringify(obj));
  const D = () => globalThis.__SPD ? globalThis.__SPD() : null;
  const Y = () => globalThis.__spidey?.dump?.() || null;
  const key = (code, up) => (up ? window : document).dispatchEvent(
    new KeyboardEvent(up ? 'keyup' : 'keydown', {code, bubbles: true}));
  const look = (dx, dy) => window.dispatchEvent(
    new MouseEvent('mousemove', {movementX: dx, movementY: dy, bubbles: true}));
  const wait = ms => new Promise(r => setTimeout(r, ms));
  (async () => {
    // same take-over trick: tap W so the pad cinematic hands control over
    for (let i = 0; i < 300; i++) {
      const s = D();
      if (s && s.myaw != null && s.jsMode === "play" && s.suit === 27) break;
      if (i % 10 === 7) { key("KeyW"); await wait(150); key("KeyW", true); }
      if (i % 10 === 3) { const g = document.getElementById('guide');
        if (g && g.open) window.dispatchEvent(new KeyboardEvent('keydown', {code: 'Escape', bubbles: true})); }
      await wait(500);
    }
    const guard = async () => {
      const g = document.getElementById('guide');
      if (g && g.open) { window.dispatchEvent(new KeyboardEvent('keydown', {code: 'Escape', bubbles: true})); await wait(400); }
    };
    await guard(); await wait(600); await guard();

    // --- combat chain c1..c7 then finisher (8th F) ---
    const clips = [];
    for (let i = 0; i < 8; i++) {
      key("KeyF");
      await wait(850);
      clips.push(Y()?.clip || "?");
    }
    L("combo", {clips});
    const st = D();
    L("comboEnd", {stance: st.stance, attackT: st.attackT, combo: st.combo});

    // --- dodge + counter ---
    await wait(1600);
    key("KeyC");
    await wait(300);
    const d0 = D(), y0 = Y();
    key("KeyC");            // second C inside the dodge window -> counter
    await wait(500);
    const c0 = Y();
    await wait(1200);
    L("dodgeCounter", {dodgeStance: d0.stance, dodgeClip: y0?.clip, ctrClip: c0?.clip,
      endStance: D().stance, endClip: Y()?.clip});

    // --- ultimate ---
    await wait(1400);
    key("KeyZ");
    await wait(900);
    const u0 = D(), yu = Y();
    await wait(2600);
    L("ult", {stance0: u0.stance, clip0: yu?.clip, ultT: u0.ultT, endClip: Y()?.clip, endStance: D().stance});

    // --- wall scan: turn in 45deg steps, walk into walls ---
    const findWall = async () => {
      for (let d = 0; d < 8; d++) {
        look(-383, 0);              // -45deg (positive movementX turns left in dE? V-=dx -> dx>0 turns left)
        await wait(250);
        key("KeyW");
        for (let f = 0; f < 3; f++) {
          await wait(500);
          const s = D();
          if (s.wall.on) { key("KeyW", true); return s; }
        }
        key("KeyW", true);
        await wait(350);
        if (D().grounded) continue;
        for (let i = 0; i < 8 && !D().grounded; i++) await wait(450);
      }
      return null;
    };
    let w0 = await findWall();
    L("wall", w0 ? {on: w0.wall.on, mode: w0.wall.mode, n: w0.wall.n, clip: Y()?.clip,
      pos: w0.pos, stance: w0.stance} : {on: false});
    if (w0) {
      // crawl up
      key("KeyW");
      await wait(900);
      const w1 = D(), y1 = Y();
      key("KeyW", true);
      L("wallCrawl", {clip: y1?.clip, mode: w1.wall.mode, pos: w1.pos, stance: w1.stance});
      await wait(400);
      // wall jump: Space TAP (down+up inside one task, never charged)
      const before = D();
      key("Space"); key("Space", true);
      await wait(500);
      const wj = D(), yj = Y();
      L("wallJump", {wasOn: before.wall.on, onAfter: wj.wall.on, vy: wj.vy, clip: yj?.clip});
      await wait(2500);
      // re-attach and charge the catapult
      let w2 = await findWall();
      L("wall2", w2 ? {on: w2.wall.on, mode: w2.wall.mode, clip: Y()?.clip} : {on: false});
      if (w2) {
        key("Space");
        await wait(1300);
        const ch = D(), ych = Y();
        key("Space", true);
        await wait(600);
        const ca = D(), yca = Y();
        L("catapult", {charge: ch.wall.charge, chargeClip: ych?.clip, stanceCh: ch.stance,
          onAfter: ca.wall.on, vy: ca.vy, vel: ca.vel, clipAfter: yca?.clip, ov: yca?.ov});
        await wait(2500);
        L("catEnd", {grounded: D().grounded, clip: Y()?.clip});
      }
    }
    console.log("SPLOG DONE");
  })();
  return "gameplay runner installed";
}"""

TS0 = time.time()
def ts(): return f"[{time.strftime('%H:%M:%S')} +{time.time()-TS0:.0f}s]"

async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8271)
    ap.add_argument("--out", default=str(ROOT / "report"))
    ap.add_argument("--suite", choices=["camera", "gameplay"], default="camera")
    ap.add_argument("--url", default=None)
    ap.add_argument("--name", default=None)
    args = ap.parse_args()
    out = pathlib.Path(args.out); out.mkdir(exist_ok=True)
    name = args.name or f"sp4-{args.suite}"
    import os as _os
    if _os.environ.get("STUB"):
        out_dir = ROOT / "report/_stubbuild"
        out_dir.mkdir(exist_ok=True)
        import shutil
        src = ROOT / "mod-spiderman/public"
        # build stub variant: swap module in memory once
        base = (src / "index.html").read_bytes()
        stub = (ROOT / "scripts/spider_module_stub.js").read_text().encode()
        Y3_START = b"function y3({rig:g}){"; Y3_END = b"var iu={pulse:"
        i = base.find(Y3_START); j = base.find(Y3_END)
        base = base[:i] + stub + base[j:]
        (out_dir / "index.html").write_bytes(base)
        link = out_dir / "spiderman"
        if not link.exists():
            link.symlink_to("../../mod-spiderman/public/spiderman", target_is_directory=True)
        directory = out_dir
    else:
        directory = str(ROOT / "mod-spiderman/public")
    handler = lambda *a, **kw: SimpleHTTPRequestHandler(*a, directory=directory, **kw)
    httpd = ThreadingHTTPServer(("127.0.0.1", args.port), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

    stages = {}
    cerr, perr, failed, misc = [], [], [], []
    done = {"flag": False}

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True, args=FLAGS)
        page = await browser.new_page(viewport={"width": 160, "height": 90}, device_scale_factor=0.5)
        await page.add_init_script(HOOKS)

        def on_console(m):
            t = m.text
            if t.startswith("SPLOG "):
                rest = t[6:]
                tag, _, payload = rest.partition(" ")
                try:
                    stages[tag] = json.loads(payload)
                except Exception:
                    stages[tag] = {"raw": payload[:200]}
                print(ts(), f"STAGE {tag}: {json.dumps(stages[tag])[:260]}", flush=True)
                if tag == "DONE":
                    done["flag"] = True
            elif m.type == "error":
                cerr.append(t[:300]); print(ts(), "CONSOLE-ERR:", t[:200], flush=True)
            else:
                misc.append(m.type + ": " + t[:150])
        page.on("console", on_console)
        page.on("pageerror", lambda e: (perr.append(str(e)[:400]), print(ts(), "PAGE-ERR:", str(e)[:200], flush=True)))
        page.on("requestfailed", lambda r: failed.append(r.url[:200]))
        page.on("response", lambda r: failed.append(f"{r.url[:200]} -> {r.status}") if r.status >= 400 else None)

        target = args.url or f"http://127.0.0.1:{args.port}/index.html"
        resp = await page.goto(target, wait_until="load", timeout=180000)
        print(ts(), "goto:", str(resp)[:80], flush=True)
        try:
            await page.wait_for_selector("#game", state="attached", timeout=15000)
        except Exception:
            pass
        await page.wait_for_timeout(7000)

        # install the in-page runner NOW (boot phase is responsive); it
        # self-waits for play mode, then runs the stage sequence
        runner = CAMERA_RUNNER if args.suite == "camera" else GAMEPLAY_RUNNER
        try:
            r = await asyncio.wait_for(page.evaluate(runner), 60)
            print(ts(), "runner:", r, flush=True)
        except Exception as e:
            print(ts(), "runner install failed:", str(e)[:200], flush=True)

        # boot: gallery -> cycle to suit 27 -> confirm -> suit up -> start
        # (real CDP keys, proven recipe)
        try:
            await page.keyboard.press("KeyG"); await page.wait_for_timeout(1200)
            for i in range(27):
                await page.keyboard.press("ArrowRight"); await page.wait_for_timeout(40)
            await page.wait_for_timeout(1200)
            await page.keyboard.press("Enter"); await page.wait_for_timeout(1500)
            await page.keyboard.press("KeyY"); await page.wait_for_timeout(5000)
            print(ts(), "=== play (click #start) ===", flush=True)
            try:
                await asyncio.wait_for(page.click("#start", force=True), timeout=8)
            except Exception:
                await page.keyboard.press("Enter")
        except Exception as e:
            print(ts(), "boot keys failed (renderer dead?):", str(e)[:160], flush=True)

        # wait for the scripted sequence (streamed via console)
        deadline = time.time() + 300
        last_log = time.time()
        while time.time() < deadline and not done["flag"]:
            await asyncio.sleep(2)
            if stages: last_log = time.time()
            if time.time() - last_log > 90 and not done["flag"]:
                print(ts(), "no SPLOG progress for 90s - renderer likely dead, keeping evidence", flush=True)
                break

        hud = {}
        for sel in ["suitName", "suitLabel"]:
            try: hud[sel] = await page.locator(f"#{sel}").first.inner_text()
            except Exception: hud[sel] = "?"
        print(ts(), "HUD:", hud, flush=True)

        stages["hud"] = hud
        stages["console_errors"] = cerr
        stages["pageerrors"] = perr
        stages["failed_requests"] = failed[:12]
        stages["misc_tail"] = misc[-40:]
        (out / f"{name}.json").write_text(json.dumps(stages, indent=1))
        print(ts(), "evidence:", out / f"{name}.json", flush=True)
        try:
            await asyncio.wait_for(browser.close(), timeout=15)
        except Exception:
            pass

    ok = stages.get("hud", {}).get("suitName") == "SPIDER-MAN" and not cerr and not perr
    print(ts(), "boot verdict:", "PASS" if ok else "FAIL", flush=True)

asyncio.run(main())
