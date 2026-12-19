"""Spider-System v2 gameplay probe (crash-resilient).

The upstream headless renderer dies after ~1-2 min of play-mode rendering
(known swiftshader instability, documented in report/swing-bisect.json).
So instead of many outer evaluates, ONE evaluate installs an in-page
scripted sequence that dispatches inputs and STREAMS stage dumps over
console ("SPLOG ..."), which the probe captures live. Evidence survives
even if the renderer dies mid-run.

Checks: no jets on jump (fly stays false), LMB swing attaches (own glTF
clips), release detaches, landing lands, Q web-shot, RMB web-zip, HUD.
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
  JSON.stringify({video:{preset:"low",resolution:50,shadows:0,adaptive:false}})); } catch(e) {}
window.__frames=0;
window.requestAnimationFrame = (function(orig){
  return function(cb){ return orig(function(t){
    window.__frames++;
    setTimeout(function(){ cb(t); }, 450); }); };
})(window.requestAnimationFrame.bind(window));
const __origGetContext = HTMLCanvasElement.prototype.getContext;
HTMLCanvasElement.prototype.getContext = function(type, attrs){
  if (String(type).indexOf('webgl') === 0) {
    attrs = Object.assign({}, attrs || {}, {preserveDrawingBuffer: true});
  }
  return __origGetContext.call(this, type, attrs);
};
"""

RUNNER = r"""() => {
  const L = (tag, obj) => console.log("SPLOG " + tag + " " + JSON.stringify(obj));
  const D = () => ({
    spd: globalThis.__SPD ? globalThis.__SPD() : null,
    spidey: globalThis.__spidey?.dump?.() || null,
    stance: (document.getElementById('stance')||{}).textContent || "?",
    guideOpen: !!(document.getElementById('guide')||{}).open,
    suitName: (document.getElementById('suitName')||{}).textContent || "?",
    suitLabel: (document.getElementById('suitLabel')||{}).textContent || "?"
  });
  const key = (code, up) => (up ? window : document).dispatchEvent(
    new KeyboardEvent(up ? 'keyup' : 'keydown', {code, bubbles: true}));
  const mouse = (button, down) => (down ? document.getElementById('game') : window)
    .dispatchEvent(new MouseEvent(down ? 'mousedown' : 'mouseup', {button, bubbles: true}));
  const wait = ms => new Promise(r => setTimeout(r, ms));
  const snap = () => {
    try {
      const c = document.getElementById('game');
      const gl = c.getContext('webgl2') || c.getContext('webgl');
      const W = gl.drawingBufferWidth, H = gl.drawingBufferHeight;
      const buf = new Uint8Array(W * H * 4);
      gl.readPixels(0, 0, W, H, gl.RGBA, gl.UNSIGNED_BYTE, buf);
      const o = ((H >> 1) * W + (W >> 1)) * 4;
      let bin = '';
      for (let i = 0; i < buf.length; i += 32768)
        bin += String.fromCharCode.apply(null, buf.subarray(i, Math.min(i + 32768, buf.length)));
      return {size: [W, H], center: [buf[o], buf[o+1], buf[o+2]], b64: btoa(bin)};
    } catch (e) { return {err: String(e)}; }
  };
  (async () => {
    window.__pj = new Promise(r => { window.__pjResolve = r; });
    // wait until the game enters play mode with suit 27 active
    for (let i = 0; i < 240; i++) {
      const spd = globalThis.__SPD ? globalThis.__SPD() : null;
      if (spd && spd.jsMode === "play" && spd.suit === 27) break;
      await wait(500);
    }
    // the first-play guide dialog auto-opens on home/pause and eats gameplay keys
    const g0 = document.getElementById('guide');
    if (g0 && g0.open) {
      window.dispatchEvent(new KeyboardEvent('keydown', {code: 'Escape', bubbles: true}));
      await wait(400);
    }
    await wait(900); L("spawn", D());
    const guard = async () => {
      const g = document.getElementById('guide');
      if (g && g.open) { window.dispatchEvent(new KeyboardEvent('keydown', {code: 'Escape', bubbles: true})); await wait(400); }
    };
    // wait until the spider controller has actually stepped (myaw initialized):
    // the intro cinematic gates the update loop for a while in throttled renders
    for (let i = 0; i < 300; i++) {
      const s = globalThis.__SPD ? globalThis.__SPD() : null;
      if (s && s.myaw != null) break;
      await wait(500);
    }
    await guard();
    // --- camera A/D stability: the mouse must OWN camera yaw V; A/D only
    //     strafes while Spider-Man's BODY turns (myaw), never the camera ---
    const y0 = (globalThis.__SPD() || {}).yaw || 0, m0 = (globalThis.__SPD() || {}).myaw || 0;
    key("KeyA");                                 // hold A (strafe left)
    await wait(500);
    await wait(500); key("KeyA", true);
    const d1 = globalThis.__SPD() || {};
    L("camA", Object.assign({yaw0: y0, yawEnd: d1.yaw, myaw0: m0, myawEnd: d1.myaw,
      yawDrift: Math.abs((d1.yaw || 0) - y0), bodyTurn: Math.abs((d1.myaw || 0) - m0)},
      {snap: snap()}));
    window.dispatchEvent(new MouseEvent('mousemove', {movementX: 150, movementY: 0, bubbles: true}));
    await wait(400);
    const yM = (globalThis.__SPD() || {}).yaw || 0;
    L("camMouse", {yawBefore: d1.yaw, yawAfter: yM, mouseTurn: Math.abs(yM - (d1.yaw || 0))});
    key("KeyW"); await wait(700); const yW = (globalThis.__SPD() || {}).yaw || 0;
    key("KeyW", true); await wait(300);
    L("camW", {yawBefore: yM, yawAfter: yW, runDrift: Math.abs(yW - yM)});
    // continuous state timeline: robust against sparse wall-clock sampling
    window.__tl = [];
    const tlPush = mark => {
      const spd = globalThis.__SPD ? globalThis.__SPD() : null;
      const spy = globalThis.__spidey && globalThis.__spidey.dump ? globalThis.__spidey.dump() : null;
      if (spd) window.__tl.push(Object.assign({mode: spd.mode, swing: spd.swing, zip: spd.zip,
        grounded: spd.grounded, vy: spd.vy, vel: spd.vel, clip: spy ? spy.clip : null,
        myaw: spd.myaw, yaw: spd.yaw, fly: spd.fly}, mark ? {mark} : {}));
    };
    window.__tlIv = setInterval(() => tlPush(null), 200);
    await guard();
    L("prejump", {});                            // python presses TRUSTED Space now
    await window.__pj;
    tlPush("jump");
    await wait(500); L("jumpair", D());
    await wait(900); L("jump1", D());
    await wait(600); L("jump2", D());
    window.dispatchEvent(new MouseEvent('mousemove', {movementX: 0, movementY: -40, bubbles: true}));
    await wait(300);
    await guard();
    mouse(0, true);                              // hold LMB -> swing
    tlPush("swingcast");
    await wait(3000); L("swing1", D());
    await wait(3000); L("swing2", D());
    mouse(0, false);                             // release -> dive/fall
    tlPush("release");
    await wait(1200); L("release", D());
    await wait(2800); L("land", D());
    // look down (kept for parity with powers run)
      window.dispatchEvent(new MouseEvent('mousemove', {movementX: 0, movementY: 60, bubbles: true}));
    await guard();
    key("KeyQ"); key("KeyQ", true);              // web shot
    await wait(700); L("shot", D());
    await guard();
    mouse(2, true);                              // web zip (down-forward)
    await wait(1500); L("zip", D());
    await wait(800); L("zipmid", D());
    mouse(2, false);
    await wait(1500); L("zipend", D());
    clearInterval(window.__tlIv);
    L("timeline", {tl: window.__tl});
    L("hud", D());
    console.log("SPLOG DONE");
  })();
  return "runner installed";
}"""

TS0 = time.time()
def ts(): return f"[{time.strftime('%H:%M:%S')} +{time.time()-TS0:.0f}s]"

async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8270)
    ap.add_argument("--out", default=str(ROOT / "report"))
    ap.add_argument("--url", default=None)
    args = ap.parse_args()
    out = pathlib.Path(args.out); out.mkdir(exist_ok=True)
    handler = lambda *a, **kw: SimpleHTTPRequestHandler(*a, directory=str(ROOT / "mod-spiderman/public"), **kw)
    httpd = ThreadingHTTPServer(("127.0.0.1", args.port), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

    stages = {}
    snaps = {}
    cerr, perr, failed, misc = [], [], [], []
    done = {"flag": False}
    pj_pressed = {"done": False}

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True, args=FLAGS)
        page = await browser.new_page(viewport={"width": 160, "height": 90})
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
                if isinstance(stages[tag], dict) and "snap" in stages[tag]:
                    snaps[tag] = stages[tag].pop("snap")
                print(ts(), f"STAGE {tag}: {json.dumps(stages[tag])[:220]}", flush=True)
                if tag == "DONE":
                    done["flag"] = True
            elif m.type == "error":
                cerr.append(t[:300]); print(ts(), "CONSOLE-ERR:", t[:200], flush=True)
            else:
                misc.append(m.type + ": " + t[:150])
        def on_pageerror(e):
            perr.append(str(e)[:300]); print(ts(), "PAGEERROR:", str(e)[:200], flush=True)

        page.on("console", on_console)
        page.on("pageerror", on_pageerror)
        page.on("requestfailed", lambda r: failed.append(r.url[:150]))
        page.on("response", lambda r: failed.append(f"{r.url[:150]} -> {r.status}") if r.status >= 400 else None)

        target = args.url or f"http://127.0.0.1:{args.port}/index.html"
        await page.goto(target, wait_until="load", timeout=120000)
        await page.wait_for_timeout(7000)

        # install the in-page runner NOW (boot phase is responsive);
        # it self-waits for play mode, then runs the stage sequence
        r = await asyncio.wait_for(page.evaluate(RUNNER), 60)
        print(ts(), "runner install:", r, flush=True)

        # gallery -> suit 28 (real CDP keys, proven recipe)
        await page.keyboard.press("KeyG")
        await page.wait_for_timeout(1200)
        for _ in range(27):
            await page.keyboard.press("ArrowRight")
            await page.wait_for_timeout(40)
        await page.wait_for_timeout(1200)
        await page.keyboard.press("Enter")
        await page.wait_for_timeout(1500)
        await page.keyboard.press("KeyY")
        await page.wait_for_timeout(5000)
        print(ts(), "=== play ===", flush=True)
        await page.keyboard.press("Enter")

        # wait for the scripted sequence (streamed via console)
        t_end = time.time() + 240
        pj_deadline = time.time() + 200
        while time.time() < t_end and not done["flag"]:
            await asyncio.sleep(2)
            if ("prejump" in stages) and not pj_pressed["done"] and time.time() < pj_deadline:
                pj_pressed["done"] = True
                print(ts(), "TRUSTED Space press...", flush=True)
                await page.keyboard.down("Space")
                await page.wait_for_timeout(300)
                try:
                    s1 = await page.evaluate("globalThis.__SPD ? globalThis.__SPD() : null")
                except Exception:
                    s1 = None
                await page.wait_for_timeout(300)
                try:
                    s2 = await page.evaluate("globalThis.__SPD ? globalThis.__SPD() : null")
                except Exception:
                    s2 = None
                await page.keyboard.up("Space")
                stages["jumpair_trusted"] = {"spd": s1 or {}, "spd2": s2 or {}}
                print(ts(), "jumpair:", json.dumps({"spd": (s1 or {}), "spd2": (s2 or {})})[:200], flush=True)
                try:
                    await page.evaluate("window.__pjResolve && window.__pjResolve()")
                except Exception:
                    pass

        # save snaps
        import base64, struct, zlib
        def write_png(path, w, h, rgba):
            rows = []
            for y in range(h - 1, -1, -1):
                rows.append(b"\x00" + bytes(rgba[y * w * 4:(y + 1) * w * 4]))
            raw = b"".join(rows)
            def chunk(tag, data):
                c = struct.pack(">I", len(data)) + tag + data
                return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
            ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
            path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
                             + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))
        for tag, s in snaps.items():
            if s.get("b64") and s.get("size"):
                w, h = s["size"]
                write_png(out / f"sp2v-{tag}.png", w, h, base64.b64decode(s["b64"]))
                print(ts(), f"saved sp2v-{tag}.png", flush=True)

        report = {"stages": stages, "snaps_meta": {k: {kk: vv for kk, vv in v.items() if kk != "b64"} for k, v in snaps.items()},
                  "console_errors": cerr, "pageerrors": perr, "failed_requests": failed,
                  "misc_tail": misc[-30:]}
        (out / ("spiderman-v2-gameplay-online.json" if args.url else "spiderman-v2-gameplay.json")).write_text(json.dumps(report, indent=1))

        # verdict (core part: boot, hud, no-jets jump, swing, detach, land)
        def spd(tag):
            s2 = stages.get(tag) or {}
            return s2.get("spd") or {}
        fly_ever = any(spd(t).get("fly") for t in stages)
        tl = (stages.get("timeline") or {}).get("tl") or []
        first_swing_i = next((i for i, s in enumerate(tl) if s.get("swing")), None)
        pre_swing = tl if first_swing_i is None else tl[:first_swing_i]
        jumped = any((not s.get("grounded", True)) and (s.get("vy") or 0) > 4 for s in pre_swing)
        for ja_tag in ("jumpair_trusted", "jumpair"):
            ja = stages.get(ja_tag) or {}
            jumped = jumped or (not (ja.get("spd") or {}).get("grounded", True)) or (ja.get("spd") or {}).get("vy", 0) > 4 \
                     or (not (ja.get("spd2") or {}).get("grounded", True)) or (ja.get("spd2") or {}).get("vy", 0) > 4
        sw_stage = any((stages.get(t) or {}).get("spd", {}).get("swing") for t in ("swing1", "swing2"))
        swung = (first_swing_i is not None) or sw_stage
        rel_stage = any((stages.get(t) or {}).get("spd", {}).get("swing") is False and (stages.get(t) or {}).get("spd", {}).get("mode") in ("air", "swing")
                        for t in ("release", "land", "shot", "zip", "zipend"))
        detached = (swung and first_swing_i is not None and any(not s.get("swing", True) for s in tl[first_swing_i + 1:])) or (swung and rel_stage)
        landed_after = swung and any((stages.get(t) or {}).get("spd", {}).get("grounded") is True for t in ("land", "shot", "zip", "zipend"))
        air_no_jets = any(s.get("mode") == "air" and not s.get("fly") for s in tl) or \
                      any((stages.get(t) or {}).get("spd", {}).get("mode") == "air" and not (stages.get(t) or {}).get("spd", {}).get("fly") for t in stages)
        landed = spd("land").get("grounded") is True or spd("release").get("grounded") is True or spd("zipend").get("grounded") is True or landed_after
        hud_ok = (stages.get("spawn") or {}).get("suitName", "").upper() == "SPIDER-MAN" and \
                 (stages.get("spawn") or {}).get("suitLabel") == "28 / 28"
        camA = stages.get("camA") or {}
        camM = stages.get("camMouse") or {}
        camW = stages.get("camW") or {}
        cam_stable = camA.get("yawDrift", 9) < 0.25      # A/D must NOT rotate the camera
        body_turn = camA.get("bodyTurn", 0) > 0.2        # ... but the body must turn
        mouse_orbit = camM.get("mouseTurn", 0) > 0.05    # mouse still orbits the camera
        run_stable = camW.get("runDrift", 9) < 0.25      # running must not rotate the camera
        boot_ok = not cerr and not perr and not failed
        verdict = boot_ok and hud_ok and (not fly_ever) and air_no_jets and swung and detached and landed and jumped \
                  and cam_stable and body_turn and mouse_orbit and run_stable
        swing_clip = ",".join(filter(None, [((stages.get(t) or {}).get("spidey") or {}).get("clip", "") for t in ("jump1", "jump2", "swing1", "swing2")]))
        print(ts(), "VERDICT:", "PASS" if verdict else "FAIL",
              f"(boot={boot_ok} hud={hud_ok} neverFlew={not fly_ever} airNoJets={air_no_jets} jumped={jumped} swung={swung} clip={swing_clip} detach={detached} landed={landed} camStable={cam_stable} bodyTurn={body_turn} mouseOrbit={mouse_orbit} runStable={run_stable})",
              flush=True)
        await browser.close()
        sys.exit(0 if verdict else 1)

asyncio.run(asyncio.wait_for(main(), timeout=420))
