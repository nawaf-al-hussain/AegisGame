#!/usr/bin/env python3
"""Minimal v4 freeze diagnostics: boot to play, then poll main-thread
responsiveness, rAF frame counter, __SPD evolution every few seconds."""
import argparse, asyncio, json, pathlib, threading, time
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.async_api import async_playwright

ROOT = pathlib.Path("/home/z/my-project/AegisGame")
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
"""

TS0 = time.time()
def ts(): return f"[{time.strftime('%H:%M:%S')} +{time.time()-TS0:.0f}s]"

async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8272)
    args = ap.parse_args()
    handler = lambda *a, **kw: SimpleHTTPRequestHandler(*a, directory=str(ROOT / "mod-spiderman/public"), **kw)
    httpd = ThreadingHTTPServer(("127.0.0.1", args.port), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True, args=FLAGS)
        page = await browser.new_page(viewport={"width": 160, "height": 90})
        await page.add_init_script(HOOKS)
        perr = []
        page.on("pageerror", lambda e: (perr.append(str(e)[:300]), print(ts(), "PAGE-ERR:", str(e)[:200])))
        page.on("console", lambda m: print(ts(), "CON:", m.type, m.text[:160]) if m.type in ("error","warning") else None)

        await page.goto(f"http://127.0.0.1:{args.port}/index.html", wait_until="load", timeout=120000)
        await page.wait_for_timeout(6000)
        await page.keyboard.press("KeyG"); await page.wait_for_timeout(1200)
        for _ in range(27):
            await page.keyboard.press("ArrowRight"); await page.wait_for_timeout(40)
        await page.wait_for_timeout(1200)
        await page.keyboard.press("Enter"); await page.wait_for_timeout(1500)
        await page.keyboard.press("KeyY"); await page.wait_for_timeout(5000)
        await page.keyboard.press("Enter")
        print(ts(), "=== play pressed ===")

        for i in range(40):
            await asyncio.sleep(4)
            try:
                r = await asyncio.wait_for(page.evaluate("""() => ({
                  alive: 1+1,
                  frames: window.__frames,
                  spd: globalThis.__SPD ? globalThis.__SPD() : null,
                  spideyReady: globalThis.__spidey ? (globalThis.__spidey.dump ? globalThis.__spidey.dump().ready : '?') : '?',
                })"""), 6)
                spd = r["spd"] or {}
                print(ts(), f"poll{i}: alive={r['alive']} frames={r['frames']} jsMode={spd.get('jsMode')} suit={spd.get('suit')} "
                            f"myaw={spd.get('myaw')} cy={spd.get('cy')} grounded={spd.get('grounded')} pos={spd.get('pos')} spideyReady={r['spideyReady']}")
            except Exception as e:
                print(ts(), f"poll{i}: EVAL FAIL {str(e)[:120]}")
                break
        try:
            await browser.close()
        except Exception:
            pass

asyncio.run(main())
