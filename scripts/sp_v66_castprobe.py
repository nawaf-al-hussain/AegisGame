#!/usr/bin/env python3
"""v6.6 cast probe: why does the swing cast not attach on the spawn rooftop?

Three dispatch experiments against the identical local v6.6 bundle:
  A) REAL CDP input (page.mouse, isTrusted=true) held down while watching
  B) synthetic in-page mousedown on #game (the harness recipe)
  C) synthetic mousedown dispatched straight at the canvas child if any
Each beat logs the full in-page state (incl. refusal counter swRefuse,
clearance surface swSurf, reel flag) so refusal-vs-no-delivery is decided.
"""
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
  const mouse = (button, down, el) => (el || (down ? document.getElementById('game') : window))
    .dispatchEvent(new MouseEvent(down ? 'mousedown' : 'mouseup', {button, bubbles: true}));
  const wait = ms => new Promise(r => setTimeout(r, ms));
  window.__LMB = (down, el) => mouse(0, down, el);
  window.__t0 = performance.now(); window.__n = 0; window.__LAST = null;
  window.__DIAG = () => ({ hasGame: !!document.getElementById('game'),
    gameTag: document.getElementById('game') ? document.getElementById('game').tagName : null,
    childCanvas: !!(document.getElementById('game') && document.getElementById('game').querySelector('canvas')) });
  const D = () => { const spd = globalThis.__SPD ? globalThis.__SPD() : null; if (!spd) return null;
    return { n: window.__n, t: +((performance.now() - window.__t0)/1000).toFixed(1),
      mode: spd.mode, swing: spd.swing, rope: spd.rope, grounded: spd.grounded, vy: spd.vy, vel: spd.vel,
      pos: spd.pos, ov: (globalThis.__spidey && globalThis.__spidey.dump ? globalThis.__spidey.dump().ov : null),
      stance: spd.stance, ref: spd.swRefuse, surf: spd.swSurf, reel: spd.swReel }; };
  const tick = () => { window.__n++; window.__LAST = D();
    if (!window.__STOP) requestAnimationFrame(tick); };
  requestAnimationFrame(tick);
  window.addEventListener("mousedown", e => console.log("SPLOG wincap trusted=" + e.isTrusted + " target=" + (e.target && e.target.id)), true);
  const ge = document.getElementById('game');
  if (ge) ge.addEventListener("mousedown", e => console.log("SPLOG gamedown trusted=" + e.isTrusted));
  (async () => {
    for (let i = 0; i < 240; i++) { const s = globalThis.__SPD ? globalThis.__SPD() : null;
      if (s && s.jsMode === "play" && s.suit === 27) break; await wait(400); }
    const g0 = document.getElementById('guide');
    if (g0 && g0.open) { window.dispatchEvent(new KeyboardEvent('keydown',{code:'Escape',bubbles:true})); await wait(300); }
    await wait(800); console.log("SPLOG mk ready");
  })();
  return "ok";
}"""
TS0 = time.time()
def ts(): return f"[{time.strftime('%H:%M:%S')} +{time.time()-TS0:.0f}s]"
def log(m): print(ts(), m, flush=True)

async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8377)
    ap.add_argument("--out", default=str(ROOT / "report/sp-v66-castprobe.json"))
    args = ap.parse_args()
    handler = lambda *a, **kw: SimpleHTTPRequestHandler(*a, directory=str(ROOT / "_feeldebug-v66"), **kw)
    httpd = ThreadingHTTPServer(("127.0.0.1", args.port), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

    beats = []
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True, args=FLAGS)
        page = await browser.new_page(viewport={"width": 320, "height": 180})
        await page.add_init_script(HOOKS)
        def on_console(m):
            if m.text.startswith("SPLOG") or m.text.startswith("SPDBG"): beats.append(m.text); log(m.text[:150])
        page.on("console", on_console)
        page.on("pageerror", lambda e: log("PAGEERROR: " + str(e)[:200]))

        await page.goto(f"http://127.0.0.1:{args.port}/index.html", wait_until="load", timeout=180000)
        await page.wait_for_timeout(8000)
        log("runner: " + str(await asyncio.wait_for(page.evaluate(RUNNER), 60)))
        await asyncio.wait_for(page.keyboard.press("KeyG"), 30); await page.wait_for_timeout(1100)
        for _ in range(27):
            await asyncio.wait_for(page.keyboard.press("ArrowRight"), 15); await page.wait_for_timeout(35)
        await asyncio.wait_for(page.keyboard.press("Enter"), 30); await page.wait_for_timeout(1400)
        await asyncio.wait_for(page.keyboard.press("KeyY"), 30); await page.wait_for_timeout(4600)
        await asyncio.wait_for(page.keyboard.press("Enter"), 30); await page.wait_for_timeout(500)
        async def sev(js, t=20):
            try: return await asyncio.wait_for(page.evaluate(js), t)
            except Exception as e: return "ERR " + str(e)[:80]
        for i in range(60):
            st = await sev("window.__LAST", 20)
            if st and isinstance(st, dict) and st.get("grounded") and st.get("vel") is not None: break
            await asyncio.sleep(1.5)
        log("diag: " + json.dumps(await sev("window.__DIAG()", 15)))
        log("ready: " + json.dumps(await sev("window.__LAST", 15) or {})[:170])
        await page.keyboard.down("KeyW"); await page.keyboard.down("ShiftLeft")
        await page.wait_for_timeout(6000)
        await page.keyboard.up("ShiftLeft"); await page.keyboard.up("KeyW")
        await page.wait_for_timeout(600)
        log("pre-cast: " + json.dumps(await sev("window.__LAST", 15) or {})[:170])

        async def watch(name, secs):
            for i in range(int(secs / 4)):
                await asyncio.sleep(4)
                st = await sev("window.__LAST", 12)
                log(f"{name} {i}: " + json.dumps(st or {})[:170])
        # A) REAL CDP mouse input
        await page.mouse.move(160, 90)
        await page.mouse.down()
        await watch("REAL", 24)
        await page.mouse.up()
        await page.wait_for_timeout(1500)
        # B) synthetic #game mousedown
        await sev("window.__LMB(true)", 15)
        await watch("SYN", 24)
        await sev("window.__LMB(false)", 15)
        # C) synthetic on a canvas child (if #game has one)
        await sev("window.__LMB(true, (document.getElementById('game')||{}).querySelector ? document.getElementById('game').querySelector('canvas') : null)", 15)
        await watch("CVS", 18)
        await sev("window.__LMB(false)", 15)
        await browser.close()
    httpd.shutdown()
    out = pathlib.Path(args.out); out.write_text(json.dumps(beats, indent=1))
    log(f"saved {out} ({len(beats)} lines)")

asyncio.run(asyncio.wait_for(main(), timeout=420))
