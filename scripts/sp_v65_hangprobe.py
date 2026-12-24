#!/usr/bin/env python3
"""v6.5 swing-cast hang probe: is the main thread blocked after LMB cast?

Experiments (each in its own browser):
  exp A: production URL, walk 6 s, LMB cast, watchdog evaluates
  exp B: local serve of the SAME v6.5 bundle, walk 6 s, LMB cast, watchdog
  exp C: local serve, NO walk (fresh spawn), LMB cast, watchdog

Watchdog: every 3 s run evaluate("1+1") with a 12 s hard timeout.
3 consecutive timeouts => PAGE-FROZEN (main thread blocked synchronously).
Also logs __LAST() sample state between beats.
"""
import argparse, asyncio, json, pathlib, sys, threading, time
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.async_api import async_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
PROD = "https://aegisgame-spiderman.vercel.app/"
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
  const L = (tag, obj) => console.log("SPLOG " + tag + " " + JSON.stringify(obj));
  const key = (code, up) => (up ? window : document).dispatchEvent(
    new KeyboardEvent(up ? 'keyup' : 'keydown', {code, bubbles: true}));
  const mouse = (button, down) => (down ? document.getElementById('game') : window)
    .dispatchEvent(new MouseEvent(down ? 'mousedown' : 'mouseup', {button, bubbles: true}));
  const wait = ms => new Promise(r => setTimeout(r, ms));
  window.__t0 = performance.now();
  window.__n = 0;
  window.__LASTREC = null;
  window.__MARK = name => L("mk", {mark: name, n: window.__n});
  window.__LMB = down => mouse(0, down);
  const D = () => {
    const spd = globalThis.__SPD ? globalThis.__SPD() : null;
    const sp = globalThis.__spidey && globalThis.__spidey.dump ? globalThis.__spidey.dump() : null;
    return { n: window.__n, t: +((performance.now() - window.__t0)/1000).toFixed(1),
      clip: sp ? sp.clip : null, ov: sp ? sp.ov : null, stance: spd ? spd.stance : null,
      swing: spd ? spd.swing : null, rope: spd ? spd.rope : null, grounded: spd ? spd.grounded : null,
      vy: spd ? spd.vy : null, vel: spd ? spd.vel : null, pos: spd ? spd.pos : null,
      myaw: spd ? spd.myaw : null };
  };
  const tick = () => {
    window.__n++;
    window.__LASTREC = D();
    if (!window.__STOP) requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
  (async () => {
    for (let i = 0; i < 240; i++) {
      const s = globalThis.__SPD ? globalThis.__SPD() : null;
      if (s && s.jsMode === "play" && s.suit === 27) break;
      if (i % 10 === 0) L("w", {i, spd: s ? {mode: s.jsMode, suit: s.suit} : null});
      await wait(400);
    }
    const g0 = document.getElementById('guide');
    if (g0 && g0.open) {
      window.dispatchEvent(new KeyboardEvent('keydown', {code: 'Escape', bubbles: true}));
      await wait(300);
    }
    await wait(800);
    window.__MARK("ready");
    console.log("SPLOG RUNNER_READY " + JSON.stringify(D()));
  })();
  return "runner installed";
}"""

TS0 = time.time()
def ts(): return f"[{time.strftime('%H:%M:%S')} +{time.time()-TS0:.0f}s]"
def log(m): print(ts(), m, flush=True)

async def run_exp(pw, exp, target_url, walk_s, port, results):
    httpd = None
    if target_url.startswith("http://127"):
        handler = lambda *a, **kw: SimpleHTTPRequestHandler(*a, directory=str(ROOT / "mod-spiderman/public"), **kw)
        httpd = ThreadingHTTPServer(("127.0.0.1", port), handler)
        threading.Thread(target=httpd.serve_forever, daemon=True).start()

    browser = await pw.chromium.launch(headless=True, args=FLAGS)
    page = await browser.new_page(viewport={"width": 160, "height": 90})
    await page.add_init_script(HOOKS)
    rec = {"exp": exp, "url": target_url, "walk_s": walk_s, "console_errors": 0,
           "events": [], "frozen": None, "last_state": None}
    def on_console(m):
        t = m.text
        if m.type == "error":
            rec["console_errors"] += 1; rec["events"].append("CERR " + t[:120]); log(f"[{exp}] CERR {t[:100]}")
        elif t.startswith("SPLOG "):
            tag, _, payload = t[6:].partition(" ")
            try: r = json.loads(payload)
            except Exception: r = {"raw": payload[:100]}
            if tag == "mk":
                rec["events"].append(f"MARK {r.get('mark')} n={r.get('n')}")
                log(f"[{exp}] MARK {r.get('mark')} n={r.get('n')}")
            elif tag == "RUNNER_READY":
                rec["events"].append("READY"); log(f"[{exp}] runner ready")
            elif tag == "w":
                pass
            else:
                rec["events"].append(f"{tag} {json.dumps(r)[:140]}")
                log(f"[{exp}] {tag} {json.dumps(r)[:140]}")
    page.on("console", on_console)
    page.on("pageerror", lambda e: (rec["events"].append("PAGEERR " + str(e)[:120]), log(f"[{exp}] PAGEERR {str(e)[:100]}")))

    try:
        await page.goto(target_url, wait_until="load", timeout=180000)
        await page.wait_for_timeout(8000)
        await asyncio.wait_for(page.evaluate(RUNNER), 60)
        await asyncio.wait_for(page.keyboard.press("KeyG"), 30); await page.wait_for_timeout(1100)
        for _ in range(27):
            await asyncio.wait_for(page.keyboard.press("ArrowRight"), 15)
            await page.wait_for_timeout(35)
        await asyncio.wait_for(page.keyboard.press("Enter"), 30); await page.wait_for_timeout(1400)
        await asyncio.wait_for(page.keyboard.press("KeyY"), 30); await page.wait_for_timeout(4600)
        await asyncio.wait_for(page.keyboard.press("Enter"), 30); await page.wait_for_timeout(400)
        log(f"[{exp}] play entered")
        # wait until sample state available
        for _ in range(40):
            try:
                st = await asyncio.wait_for(page.evaluate("window.__LASTREC"), 15)
                if st and st.get("stance") == "Ground": break
            except Exception:
                pass
            await asyncio.sleep(1)
        st = await asyncio.wait_for(page.evaluate("window.__LASTREC"), 15)
        rec["last_state"] = st
        log(f"[{exp}] pre-experiment state: {json.dumps(st)[:180]}")

        if walk_s > 0:
            await asyncio.wait_for(page.evaluate("window.__MARK('walk')"), 10)
            await page.keyboard.down("KeyW")
            await page.wait_for_timeout(walk_s * 1000)
            await page.keyboard.up("KeyW")
            await page.wait_for_timeout(1500)
            st = await asyncio.wait_for(page.evaluate("window.__LASTREC"), 15)
            log(f"[{exp}] after walk: {json.dumps(st)[:180]}")

        # THE CAST
        await asyncio.wait_for(page.evaluate("window.__MARK('cast')"), 10)
        try:
            await asyncio.wait_for(page.evaluate("window.__LMB(true)"), 20)
            log(f"[{exp}] LMB dispatched (returned)")
        except Exception as e:
            rec["frozen"] = "LMB evaluate itself timed out"
            log(f"[{exp}] LMB evaluate TIMEOUT -> main thread blocked during cast handler")
        # watchdog
        misses = 0
        for i in range(30):
            await asyncio.sleep(3)
            try:
                beat = await asyncio.wait_for(page.evaluate("1+1"), 12)
                st = await asyncio.wait_for(page.evaluate("window.__LASTREC"), 12)
                rec["last_state"] = st
                misses = 0
                if i % 2 == 0:
                    log(f"[{exp}] beat {i}: n={st.get('n')} clip={st.get('clip')} ov={st.get('ov')} stance={st.get('stance')} swing={st.get('swing')} vel={st.get('vel')} vy={st.get('vy')}")
                if st and st.get("swing") is True and not rec["events"] or (st and st.get("swing") is True):
                    if not any("ATTACHED" in e for e in rec["events"]):
                        rec["events"].append("ATTACHED"); log(f"[{exp}] *** ATTACHED *** {json.dumps(st)[:180]}")
                if st and st.get("swing") is False and any("ATTACHED" in e for e in rec["events"]) and i > 4:
                    rec["events"].append("DETACHED"); log(f"[{exp}] detached: {json.dumps(st)[:150]}")
                    break
            except Exception:
                misses += 1
                log(f"[{exp}] beat {i}: evaluate TIMEOUT ({misses}/3)")
                if misses >= 3:
                    rec["frozen"] = f"main thread blocked after cast (beat {i})"
                    log(f"[{exp}] *** PAGE FROZEN: {rec['frozen']} ***")
                    break
        if rec["frozen"] is None and not any("DETACHED" in e for e in rec["events"]):
            rec["frozen"] = "no-freeze-observed (watchdog window elapsed)"
    except Exception as e:
        rec["frozen"] = rec["frozen"] or f"exception: {str(e)[:150]}"
        log(f"[{exp}] EXCEPTION {str(e)[:150]}")
    finally:
        results.append(rec)
        try: await browser.close()
        except Exception: pass
        if httpd:
            httpd.shutdown()

async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8311)
    ap.add_argument("--out", default=str(ROOT / "report"))
    args = ap.parse_args()
    results = []
    async with async_playwright() as pw:
        await run_exp(pw, "A-prod-walk6", PROD, 6, args.port, results)
        await run_exp(pw, "B-local-walk6", f"http://127.0.0.1:{args.port}/index.html", 6, args.port, results)
        await run_exp(pw, "C-local-nowalk", f"http://127.0.0.1:{args.port}/index.html", 0, args.port, results)
    out = pathlib.Path(args.out); out.mkdir(exist_ok=True)
    (out / "sp-v65-hangprobe.json").write_text(json.dumps(results, indent=1))
    log("saved report/sp-v65-hangprobe.json")
    for r in results:
        log(f"EXP {r['exp']}: frozen={r['frozen']} events={len(r['events'])} cerr={r['console_errors']}")

asyncio.run(asyncio.wait_for(main(), timeout=560))
