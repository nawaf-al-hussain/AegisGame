#!/usr/bin/env python3
"""Spider-System v6.3 engine-constant gameplay probe (crash-resilient SPLOG).

Boots the full game, enters play, then measures the ported TASM2 constants live:
  S1 walk 2.5 s          -> ground speed ~= 7.0   (DefaultRunSpeed 700)
  S2 sprint 7 s          -> 2 s DashPrepareTime window, then DashAcc 3 ramp to 18
  S3 jump                -> vy 15.1 impulse, decays at 22 (FromIdleGravitySpeed)
  S4 swing hold LMB 4 s  -> attached, rope ~= 32.3 (dock MaxGrabDist 3200), speed < 55
  S5 release             -> swing-out window, speed <= ~28.5 (SwingOutSpeedMax 25 + pop)
  S6 dive hold E 3 s     -> vy approaches -30 (DiveMaxSpeed 3000)
Evidence streams as "SPLOG <tag> <json>" and is saved progressively-tolerant.
"""
import argparse, asyncio, json, pathlib, sys, threading, time
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.async_api import async_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
FLAGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
         "--disable-frame-rate-limit", "--disable-dev-shm-usage", "--mute-audio",
         "--disable-background-timer-throttling", "--disable-backgrounding-occluded-windows",
         "--disable-renderer-backgrounding"]
HOOKS = """
try { localStorage.setItem("aegis.settings.32",
  JSON.stringify({video:{preset:"low",resolution:50,shadows:0,adaptive:true}})); } catch(e) {}
window.requestAnimationFrame = (function(orig){
  return function(cb){ return orig(function(t){
    setTimeout(function(){ cb(t); }, 450); }); };
})(window.requestAnimationFrame.bind(window));
"""

RUNNER = r"""() => {
  const L = (tag, obj) => console.log("SPLOG " + tag + " " + JSON.stringify(obj));
  const D = () => {
    const spd = globalThis.__SPD ? globalThis.__SPD() : null;
    const sp = globalThis.__spidey && globalThis.__spidey.dump ? globalThis.__spidey.dump() : null;
    return {
      t: +((performance.now() - (window.__t0 || performance.now())) / 1000).toFixed(2),
      clip: sp ? sp.clip : null, ov: sp ? sp.ov : null, ready: sp ? sp.ready : null,
      stance: spd ? spd.stance : null, grounded: spd ? spd.grounded : null,
      vy: spd ? spd.vy : null, vel: spd ? spd.vel : null, rope: spd ? spd.swing : null,
      pos: spd ? spd.pos : null
    };
  };
  const key = (code, up) => (up ? window : document).dispatchEvent(
    new KeyboardEvent(up ? 'keyup' : 'keydown', {code, bubbles: true}));
  const mouse = (button, down) => (down ? document.getElementById('game') : window)
    .dispatchEvent(new MouseEvent(down ? 'mousedown' : 'mouseup', {button, bubbles: true}));
  const wait = ms => new Promise(r => setTimeout(r, ms));
  window.__t0 = performance.now();
  window.__n = 0;
  const sample = tag => L(tag + "_" + (++window.__n), D());
  const sampleFor = (frames, every) => new Promise(resolve => {
    let n = 0;
    const tick = () => { n++; if (n % every === 0) sample("s"); if (n < frames) requestAnimationFrame(tick); else resolve(); };
    requestAnimationFrame(tick);
  });
  (async () => {
    for (let i = 0; i < 300; i++) {
      const s = globalThis.__SPD ? globalThis.__SPD() : null;
      if (s && s.jsMode === "play" && s.suit === 27) break;
      if (i % 10 === 0) L("w", {i, spd: s ? {mode: s.jsMode, suit: s.suit, stance: s.stance} : null});
      await wait(500);
    }
    const g0 = document.getElementById('guide');
    if (g0 && g0.open) {
      window.dispatchEvent(new KeyboardEvent('keydown', {code: 'Escape', bubbles: true}));
      await wait(400);
    }
    await wait(1200); sample("ready");
    // S1: walk/run 2.5 s -> DefaultRunSpeed 7.0
    key("KeyW"); await wait(2500); sample("run7"); key("KeyW", true);
    await wait(1200);
    // S2: sprint 7 s -> 2 s window then DashAcc 3 ramp to 18
    key("ShiftLeft"); key("KeyW");
    await wait(2000); sample("dash_prep");
    await wait(2000); sample("dash_ramp1");
    await wait(2000); sample("dash_ramp2");
    await wait(1000); sample("dash_full"); key("KeyW", true); key("ShiftLeft", true);
    await wait(1200);
    // S3: jump -> 15.1 impulse, g 22
    key("Space"); key("Space", true);
    sample("jump0");
    await sampleFor(10, 2);
    await wait(2500); sample("landed");
    // S4: swing hold LMB 4 s -> dock anchor, rope ~32.3
    mouse(0, true); await wait(1200); sample("swing_early");
    await wait(2800); sample("swing_mid");
    // S5: release -> swing-out cap 25 + pop
    mouse(0, false); sample("released");
    await sampleFor(8, 2);
    await wait(2000); sample("after_out");
    // S6: dive hold E 3 s -> terminal -30
    key("Space"); key("Space", true); await wait(600);
    key("KeyE"); await sampleFor(14, 2);
    sample("dive_end"); key("KeyE", true);
    await wait(2000); sample("end");
    console.log("SPLOG DONE " + JSON.stringify(D()));
  })();
  return "runner installed";
}"""

TS0 = time.time()
def ts(): return f"[{time.strftime('%H:%M:%S')} +{time.time()-TS0:.0f}s]"

async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8273)
    ap.add_argument("--out", default=str(ROOT / "report"))
    args = ap.parse_args()
    out = pathlib.Path(args.out); out.mkdir(exist_ok=True)
    handler = lambda *a, **kw: SimpleHTTPRequestHandler(*a, directory=str(ROOT / "mod-spiderman/public"), **kw)
    httpd = ThreadingHTTPServer(("127.0.0.1", args.port), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

    samples, marks, cerr, perr, failed, misc = [], {}, [], [], [], []
    done = {"flag": False}

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True, args=FLAGS)
        page = await browser.new_page(viewport={"width": 160, "height": 90})
        await page.add_init_script(HOOKS)

        def on_console(m):
            try:
                t = m.text
                if not t.startswith("SPLOG "):
                    misc.append(m.type + ": " + t[:120])
                    if m.type in ("warning", "error") or "spiderman" in t:
                        print(ts(), f"cv[{m.type}] {t[:110]}", flush=True)
                if t.startswith("SPLOG "):
                    rest = t[6:]
                    tag, _, payload = rest.partition(" ")
                    try:
                        rec = json.loads(payload)
                    except Exception:
                        rec = {"raw": payload[:200]}
                    if tag == "DONE":
                        done["flag"] = True; marks["DONE"] = rec
                    elif tag == "w":
                        samples.append({"tag": "w", **rec})
                    elif tag.startswith("s_") or ("_" in tag and tag.split("_")[0].isdigit()):
                        samples.append({"tag": tag, **rec})
                    else:
                        marks[tag] = rec
                    print(ts(), f"{tag}: {json.dumps(rec)[:170]}", flush=True)
                elif m.type == "error":
                    cerr.append(t[:300]); print(ts(), "CONSOLE-ERR:", t[:200], flush=True)
            except Exception:
                pass
        def on_pageerror(e):
            perr.append(str(e)[:300]); print(ts(), "PAGEERROR:", str(e)[:200], flush=True)

        page.on("console", on_console)
        page.on("pageerror", on_pageerror)
        page.on("requestfailed", lambda r: failed.append(r.url[:150]))
        page.on("response", lambda r: failed.append(f"{r.url[:150]} -> {r.status}") if r.status >= 400 else None)

        await page.goto(f"http://127.0.0.1:{args.port}/index.html", wait_until="load", timeout=120000)
        await page.wait_for_timeout(7000)
        r = await asyncio.wait_for(page.evaluate(RUNNER), 60)
        print(ts(), "runner install:", r, flush=True)

        async def step(desc, coro, ms=500):
            try:
                await asyncio.wait_for(coro, 30)
                print(ts(), f"step ok: {desc}", flush=True)
            except Exception as e:
                print(ts(), f"STEP-FAIL {desc}: {str(e)[:160]}", flush=True)
            await page.wait_for_timeout(ms)

        await step("KeyG", page.keyboard.press("KeyG"), 1200)
        for _ in range(27):
            await asyncio.wait_for(page.keyboard.press("ArrowRight"), 15)
            await page.wait_for_timeout(40)
        print(ts(), "gallery arrows done", flush=True)
        await step("Enter1", page.keyboard.press("Enter"), 1500)
        await step("KeyY", page.keyboard.press("KeyY"), 5000)
        print(ts(), "=== play ===", flush=True)
        await step("Enter2", page.keyboard.press("Enter"), 500)

        t_end = time.time() + 300
        hb = 0
        while time.time() < t_end and not done["flag"]:
            await asyncio.sleep(2)
            if page.is_closed():
                print(ts(), "PAGE CLOSED (renderer died)", flush=True)
                break
            hb += 1
            if hb % 15 == 0:
                print(ts(), "heartbeat", hb, "samples=", len(samples), "marks=", list(marks), flush=True)

        report = {"run": "v63-engine", "samples": samples, "marks": marks,
                  "console_errors": cerr, "pageerrors": perr,
                  "failed_requests": failed, "misc_tail": misc[-20:],
                  "done": done["flag"]}
        rp = out / "sp-v63-engine-probe.json"
        rp.write_text(json.dumps(report, indent=1))
        print(ts(), "saved", rp, flush=True)
        print(ts(), "SUMMARY: done=", done["flag"], "samples=", len(samples),
              "cerr=", len(cerr), "perr=", len(perr), flush=True)
        await browser.close()

asyncio.run(asyncio.wait_for(main(), timeout=340))
