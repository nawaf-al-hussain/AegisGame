#!/usr/bin/env python3
"""v6.5 swing-freeze profiler: CDP sampling profiler across the LMB cast.

Flow: local v6.5 build -> boot -> play -> walk 6 s -> Profiler.start -> LMB cast
-> 45 s of beats (1+1 with timeouts, classify freeze) -> Profiler.stop (long
timeout). Prints top self-time functions from the profile.
"""
import argparse, asyncio, json, pathlib, sys, threading, time, collections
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
  window.__t0 = performance.now();
  window.__n = 0;
  window.__LASTREC = null;
  window.__MARK = name => console.log("SPLOG mk " + JSON.stringify({mark: name, n: window.__n}));
  window.__LMB = down => mouse(0, down);
  const D = () => {
    const spd = globalThis.__SPD ? globalThis.__SPD() : null;
    const sp = globalThis.__spidey && globalThis.__spidey.dump ? globalThis.__spidey.dump() : null;
    return { n: window.__n, t: +((performance.now() - window.__t0)/1000).toFixed(1),
      clip: sp ? sp.clip : null, stance: spd ? spd.stance : null,
      swing: spd ? spd.swing : null, grounded: spd ? spd.grounded : null,
      vy: spd ? spd.vy : null, vel: spd ? spd.vel : null, pos: spd ? spd.pos : null };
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
    if (g0 && g0.open) { window.dispatchEvent(new KeyboardEvent('keydown', {code:'Escape', bubbles:true})); await wait(300); }
    await wait(800);
    window.__MARK("ready");
  })();
  return "ok";
}"""

TS0 = time.time()
def ts(): return f"[{time.strftime('%H:%M:%S')} +{time.time()-TS0:.0f}s]"
def log(m): print(ts(), m, flush=True)

def top_functions(profile, n=18):
    nodes = {x["id"]: x for x in profile.get("nodes", [])}
    self_us = collections.Counter()
    for sid in profile.get("samples", []):
        nd = nodes.get(sid)
        if nd: self_us[(nd["callFrame"]["functionName"] or "(anonymous)",
                        nd["callFrame"]["url"].split("/")[-1],
                        nd["callFrame"].get("lineNumber", -1))] += 1
    total = sum(self_us.values()) or 1
    out = []
    for (fn, url, ln), c in self_us.most_common(n):
        out.append(f"{c/total*100:5.1f}%  {fn or '(anon)'}  {url}:{ln}")
    return out, total

async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8331)
    args = ap.parse_args()
    handler = lambda *a, **kw: SimpleHTTPRequestHandler(*a, directory=str(ROOT / "mod-spiderman/public"), **kw)
    httpd = ThreadingHTTPServer(("127.0.0.1", args.port), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True, args=FLAGS)
        page = await browser.new_page(viewport={"width": 160, "height": 90})
        await page.add_init_script(HOOKS)
        cdp = await page.context.new_cdp_session(page)
        errs = []
        page.on("console", lambda m: errs.append(m.text[:150]) if m.type == "error" else None)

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
            if i % 8 == 0: log(f"wait ground i={i}: {json.dumps(st)[:120] if st else 'eval-timeout'}")
            await asyncio.sleep(1.5)
        st = await sev("window.__LASTREC", 20) or {}
        log("play ready: " + json.dumps(st)[:150])

        # walk to prime speed
        await page.keyboard.down("KeyW"); await page.wait_for_timeout(6000); await page.keyboard.up("KeyW")
        await page.wait_for_timeout(1200)
        st = await sev("window.__LASTREC", 20) or {}
        log("after walk: " + json.dumps(st)[:150])

        # start profiler while healthy
        await cdp.send("Profiler.enable")
        try: await cdp.send("Profiler.setSamplingInterval", {"interval": 500})
        except Exception: pass
        await cdp.send("Profiler.start")
        log("profiler started")

        await asyncio.wait_for(page.evaluate("window.__MARK('cast')"), 10)
        await sev("window.__LMB(true)", 25)
        log("cast dispatched")

        misses = 0; frozen_at = None
        for i in range(14):
            await asyncio.sleep(3)
            try:
                await asyncio.wait_for(page.evaluate("1+1"), 12)
                st = await sev("window.__LASTREC", 12) or {}
                log(f"beat {i}: n={st.get('n')} clip={st.get('clip')} stance={st.get('stance')} swing={st.get('swing')} vel={st.get('vel')} vy={st.get('vy')}")
            except Exception:
                misses += 1
                log(f"beat {i}: evaluate TIMEOUT ({misses})")
                if misses >= 2 and frozen_at is None:
                    frozen_at = i
        # stop profiler (long timeout — it executes when the main thread yields)
        prof = None
        try:
            prof = await asyncio.wait_for(cdp.send("Profiler.stop"), timeout=240)
            log("profiler stopped OK")
        except Exception as e:
            log(f"Profiler.stop TIMEOUT -> main thread never yielded again (true deadlock): {str(e)[:80]}")
        if prof:
            tops, total = top_functions(prof)
            log(f"profile samples: {total}")
            for line in tops: log("  " + line)
            pathlib.Path(ROOT / "report" / "sp-v65-freeze-profile.json").write_text(json.dumps(prof)[:2000000])
            pathlib.Path(ROOT / "report" / "sp-v65-freeze-profile-top.txt").write_text("\n".join(tops))
        log(f"frozen_at={frozen_at} console_errors={len(errs)}")
        await browser.close()
    httpd.shutdown()

asyncio.run(asyncio.wait_for(main(), timeout=520))
