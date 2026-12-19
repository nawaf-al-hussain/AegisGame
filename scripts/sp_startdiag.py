#!/usr/bin/env python3
"""Track start-button state through the boot flow; try Enter vs click."""
import asyncio, json, pathlib, threading, time
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.async_api import async_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
PORT = 8273
FLAGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
         "--disable-frame-rate-limit"]
HOOKS = """
window.__frames=0;
window.requestAnimationFrame = (function(orig){
  return function(cb){ return orig(function(t){
    window.__frames++;
    setTimeout(function(){ cb(t); }, 450); }); };
})(window.requestAnimationFrame.bind(window));
"""
STATE = """() => {
  const b = document.getElementById('start');
  const spd = globalThis.__SPD ? globalThis.__SPD() : null;
  return {
    mode: document.body.dataset.mode,
    startDisabled: b ? b.disabled : null,
    startLabel: b ? b.firstElementChild.textContent : null,
    overview: document.body.classList.contains('overview'),
    menuHidden: (() => { const m = document.getElementById('menu'); return m ? m.hidden : null; })(),
    jsMode: spd ? spd.jsMode : null,
    myaw: spd ? spd.myaw : null,
    frames: window.__frames
  };
}"""
TS0 = time.time()
def ts(): return f"[{time.strftime('%H:%M:%S')} +{time.time()-TS0:.0f}s]"

async def main():
    handler = lambda *a, **k: SimpleHTTPRequestHandler(*a, directory=str(ROOT / "mod-spiderman" / "public"), **k)
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True, args=FLAGS)
        page = await browser.new_page(viewport={"width": 640, "height": 360})
        await page.add_init_script(HOOKS)
        await page.goto(f"http://127.0.0.1:{PORT}/", wait_until="load", timeout=120000)
        await page.wait_for_timeout(10000)

        async def snap(tag):
            try:
                s = await asyncio.wait_for(page.evaluate(STATE), timeout=8)
                print(ts(), tag, json.dumps(s)[:220])
                return s
            except Exception as e:
                print(ts(), tag, "dead:", str(e)[:70]); return None

        s = await snap("boot")
        if s and s["startDisabled"]:
            print(ts(), "start STILL DISABLED at boot — enable path did not run")
        await page.keyboard.press("KeyG"); await page.wait_for_timeout(1500)
        for _ in range(27):
            await page.keyboard.press("ArrowRight"); await page.wait_for_timeout(40)
        await page.wait_for_timeout(1500)
        await snap("gallery28")
        await page.keyboard.press("Enter"); await page.wait_for_timeout(1800)
        await snap("confirm")
        await page.keyboard.press("KeyY"); await page.wait_for_timeout(7000)
        s = await snap("suitup")
        # strategy 1: Enter again
        await page.keyboard.press("Enter"); await page.wait_for_timeout(3000)
        s = await snap("enter-again")
        if s and s.get("jsMode") != "play":
            # strategy 2: direct click on #start
            try:
                await asyncio.wait_for(page.click("#start", timeout=6000), timeout=10)
            except Exception as e:
                print(ts(), "click failed:", str(e)[:80])
            for i in range(8):
                await page.wait_for_timeout(2500)
                s = await snap(f"after-click-{i}")
                if s and s.get("jsMode") == "play":
                    print(ts(), "REACHED PLAY via click at", i); break
        try: await browser.close()
        except Exception: pass
    srv.shutdown()

asyncio.run(asyncio.wait_for(main(), timeout=180))
