#!/usr/bin/env python3
"""Minimal: click #start directly after boot; poll jsMode/assembly until play."""
import asyncio, json, pathlib, threading, time
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.async_api import async_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
PORT = 8274
FLAGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
         "--disable-frame-rate-limit", "--disable-dev-shm-usage"]
HOOKS = """
try { localStorage.setItem("aegis.settings.32",
  JSON.stringify({video:{preset:"low",resolution:40,shadows:0,adaptive:false}})); } catch(e) {}
window.__frames=0;
window.requestAnimationFrame = (function(orig){
  return function(cb){ return orig(function(t){
    window.__frames++;
    setTimeout(function(){ cb(t); }, 100); }); };
})(window.requestAnimationFrame.bind(window));
"""
STATE = """() => {
  const spd = globalThis.__SPD ? globalThis.__SPD() : null;
  return { mode: document.body.dataset.mode, jsMode: spd ? spd.jsMode : null,
           myaw: spd ? spd.myaw : null, mode_sp: spd ? spd.mode : null,
           pos: spd ? spd.pos : null, frames: window.__frames };
}"""
TS0 = time.time()
def ts(): return f"[{time.strftime('%H:%M:%S')} +{time.time()-TS0:.0f}s]"

async def main():
    handler = lambda *a, **k: SimpleHTTPRequestHandler(*a, directory=str(ROOT / "mod-spiderman" / "public"), **k)
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True, args=FLAGS)
        page = await browser.new_page(viewport={"width": 480, "height": 270})
        await page.add_init_script(HOOKS)
        await page.goto(f"http://127.0.0.1:{PORT}/", wait_until="load", timeout=120000)
        await page.wait_for_timeout(9000)

        async def snap(tag):
            try:
                s = await asyncio.wait_for(page.evaluate(STATE), timeout=8)
                print(ts(), tag, json.dumps(s)[:180])
                return s
            except Exception as e:
                print(ts(), tag, "dead:", str(e)[:60]); return None

        await snap("boot")
        try:
            await asyncio.wait_for(page.click("#start", timeout=5000, force=True), timeout=8)
            print(ts(), "clicked #start")
        except Exception as e:
            print(ts(), "click failed:", str(e)[:90])
        reached = False
        for i in range(20):
            await page.wait_for_timeout(3000)
            s = await snap(f"p{i}")
            if s and s.get("jsMode") == "play":
                print(ts(), "REACHED PLAY"); reached = True
                break
        print(ts(), "RESULT:", "PLAY" if reached else "STALL")
        try: await browser.close()
        except Exception: pass
    srv.shutdown()

asyncio.run(asyncio.wait_for(main(), timeout=180))
