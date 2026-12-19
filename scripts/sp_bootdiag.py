#!/usr/bin/env python3
"""Diagnose why the shell stays jsMode=home after the suit-up/start keys.
Polls mode state, open dialogs, focused element; retries Enter variants."""
import asyncio, json, pathlib, threading, time
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.async_api import async_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
PORT = 8272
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
POLL = """() => ({
  jsMode: globalThis.__SPD ? (globalThis.__SPD().jsMode || null) : null,
  myaw: globalThis.__SPD ? (globalThis.__SPD().myaw) : null,
  dialogs: document.querySelectorAll('dialog[open]').length,
  dialogTags: [...document.querySelectorAll('dialog[open]')].map(d => d.id || d.className).slice(0,3),
  overlays: [...document.querySelectorAll('div,section')].filter(e => {
      const s = getComputedStyle(e);
      return s.position === 'fixed' && s.display !== 'none' && parseInt(s.zIndex||0) > 50;
  }).map(e => (e.id || e.className || '?') + '|' + e.textContent.trim().slice(0, 30)).slice(0, 5),
  active: document.activeElement ? (document.activeElement.id || document.activeElement.tagName) : null,
  frames: window.__frames
})"""

TS0 = time.time()
def ts(): return f"[{time.strftime('%H:%M:%S')} +{time.time()-TS0:.0f}s]"

async def main():
    logs = []
    handler = lambda *a, **k: SimpleHTTPRequestHandler(*a, directory=str(ROOT / "mod-spiderman" / "public"), **k)
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True, args=FLAGS)
        page = await browser.new_page(viewport={"width": 640, "height": 360})
        await page.add_init_script(HOOKS)
        page.on("console", lambda m: logs.append(f"{m.type}: {m.text[:200]}"))
        page.on("pageerror", lambda e: logs.append(f"PAGEERROR: {str(e)[:200]}"))
        await page.goto(f"http://127.0.0.1:{PORT}/", wait_until="load", timeout=120000)
        await page.wait_for_timeout(12000)

        async def snap(tag):
            try:
                s = await asyncio.wait_for(page.evaluate(POLL), timeout=10)
                print(ts(), tag, json.dumps(s)[:280])
                return s
            except Exception as e:
                print(ts(), tag, "dead:", str(e)[:80])
                return None

        await snap("boot")
        # click canvas center to ensure key focus
        try:
            await page.mouse.click(320, 180); await page.wait_for_timeout(500)
        except Exception as e: print("click dead", str(e)[:60])

        await page.keyboard.press("KeyG"); await page.wait_for_timeout(1500)
        for _ in range(27):
            await page.keyboard.press("ArrowRight"); await page.wait_for_timeout(40)
        await page.wait_for_timeout(1500)
        await snap("gallery-28")
        await page.keyboard.press("Enter"); await page.wait_for_timeout(1500)
        await snap("after-confirm")
        await page.keyboard.press("KeyY"); await page.wait_for_timeout(6000)
        s1 = await snap("after-suitup")
        await page.keyboard.press("Enter")
        for i in range(12):
            await page.wait_for_timeout(2500)
            s = await snap(f"poll{i}")
            if s and s.get("jsMode") == "play":
                print(ts(), "REACHED PLAY at poll", i)
                break
        (ROOT / "report" / "sp-bootdiag.json").write_text(json.dumps({"logs": logs}, indent=1))
        try: await browser.close()
        except Exception: pass
    srv.shutdown()

asyncio.run(asyncio.wait_for(main(), timeout=220))
