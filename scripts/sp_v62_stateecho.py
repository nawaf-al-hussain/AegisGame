#!/usr/bin/env python3
"""State echo: enter play, then dump full spider state every 2 s for 60 s.
Diagnoses why __spStep never steps (myaw null): cutscene? spider mode? death?"""
import asyncio, json, pathlib, sys, threading, time
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.async_api import async_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
FLAGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
         "--disable-frame-rate-limit"]
HOOKS = """
try { localStorage.setItem("aegis.settings.32",
  JSON.stringify({video:{preset:"low",resolution:50,shadows:0,adaptive:false}})); } catch(e) {}
window.requestAnimationFrame = (function(orig){
  return function(cb){ return orig(function(t){
    setTimeout(function(){ cb(t); }, 150); }); };
})(window.requestAnimationFrame.bind(window));
"""
RUNNER = r"""() => {
  const L = (tag, obj) => console.log("SPLOG " + tag + " " + JSON.stringify(obj));
  const D = () => {
    const spd = globalThis.__SPD ? globalThis.__SPD() : null;
    const sp = globalThis.__spidey && globalThis.__spidey.dump ? globalThis.__spidey.dump() : null;
    return {spd, clip: sp ? sp.clip : null, clipT: sp ? sp.clipTime : null,
            cutscene: sp ? sp.cutscene : null, ready: sp ? sp.ready : null,
            spiderMode: spd ? spd.mode : null, t: +((performance.now()-(window.__t0||performance.now()))/1000).toFixed(1)};
  };
  const wait = ms => new Promise(r => setTimeout(r, ms));
  window.__t0 = performance.now();
  (async () => {
    for (let i = 0; i < 160; i++) {
      const s = globalThis.__SPD ? globalThis.__SPD() : null;
      if (s && s.jsMode === "play") break;
      await wait(500);
    }
    await wait(1000);
    for (let i = 0; i < 30; i++) { L("e", D()); await wait(2000); }
    console.log("SPLOG DONE {}");
  })();
  return "ok";
}"""

TS0 = time.time()
def ts(): return f"[{time.strftime('%H:%M:%S')} +{time.time()-TS0:.0f}s]"

async def main():
    port = 8273
    handler = lambda *a, **kw: SimpleHTTPRequestHandler(*a, directory=str(ROOT / "mod-spiderman/public"), **kw)
    httpd = ThreadingHTTPServer(("127.0.0.1", port), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    lines = []
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True, args=FLAGS)
        page = await browser.new_page(viewport={"width": 160, "height": 90})
        await page.add_init_script(HOOKS)
        page.on("console", lambda m: lines.append(m.text) or (m.text.startswith("SPLOG") and print(ts(), m.text[:220], flush=True)))
        page.on("pageerror", lambda e: print(ts(), "PAGEERROR:", str(e)[:200], flush=True))
        await page.goto(f"http://127.0.0.1:{port}/index.html", wait_until="load", timeout=120000)
        await page.wait_for_timeout(7000)
        await asyncio.wait_for(page.evaluate(RUNNER), 60)
        await page.keyboard.press("KeyG"); await page.wait_for_timeout(1200)
        for _ in range(27):
            await page.keyboard.press("ArrowRight"); await page.wait_for_timeout(40)
        await page.wait_for_timeout(1200)
        try: await asyncio.wait_for(page.keyboard.press("Enter"), 45)
        except Exception as e: print(ts(), "ENTER1-FAIL", str(e)[:100], flush=True)
        await page.wait_for_timeout(3000)
        try: await asyncio.wait_for(page.keyboard.press("KeyY"), 60)
        except Exception as e: print(ts(), "Y-FAIL", str(e)[:100], flush=True)
        print(ts(), "Y sent", flush=True)
        await page.wait_for_timeout(8000)
        try: await asyncio.wait_for(page.keyboard.press("Enter"), 30)
        except Exception as e: print(ts(), "ENTER2-FAIL", str(e)[:100], flush=True)
        print(ts(), "entered, sampling...", flush=True)
        await asyncio.sleep(75)
        await browser.close()
    pathlib.Path(ROOT/"report"/"sp-v62-stateecho.json").write_text(json.dumps({"lines": lines[-80:]}, indent=1))
    print(ts(), "saved", flush=True)

asyncio.run(asyncio.wait_for(main(), timeout=300))
