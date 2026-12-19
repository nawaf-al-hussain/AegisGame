#!/usr/bin/env python3
"""Resilient: boot LIVE site, stream console to file immediately,
guarded short evaluates only. Diagnose spider model load failure."""
import asyncio, json, pathlib, time
from playwright.async_api import async_playwright

URL = "https://aegisgame-spiderman.vercel.app"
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
OUT = pathlib.Path("report/sp-loadtrail.json")
logs = []
TS0 = time.time()

async def guard(page, expr, t=8):
    try:
        task = asyncio.ensure_future(page.evaluate(expr))
        done, _ = await asyncio.wait({task}, timeout=t)
        if done and task.exception() is None:
            return task.result()
        return f"<{('timeout' if not done else 'err: ' + str(task.exception())[:100])}>"
    except Exception as e:
        return f"<dead: {str(e)[:80]}>"

async def main():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True, args=FLAGS)
        page = await browser.new_page(viewport={"width": 640, "height": 360})
        await page.add_init_script(HOOKS)
        page.on("console", lambda m: (logs.append(f"{m.type}: {m.text[:400]}"),
                                       OUT.write_text(json.dumps({"logs": logs, "t": time.time()-TS0}, indent=1))))
        page.on("pageerror", lambda e: (logs.append(f"PAGEERROR: {str(e)[:400]}"),
                                         OUT.write_text(json.dumps({"logs": logs, "t": time.time()-TS0}, indent=1))))
        page.on("response", lambda r: logs.append(f"HTTP {r.status} {r.url[:140]}") if r.status >= 400 else None)

        await page.goto(URL, wait_until="load", timeout=120000)
        for i in range(6):
            await page.wait_for_timeout(3000)
            OUT.write_text(json.dumps({"logs": logs, "t": time.time()-TS0}, indent=1))
        f1 = await guard(page, "() => window.__frames")
        print("frames:", f1)
        # try entering play mode quickly
        try:
            await asyncio.wait_for(page.keyboard.press("KeyY"), timeout=5)
            await page.wait_for_timeout(4000)
            await asyncio.wait_for(page.keyboard.press("Enter"), timeout=5)
        except Exception as e:
            print("keys dead:", str(e)[:80])
        for i in range(3):
            try:
                await page.wait_for_timeout(3000)
            except Exception:
                break
            OUT.write_text(json.dumps({"logs": logs, "t": time.time()-TS0}, indent=1))
        spd = await guard(page, "() => globalThis.__SPD ? globalThis.__SPD() : null", 8)
        print("SPD:", json.dumps(spd)[:400] if not isinstance(spd, str) else spd)
        dump = await guard(page, "() => globalThis.__spidey?.dump?.() || null", 8)
        OUT.write_text(json.dumps({"logs": logs, "spd": spd, "dump": dump, "t": time.time()-TS0}, indent=1))
        try: await browser.close()
        except Exception: pass

asyncio.run(asyncio.wait_for(main(), timeout=150))
