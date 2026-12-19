"""Diagnose the post-suit-up hang: poll frame heartbeat + game mode."""
import argparse, asyncio, json, pathlib, sys, threading, time
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.async_api import async_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
FLAGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
         "--disable-frame-rate-limit", "--enable-logging=stderr"]
HOOKS = """
window.__frames=0;
window.__frameT=[];
window.requestAnimationFrame = (function(orig){
  return function(cb){ return orig(function(t){
    window.__frames++;
    if (window.__frameT.length < 400) window.__frameT.push(performance.now());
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
    ap.add_argument("--port", type=int, default=8268)
    args = ap.parse_args()
    handler = lambda *a, **kw: SimpleHTTPRequestHandler(*a, directory=str(ROOT / "mod-spiderman/public"), **kw)
    httpd = ThreadingHTTPServer(("127.0.0.1", args.port), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{args.port}/index.html"

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True, args=FLAGS)
        page = await browser.new_page(viewport={"width": 160, "height": 90})
        await page.add_init_script(HOOKS)
        page.on("pageerror", lambda e: print(ts(), "PAGEERROR:", str(e)[:300], flush=True))
        page.on("console", lambda m: print(ts(), "CONSOLE-" + m.type + ":", m.text[:220], flush=True) if m.type in ("error", "warning") else None)

        await page.goto(url, wait_until="load", timeout=120000)
        await page.wait_for_timeout(7000)

        async def poll(tag, n=6, gap=3000):
            for i in range(n):
                st, r = await guarded(page.evaluate("() => ({f: window.__frames, ft: window.__frameT.length ? performance.now() - window.__frameT[window.__frameT.length-1] : -1, spd: globalThis.__SPD ? globalThis.__SPD() : null})"), 8)
                print(ts(), f"poll[{tag}#{i}]", st, json.dumps(r)[:260] if st == "ok" else r, flush=True)
                await page.wait_for_timeout(gap)

        await poll("boot", 4)
        await page.keyboard.press("KeyG")
        await page.wait_for_timeout(1200)
        for _ in range(27):
            await page.keyboard.press("ArrowRight")
            await page.wait_for_timeout(40)
        await page.wait_for_timeout(1200)
        await poll("gallery", 3)
        await page.keyboard.press("Enter")
        await page.wait_for_timeout(2000)
        await poll("podium", 4)
        await page.keyboard.press("KeyY")
        await page.wait_for_timeout(5500)
        await poll("suitup", 6)
        await page.keyboard.press("Enter")
        await page.wait_for_timeout(2500)
        await poll("play", 10)
        await browser.close()

asyncio.run(asyncio.wait_for(main(), timeout=900))
