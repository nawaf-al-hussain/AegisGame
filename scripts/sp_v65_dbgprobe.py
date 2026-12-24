#!/usr/bin/env python3
"""Run the instrumented debug build: cast and dump SPDBG per-frame swing telemetry."""
import argparse, asyncio, json, pathlib, threading, time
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
  const key = (code, up) => (up ? window : document).dispatchEvent(
    new KeyboardEvent(up ? 'keyup' : 'keydown', {code, bubbles: true}));
  const mouse = (button, down) => (down ? document.getElementById('game') : window)
    .dispatchEvent(new MouseEvent(down ? 'mousedown' : 'mouseup', {button, bubbles: true}));
  const wait = ms => new Promise(r => setTimeout(r, ms));
  window.__LMB = down => mouse(0, down);
  window.__t0 = performance.now();
  window.__n = 0; window.__LASTREC = null;
  window.__MARK = name => console.log("SPLOG mk " + JSON.stringify({mark: name, n: window.__n}));
  const D = () => {
    const spd = globalThis.__SPD ? globalThis.__SPD() : null;
    return { n: window.__n, t: +((performance.now() - window.__t0)/1000).toFixed(1),
      stance: spd ? spd.stance : null, swing: spd ? spd.swing : null, rope: spd ? spd.rope : null,
      grounded: spd ? spd.grounded : null, vy: spd ? spd.vy : null, vel: spd ? spd.vel : null,
      pos: spd ? spd.pos : null };
  };
  const tick = () => { window.__n++; window.__LASTREC = D();
    if (!window.__STOP) requestAnimationFrame(tick); };
  requestAnimationFrame(tick);
  (async () => {
    for (let i = 0; i < 240; i++) {
      const s = globalThis.__SPD ? globalThis.__SPD() : null;
      if (s && s.jsMode === "play" && s.suit === 27) break;
      await wait(400);
    }
    const g0 = document.getElementById('guide');
    if (g0 && g0.open) { window.dispatchEvent(new KeyboardEvent('keydown',{code:'Escape',bubbles:true})); await wait(300); }
    await wait(800); window.__MARK("ready");
  })();
  return "ok";
}"""

TS0 = time.time()
def ts(): return f"[{time.strftime('%H:%M:%S')} +{time.time()-TS0:.0f}s]"
def log(m): print(ts(), m, flush=True)

async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8351)
    args = ap.parse_args()
    handler = lambda *a, **kw: SimpleHTTPRequestHandler(*a, directory=str(ROOT / "_feeldebug"), **kw)
    httpd = ThreadingHTTPServer(("127.0.0.1", args.port), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

    dbg = []
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True, args=FLAGS)
        page = await browser.new_page(viewport={"width": 160, "height": 90})
        await page.add_init_script(HOOKS)
        def on_console(m):
            t = m.text
            if t.startswith("SPDBG") or t.startswith("SPLOG"):
                dbg.append(t)
                if t.startswith("SPDBG"):
                    log(t[:190])
        page.on("console", on_console)
        page.on("pageerror", lambda e: log("PAGEERROR: " + str(e)[:200]))

        await page.goto(f"http://127.0.0.1:{args.port}/index.html", wait_until="load", timeout=180000)
        await page.wait_for_timeout(8000)
        await asyncio.wait_for(page.evaluate(RUNNER), 60)
        await asyncio.wait_for(page.keyboard.press("KeyG"), 30); await page.wait_for_timeout(1100)
        for _ in range(27):
            await asyncio.wait_for(page.keyboard.press("ArrowRight"), 15); await page.wait_for_timeout(35)
        await asyncio.wait_for(page.keyboard.press("Enter"), 30); await page.wait_for_timeout(1400)
        await asyncio.wait_for(page.keyboard.press("KeyY"), 30); await page.wait_for_timeout(4600)
        await asyncio.wait_for(page.keyboard.press("Enter"), 30); await page.wait_for_timeout(500)
        async def sev(js, t=20):
            try: return await asyncio.wait_for(page.evaluate(js), t)
            except Exception: return None
        for i in range(60):
            st = await sev("window.__LASTREC", 20)
            if st and st.get("stance") == "Ground": break
            await asyncio.sleep(1.5)
        log("ready: " + json.dumps(await sev("window.__LASTREC", 20) or {})[:140])
        # run forward at speed so the cast has real tangential input
        await page.keyboard.down("KeyW"); await page.keyboard.down("ShiftLeft")
        await page.wait_for_timeout(7000)
        await page.keyboard.up("ShiftLeft"); await page.keyboard.up("KeyW")
        await page.wait_for_timeout(700)
        st = await sev("window.__LASTREC", 20) or {}
        log("pre-cast: " + json.dumps(st)[:140])
        await sev("window.__MARK('cast')", 10)
        await sev("window.__LMB(true)", 25)
        log("cast dispatched — collecting SPDBG")
        # collect for ~90 s of beats
        for i in range(22):
            await asyncio.sleep(4)
            st = await sev("window.__LASTREC", 12)
            if st: log(f"beat {i}: {json.dumps(st)[:130]}")
        # release LMB then continue watching detach/land
        await sev("window.__LMB(false)", 15)
        for i in range(8):
            await asyncio.sleep(4)
            st = await sev("window.__LASTREC", 12)
            if st: log(f"post {i}: {json.dumps(st)[:130]}")
        await browser.close()
    httpd.shutdown()
    out = pathlib.Path(ROOT / "report" / "sp-v65-swing-telemetry.json")
    out.write_text(json.dumps(dbg, indent=1))
    log(f"saved {out} ({len(dbg)} lines)")

asyncio.run(asyncio.wait_for(main(), timeout=460))
