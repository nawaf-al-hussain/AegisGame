#!/usr/bin/env python3
"""Spider-System v6.5/6.6 real-world feel test (buffered transport).

Same mission as sp_v65_feeltest.py but the sampler stores records IN-PAGE
(window.__BUF ring) and Python pulls them in bulk per phase — per-frame console
streaming killed the playwright transport in prior runs. Console carries only
marks and rare events. Works against production URL or a local serve (--url).

  --run swing  cast -> arc -> reel -> detach -> dive -> land -> air re-cast
  --run air    run jump -> KeyF mash ladder -> float catch -> straight-up
               double-tap -> air avoid -> dive -> land
"""
import argparse, asyncio, hashlib, json, pathlib, threading, time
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
  const key = (code, up) => (up ? window : document).dispatchEvent(
    new KeyboardEvent(up ? 'keyup' : 'keydown', {code, bubbles: true}));
  const mouse = (button, down) => (down ? document.getElementById('game') : window)
    .dispatchEvent(new MouseEvent(down ? 'mousedown' : 'mouseup', {button, bubbles: true}));
  const wait = ms => new Promise(r => setTimeout(r, ms));
  window.__t0 = performance.now();
  window.__n = 0;
  window.__BUF = [];
  window.__LMB = down => mouse(0, down);
  window.__MARK = name => { window.__BUF.push({mark: name, n: window.__n});
    console.log("SPLOG mk " + JSON.stringify({mark: name, n: window.__n})); };
  window.__LAST = () => { for (let i = window.__BUF.length - 1; i >= 0; i--)
    if (!window.__BUF[i].mark) return window.__BUF[i]; return null; };
  window.__PULL = since => window.__BUF.filter(r => r.n > since);
  const D = () => {
    const spd = globalThis.__SPD ? globalThis.__SPD() : null;
    const sp = globalThis.__spidey && globalThis.__spidey.dump ? globalThis.__spidey.dump() : null;
    return {
      clip: sp ? sp.clip : null, clipT: sp ? +(sp.clipTime || 0).toFixed(2) : null,
      ov: sp ? sp.ov : null, ovT: sp ? sp.ovT : null, ready: sp ? sp.ready : null,
      stance: spd ? spd.stance : null, grounded: spd ? spd.grounded : null,
      swing: spd ? spd.swing : null, rope: spd ? spd.rope : null, zip: spd ? spd.zip : null,
      vy: spd ? spd.vy : null, vel: spd ? spd.vel : null,
      surf: spd ? spd.swSurf : null, reel: spd ? spd.swReel : null, ref: spd ? spd.swRefuse : null,
      pos: spd ? spd.pos : null, myaw: spd ? spd.myaw : null, mode: spd ? spd.mode : null
    };
  };
  const tick = () => {
    window.__n++;
    const d = D(); d.n = window.__n; d.t = +((performance.now() - window.__t0) / 1000).toFixed(1);
    window.__BUF.push(d);
    if (window.__BUF.length > 12000) window.__BUF.splice(0, 2000);
    if ((window.__n & 7) === 0) { try { const c = window.__BUF.slice(-8).map(r => [r.n, r.clip, r.ov, r.swing ? 1 : 0, r.rope, r.vy, r.vel, r.pos ? r.pos[1] : null, r.grounded ? 1 : 0, r.surf, r.reel]); console.log("SPLOG rec " + JSON.stringify(c)); } catch (e) {} }
    if (!window.__STOP) requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
  window.__MASH = (code, maxFrames) => new Promise(resolve => {
    let n = 0;
    const mt = () => {
      key(code); key(code, true);
      n++;
      const d = window.__LAST();
      if (d && (d.grounded || n >= maxFrames)) { console.log("SPLOG mashdone " + JSON.stringify({frames: n, clip: d.clip, grounded: d.grounded})); resolve({frames: n, last: d}); return; }
      if (n >= maxFrames) { resolve({frames: n, last: d}); return; }
      requestAnimationFrame(mt);
    };
    requestAnimationFrame(mt);
  });
  window.__DBLTAP = async (code) => { key(code); key(code, true); await wait(90);
    key(code); key(code, true); return "ok"; };
  (async () => {
    for (let i = 0; i < 300; i++) {
      const s = globalThis.__SPD ? globalThis.__SPD() : null;
      if (s && s.jsMode === "play" && s.suit === 27) break;
      await wait(500);
    }
    const g0 = document.getElementById('guide');
    if (g0 && g0.open) {
      window.dispatchEvent(new KeyboardEvent('keydown', {code: 'Escape', bubbles: true}));
      await wait(400);
    }
    try { console.log("SPLOG t2 " + JSON.stringify(globalThis.__T2 || {})); } catch (e) {}
    try { console.log("SPLOG t2g " + JSON.stringify(globalThis.__T2G || {})); } catch (e) {}
    await wait(1200);
    window.__MARK("ready");
  })();
  return "runner installed";
}"""

TS0 = time.time()
def ts(): return f"[{time.strftime('%H:%M:%S')} +{time.time()-TS0:.0f}s]"

async def run_page(page, args, log):
    ev_t = {}
    async def ev(js, t=25):
        try: return await asyncio.wait_for(page.evaluate(js), t)
        except Exception: return None
    async def kpress(key, t=20):
        try: return await asyncio.wait_for(page.keyboard.press(key), t)
        except Exception: return None
    async def kdown(key, t=20):
        try: return await asyncio.wait_for(page.keyboard.down(key), t)
        except Exception: return None
    async def kup(key, t=20):
        try: return await asyncio.wait_for(page.keyboard.up(key), t)
        except Exception: return None
    consumed = {"n": 0}
    collected = []
    async def pull():
        rows = await ev(f'window.__PULL({consumed["n"]})') or []
        if rows:
            consumed["n"] = rows[-1].get("n", consumed["n"])
        collected.extend(rows)
        return rows
    async def wait_for(cond_js, cap_s, poll=2.0):
        t0 = time.time()
        while time.time() - t0 < cap_s:
            if page.is_closed(): return False
            r = await ev(cond_js, 15)
            if r: return True
            await asyncio.sleep(poll)
        return False
    async def shot(name):
        try:
            p = ROOT / "report" / "feeltest" / f"{name}.png"
            p.parent.mkdir(exist_ok=True)
            await asyncio.wait_for(page.screenshot(path=str(p)), 20)
            log("shot " + name)
        except Exception as e:
            log(f"shot FAIL {name}: {str(e)[:80]}")

    async def phase(name, cond_js=None, cap_s=0):
        await ev(f'window.__MARK("{name}")')
        if cond_js:
            ok = await wait_for(cond_js, cap_s)
            await ev(f'window.__MARK("{"ok_" if ok else "timeout_"}{name}")')
            return ok
        return None

    # -------- phases --------
    if args.run == "swing":
        await phase("m_walk")
        await kdown("KeyW"); await page.wait_for_timeout(10000); await kup("KeyW")
        await page.wait_for_timeout(2000)
        await pull()
        await phase("m_cast")
        await ev("window.__LMB(true)")
        ok = await wait_for("(window.__LAST()||{}).swing===true&&(window.__LAST()||{}).rope>0", 45)
        await ev(f'window.__MARK("{"m_attached" if ok else "m_attach_timeout"}")')
        await shot("swing-attach")
        await page.wait_for_timeout(5000)
        await phase("m_reel")
        await kdown("KeyW"); await page.wait_for_timeout(8000); await kup("KeyW")
        await ev('window.__MARK("m_arc")')
        await shot("swing-arc")
        await pull()
        det = await wait_for("(window.__LAST()||{}).swing===false", 80)
        await ev(f'window.__MARK("{"m_detach" if det else "m_detach_timeout"}")')
        await shot("swing-detach")
        await pull()
        land = await wait_for("(window.__LAST()||{}).grounded===true", 45)
        await ev(f'window.__MARK("{"m_land" if land else "m_land_timeout"}")')
        await shot("swing-land")
        await page.wait_for_timeout(7000)
        await pull()
        await phase("m_jump2")
        await kpress("Space")
        await page.wait_for_timeout(2200)
        await phase("m_aircast")
        await ev("window.__LMB(true)")
        ok2 = await wait_for("(window.__LAST()||{}).swing===true", 35)
        await ev(f'window.__MARK("{"m_air_attached" if ok2 else "m_air_attach_timeout"}")')
        await shot("swing-aircast")
        await page.wait_for_timeout(9000)
        await ev("window.__LMB(false)")
        await ev('window.__MARK("m_end")')
        await pull()
        await wait_for("(window.__LAST()||{}).grounded===true", 40)
        await ev('window.__MARK("DONE")')
        await pull()
        return collected
    else:
        await phase("m_run")
        await kdown("KeyW"); await kdown("ShiftLeft")
        await page.wait_for_timeout(8000)
        await kup("ShiftLeft"); await kup("KeyW")
        await pull()
        await phase("m_jump")
        await kpress("Space")
        await page.wait_for_timeout(1500)
        air = await wait_for("(window.__LAST()||{}).grounded===false", 14)
        await ev(f'window.__MARK("{"m_airborne" if air else "m_airborne_timeout"}")')
        await pull()
        await phase("m_chain")
        try:
            r = await asyncio.wait_for(ev('window.__MASH("KeyF",260)'), 270)
            log("mash done: " + json.dumps(r)[:130])
        except Exception as e:
            log("mash FAIL/timeout: " + str(e)[:100])
        await ev('window.__MARK("m_chain_end")')
        await shot("air-chain-end")
        await page.wait_for_timeout(6000)
        await pull()
        await ev('window.__MARK("m_catch")')
        await shot("air-float-catch")
        await page.wait_for_timeout(5000)
        await pull()
        await phase("m_jump3")
        await kpress("Space")
        await page.wait_for_timeout(1700)
        await phase("m_vert")
        try:
            await asyncio.wait_for(ev('window.__DBLTAP("Space")'), 15)
        except Exception as e:
            log("dbltap FAIL: " + str(e)[:80])
        await page.wait_for_timeout(8000)
        await ev('window.__MARK("m_vert_end")')
        await shot("air-vert")
        await pull()
        airborne = await wait_for("(window.__LAST()||{}).grounded===false", 10)
        await ev(f'window.__MARK("{"m_airdodge" if airborne else "m_airdodge_skipped_grounded"}")')
        if airborne:
            await kpress("KeyC")
            await page.wait_for_timeout(6000)
            await shot("air-avoid")
        await pull()
        await phase("m_dive")
        await kpress("KeyE")
        land = await wait_for("(window.__LAST()||{}).grounded===true", 40)
        await ev(f'window.__MARK("{"m_land2" if land else "m_land2_timeout"}")')
        await shot("air-land")
        await page.wait_for_timeout(5000)
        await ev('window.__MARK("DONE")')
        await pull()

async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", choices=("swing", "air"), required=True)
    ap.add_argument("--port", type=int, default=8272)
    ap.add_argument("--url", default=PROD)
    ap.add_argument("--out", default=str(ROOT / "report"))
    args = ap.parse_args()
    out = pathlib.Path(args.out); out.mkdir(exist_ok=True)
    httpd = None
    if args.url.startswith("http://127"):
        handler = lambda *a, **kw: SimpleHTTPRequestHandler(*a, directory=str(ROOT / "mod-spiderman/public"), **kw)
        httpd = ThreadingHTTPServer(("127.0.0.1", args.port), handler)
        threading.Thread(target=httpd.serve_forever, daemon=True).start()

    samples, marks, cerr, perr, failed, t2, t2g, misc = [], [], [], [], [], {}, {}, []
    stream = []
    done = {"flag": False}
    def log(m): print(ts(), m, flush=True)

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True, args=FLAGS)
        page = await browser.new_page(viewport={"width": 160, "height": 90})
        await page.add_init_script(HOOKS)
        def on_console(m):
            try:
                t = m.text
                if not t.startswith("SPLOG "):
                    if m.type in ("warning", "error"):
                        misc.append(m.type + ": " + t[:150])
                        if m.type == "error":
                            cerr.append(t[:300]); log("CONSOLE-ERR: " + t[:180])
                    return
                rest = t[6:]
                tag, _, payload = rest.partition(" ")
                try: rec = json.loads(payload)
                except Exception: rec = {"raw": payload[:200]}
                if tag == "mk":
                    marks.append(rec); done["flag"] = done["flag"] or rec.get("mark") == "DONE"
                    log("MARK " + rec.get("mark", "?") + f" n={rec.get('n')}")
                elif tag == "mashdone":
                    marks.append({"tag": tag, **rec}); log("MASHDONE " + json.dumps(rec)[:120])
                elif tag == "rec":
                    try:
                        for row in rec:
                            stream.append({"n": row[0], "clip": row[1], "ov": row[2], "swing": bool(row[3]), "rope": row[4], "vy": row[5], "vel": row[6], "posY": row[7], "grounded": bool(row[8]), "surf": row[9], "reel": row[10]})
                    except Exception: stream.append({"raw": str(rec)[:200]})
                elif tag == "t2": t2.update(rec)
                elif tag == "t2g": t2g.update(rec)
            except Exception:
                pass
        page.on("console", on_console)
        page.on("pageerror", lambda e: (perr.append(str(e)[:300]), log("PAGEERROR: " + str(e)[:200])))
        page.on("requestfailed", lambda r: failed.append(r.url[:150]))

        log("goto " + args.url + " ...")
        await page.goto(args.url, wait_until="load", timeout=180000)
        await page.wait_for_timeout(10000)
        try:
            r = await asyncio.wait_for(page.evaluate(RUNNER), 60)
            log("runner install: " + str(r))
        except Exception as e:
            log("RUNNER-INSTALL-FAIL: " + str(e)[:160])
        try:
            await asyncio.wait_for(page.keyboard.press("KeyG"), 30); await page.wait_for_timeout(1100)
        except Exception: log("step fail KeyG")
        for _ in range(27):
            try:
                await asyncio.wait_for(page.keyboard.press("ArrowRight"), 15)
            except Exception: pass
            await page.wait_for_timeout(35)
        try:
            await asyncio.wait_for(page.keyboard.press("Enter"), 30); await page.wait_for_timeout(1400)
            await asyncio.wait_for(page.keyboard.press("KeyY"), 30); await page.wait_for_timeout(4600)
            await asyncio.wait_for(page.keyboard.press("Enter"), 30); await page.wait_for_timeout(500)
        except Exception: log("step fail menu tail")
        log("=== play ===")

        log(f"=== drive {args.run} ===")
        collected_res = []
        try:
            collected_res = await asyncio.wait_for(run_page(page, args, log), timeout=430) or []
        except Exception as e:
            log("DRIVER-FAIL: " + str(e)[:300])

        # final bulk pull (marks may include DONE)
        try:
            rows = await asyncio.wait_for(page.evaluate('window.__PULL(0)'), 30) or []
            samples = rows
        except Exception as e:
            log("final pull fail: " + str(e)[:120])

        _b = (ROOT / "mod-spiderman/public/index.html").read_bytes()
        report = {"run": args.run, "url": args.url,
                  "live_bytes": len(_b), "live_sha256": hashlib.sha256(_b).hexdigest(),
                  "samples": samples, "collected": collected_res, "stream": stream[-6000:], "marks": marks,
                  "console_errors": cerr, "pageerrors": perr,
                  "failed_requests": failed, "warnings_tail": misc[-20:],
                  "t2": t2, "t2g": t2g, "done": done["flag"]}
        rp = out / f"sp-v65-feel2-{args.run}.json"
        rp.write_text(json.dumps(report, indent=1))
        log("saved " + str(rp))
        log(f"SUMMARY: done={done['flag']} samples={len(samples)} marks={len(marks)} cerr={len(cerr)} perr={len(perr)}")
        try: await browser.close()
        except Exception: pass
    if httpd: httpd.shutdown()

if __name__ == "__main__":
    try:
        asyncio.run(asyncio.wait_for(main(), timeout=760))
    except Exception as _e:
        print(ts(), f"HARD-FAIL: {str(_e)[:200]}", flush=True)
