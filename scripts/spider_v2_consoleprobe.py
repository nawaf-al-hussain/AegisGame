"""Console-pumping hang probe: follows [spstep] logs to find the freeze point."""
import argparse, asyncio, json, pathlib, sys, threading, time
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.async_api import async_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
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
TS0 = time.time()
def ts(): return f"[{time.strftime('%H:%M:%S')} +{time.time()-TS0:.0f}s]"

async def guarded(coro, timeout_s):
    task = asyncio.ensure_future(coro)
    done, _ = await asyncio.wait({task}, timeout=timeout_s)
    if done and task.exception() is None:
        return ("ok", task.result())
    if done:
        return ("error", str(task.exception())[:200])
    return ("timeout", None)

async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8269)
    args = ap.parse_args()
    handler = lambda *a, **kw: SimpleHTTPRequestHandler(*a, directory=str(ROOT / "mod-spiderman/public"), **kw)
    httpd = ThreadingHTTPServer(("127.0.0.1", args.port), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True, args=FLAGS)
        page = await browser.new_page(viewport={"width": 160, "height": 90})
        await page.add_init_script(HOOKS)
        page.on("pageerror", lambda e: print(ts(), "PAGEERROR:", str(e)[:300], flush=True))
        page.on("console", lambda m: print(ts(), "C:", m.text[:200], flush=True)
                if (m.text.startswith("[spstep]") or m.type == "error") else None)

        await page.goto("http://127.0.0.1:%d/index.html" % args.port, wait_until="load", timeout=120000)
        await page.wait_for_timeout(6000)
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
        print(ts(), "=== pressing Enter (play) ===", flush=True)
        await page.keyboard.press("Enter")
        # watch the spstep heartbeat for 90s
        for i in range(30):
            await page.wait_for_timeout(3000)
            st, r = await guarded(page.evaluate("() => window.__frames"), 10)
            print(ts(), f"heartbeat#{i} frames={r if st=='ok' else st}", flush=True)
        await browser.close()

asyncio.run(asyncio.wait_for(main(), timeout=300))
