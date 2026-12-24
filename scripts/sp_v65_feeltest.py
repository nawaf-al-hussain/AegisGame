#!/usr/bin/env python3
"""Spider-System v6.5 REAL-WORLD feel test on the LIVE production deployment.

Verifies swing + air-combat feel against the dossier reference
(ASM2_SpiderMan_Animation_Mechanics.pdf 2026-12-22 ed., ch.5.2/6.3/9/12)
by playing the actual deployed build at https://aegisgame-spiderman.vercel.app.

Two runs, one browser each (renderer dies after minutes of software rendering):

  --run swing  walk -> cast (LMB) -> pendulum arc (vy oscillation, rope reel W)
               -> auto-detach ("one web = one arc") -> dive -> landing roll
               -> re-attach mid-air (air cast variant)
  --run air    run jump -> per-frame KeyF mash (air ladder airE->fb1->fb3->fb4->
               fb5->attack01..05) -> landing float catch -> straight-up double-tap
               (swVert tiers) -> air avoid (airCtr) -> dive -> land

Telemetry per frame streamed as "SPLOG f <json>" (crash-resilient), marks as
"SPLOG mk <json>". Snapshots of the live tuning tables __T2/__T2G/__SPDUR are
captured so the report shows which constants the live build actually ran.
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
  window.__BUF = [];
  window.__MARKS = [];
  const D = () => {
    const spd = globalThis.__SPD ? globalThis.__SPD() : null;
    const sp = globalThis.__spidey && globalThis.__spidey.dump ? globalThis.__spidey.dump() : null;
    return {
      t: +((performance.now() - window.__t0) / 1000).toFixed(2),
      n: window.__n,
      clip: sp ? sp.clip : null, clipT: sp ? +(sp.clipTime || 0).toFixed(2) : null,
      ov: sp ? sp.ov : null, ovT: sp ? sp.ovT : null, ready: sp ? sp.ready : null,
      stance: spd ? spd.stance : null, grounded: spd ? spd.grounded : null,
      swing: spd ? spd.swing : null, rope: spd ? spd.rope : null, zip: spd ? spd.zip : null,
      vy: spd ? spd.vy : null, vel: spd ? spd.vel : null,
      pos: spd ? spd.pos : null, myaw: spd ? spd.myaw : null, mode: spd ? spd.mode : null
    };
  };
  window.__MARK = name => { const m = {mark: name, n: window.__n}; window.__MARKS.push(m);
    L("mk", {...m, ...D()}); };
  window.__LAST = () => window.__BUF.length ? window.__BUF[window.__BUF.length - 1] : null;
  // continuous sampler: one record per rAF frame, streamed for crash resilience
  const tick = () => {
    window.__n++;
    const d = D();
    window.__BUF.push(d);
    if (window.__BUF.length > 6000) window.__BUF.shift();
    L("f", d);
    if (!window.__STOP) requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
  // per-frame key mash (air ladder); stops when grounded or after max frames
  window.__MASH = (code, maxFrames) => new Promise(resolve => {
    let n = 0;
    const mt = () => {
      key(code); key(code, true);
      n++;
      const d = D();
      if (n % 4 === 0) L("mash_" + (++window.__n), d);
      if (d.grounded || n >= maxFrames) { resolve({frames: n, last: d}); return; }
      requestAnimationFrame(mt);
    };
    requestAnimationFrame(mt);
  });
  // double-tap (straight-up pull-up)
  window.__DBLTAP = async (code) => { key(code); key(code, true); await wait(90);
    key(code); key(code, true); return "ok"; };
  // synthetic LMB (proven recipe: in-page dispatch, not CDP real input)
  window.__LMB = down => mouse(0, down);
  (async () => {
    for (let i = 0; i < 300; i++) {
      const s = globalThis.__SPD ? globalThis.__SPD() : null;
      if (s && s.jsMode === "play" && s.suit === 27) break;
      if (i % 10 === 0) L("w", {i, spd: s ? {mode: s.jsMode, suit: s.suit, stance: s.stance} : null});
      await wait(500);
    }
    const g0 = document.getElementById('guide');
    if (g0 && g0.open) {
      window.dispatchEvent(new KeyboardEvent('keydown', {code: 'Escape', bubbles: true}));
      await wait(400);
    }
    // snapshot live tuning tables once in play mode
    try { L("t2", globalThis.__T2 || null); } catch (e) {}
    try { L("t2g", globalThis.__T2G || null); } catch (e) {}
    try { L("spdur_count", {n: Object.keys(globalThis.__SPDUR || {}).length}); } catch (e) {}
    await wait(1200);
    window.__MARK("ready");
    console.log("SPLOG RUNNER_READY " + JSON.stringify({mode: window.__RUNMODE || "swing"}));
  })();
  return "runner installed";
}"""

TS0 = time.time()
def ts(): return f"[{time.strftime('%H:%M:%S')} +{time.time()-TS0:.0f}s]"

async def drive_swing(page, log):
    """Swing feel session: cast -> arc -> reel -> auto-detach -> dive -> land -> air re-cast."""
    async def ev(js, t=25):
        try: return await asyncio.wait_for(page.evaluate(js), t)
        except Exception: return None
    async def wait_for(cond_js, cap_s, poll=1.6):
        t0 = time.time()
        while time.time() - t0 < cap_s:
            try:
                if await ev(cond_js): return True
            except Exception:
                if page.is_closed(): return False
            await asyncio.sleep(poll)
        return False
    async def shot(name):
        try:
            p = ROOT / "report" / "feeltest" / f"{name}.png"
            p.parent.mkdir(exist_ok=True)
            await page.screenshot(path=str(p))
            log(f"shot {name}")
        except Exception as e:
            log(f"shot FAIL {name}: {str(e)[:80]}")

    # A: walk forward to prime steering + speed
    await ev('window.__MARK("m_walk")')
    await page.keyboard.down("KeyW"); await page.wait_for_timeout(11000)
    await page.keyboard.up("KeyW"); await ev('window.__MARK("m_walked")')
    await page.wait_for_timeout(2500)
    # B: cast + attach
    await ev('window.__MARK("m_cast")')
    await ev('window.__LMB(true)')
    ok = await wait_for('(window.__LAST()||{}).swing===true', 40)
    await ev(f'window.__MARK("{"m_attached" if ok else "m_attach_timeout"}")')
    await shot("swing-attach")
    # C: arc — reel in after 6 s to tighten the pendulum, hold through the arc
    await page.wait_for_timeout(6000)
    await ev('window.__MARK("m_reel")')
    await page.keyboard.down("KeyW"); await page.wait_for_timeout(9000)
    await page.keyboard.up("KeyW")
    await ev('window.__MARK("m_arc")')
    await shot("swing-arc")
    # D: wait for auto-detach ("one web = one arc")
    det = await wait_for('(window.__LAST()||{}).swing===false', 70)
    await ev(f'window.__MARK("{"m_detach" if det else "m_detach_timeout"}")')
    await shot("swing-detach")
    # E: dive until grounded
    land = await wait_for('(window.__LAST()||{}).grounded===true', 40)
    await ev(f'window.__MARK("{"m_land" if land else "m_land_timeout"}")')
    await shot("swing-land")
    await page.wait_for_timeout(8000)
    # F: jump then re-cast mid-air
    await ev('window.__MARK("m_jump2")')
    await page.keyboard.press("Space")
    await page.wait_for_timeout(2200)
    await ev('window.__MARK("m_aircast")')
    await ev('window.__LMB(true)')
    ok2 = await wait_for('(window.__LAST()||{}).swing===true', 30)
    await ev(f'window.__MARK("{"m_air_attached" if ok2 else "m_air_attach_timeout"}")')
    await shot("swing-aircast")
    await page.wait_for_timeout(10000)
    await ev('window.__LMB(false)')
    await ev('window.__MARK("m_end")')
    await wait_for('(window.__LAST()||{}).grounded===true', 40)
    await ev('window.__MARK("DONE")')

async def drive_air(page, log):
    """Air combat session: jump -> F mash ladder -> float catch -> straight-up -> air avoid -> dive."""
    async def ev(js, t=25):
        try: return await asyncio.wait_for(page.evaluate(js), t)
        except Exception: return None
    async def wait_for(cond_js, cap_s, poll=1.6):
        t0 = time.time()
        while time.time() - t0 < cap_s:
            try:
                if await ev(cond_js): return True
            except Exception:
                if page.is_closed(): return False
            await asyncio.sleep(poll)
        return False
    async def shot(name):
        try:
            p = ROOT / "report" / "feeltest" / f"{name}.png"
            p.parent.mkdir(exist_ok=True)
            await page.screenshot(path=str(p))
            log(f"shot {name}")
        except Exception as e:
            log(f"shot FAIL {name}: {str(e)[:80]}")

    # A: run forward then jump
    await ev('window.__MARK("m_run")')
    await page.keyboard.down("KeyW"); await page.keyboard.down("ShiftLeft")
    await page.wait_for_timeout(9000)
    await ev('window.__MARK("m_jump")')
    await page.keyboard.press("Space")
    await page.wait_for_timeout(1600)
    air = await wait_for('(window.__LAST()||{}).grounded===false', 12)
    await ev(f'window.__MARK("{"m_airborne" if air else "m_airborne_timeout"}")')
    # B: air ladder — per-frame KeyF mash until grounded (float catch) or 240 frames
    await ev('window.__MARK("m_chain")')
    try:
        r = await asyncio.wait_for(ev('window.__MASH("KeyF",240)'), 260)
        log(f"mash done: {json.dumps(r)[:120]}")
    except Exception as e:
        log(f"mash FAIL/timeout: {str(e)[:100]}")
    await ev('window.__MARK("m_chain_end")')
    await shot("air-chain-end")
    # C: landing + float catch window
    await page.wait_for_timeout(9000)
    await ev('window.__MARK("m_catch")')
    await shot("air-float-catch")
    await page.wait_for_timeout(6000)
    # D: straight-up double-tap in air
    await ev('window.__MARK("m_jump3")')
    await page.keyboard.press("Space")
    await page.wait_for_timeout(1800)
    await ev('window.__MARK("m_vert")')
    try:
        await asyncio.wait_for(ev('window.__DBLTAP("Space")'), 15)
    except Exception as e:
        log(f"dbltap FAIL: {str(e)[:80]}")
    await page.wait_for_timeout(9000)
    await ev('window.__MARK("m_vert_end")')
    await shot("air-vert")
    # E: air avoid (airCtr)
    airborne = await wait_for('(window.__LAST()||{}).grounded===false', 10)
    await ev(f'window.__MARK("{"m_airdodge" if airborne else "m_airdodge_skipped_grounded"}")')
    if airborne:
        await page.keyboard.press("KeyC")
        await page.wait_for_timeout(7000)
        await shot("air-avoid")
    # F: dive to ground
    await ev('window.__MARK("m_dive")')
    await page.keyboard.press("KeyE")
    land = await wait_for('(window.__LAST()||{}).grounded===true', 40)
    await ev(f'window.__MARK("{"m_land2" if land else "m_land2_timeout"}")')
    await shot("air-land")
    await page.wait_for_timeout(6000)
    await ev('window.__MARK("DONE")')

async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", choices=("swing", "air"), required=True)
    ap.add_argument("--port", type=int, default=8272)
    ap.add_argument("--url", default=PROD)
    ap.add_argument("--out", default=str(ROOT / "report"))
    args = ap.parse_args()
    out = pathlib.Path(args.out); out.mkdir(exist_ok=True)
    local = args.url.startswith("http://127")
    handler = None
    httpd = None
    if local:
        handler = lambda *a, **kw: SimpleHTTPRequestHandler(*a, directory=str(ROOT / "mod-spiderman/public"), **kw)
        httpd = ThreadingHTTPServer(("127.0.0.1", args.port), handler)
        threading.Thread(target=httpd.serve_forever, daemon=True).start()

    samples, marks, cerr, perr, failed, t2, t2g, misc = [], [], [], [], [], {}, {}, []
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
                if tag == "f":
                    samples.append(rec)
                elif tag == "mk":
                    marks.append(rec); done["flag"] = done["flag"] or rec.get("mark") == "DONE"
                    log("MARK " + rec.get("mark", "?") + f" n={rec.get('n')} clip={rec.get('clip')} stance={rec.get('stance')} swing={rec.get('swing')} grounded={rec.get('grounded')}")
                elif tag == "RUNNER_READY":
                    log("runner ready: " + json.dumps(rec)[:80])
                elif tag == "t2": t2.update(rec)
                elif tag == "t2g": t2g.update(rec)
                else:
                    marks.append({"tag": tag, **rec})
                    log(f"{tag}: {json.dumps(rec)[:150]}")
            except Exception:
                pass
        def on_pageerror(e):
            perr.append(str(e)[:300]); log("PAGEERROR: " + str(e)[:200])

        page.on("console", on_console)
        page.on("pageerror", on_pageerror)
        page.on("requestfailed", lambda r: failed.append(r.url[:150]))
        page.on("response", lambda r: failed.append(f"{r.url[:150]} -> {r.status}") if r.status >= 400 else None)

        log("goto " + args.url + " ...")
        await page.goto(args.url, wait_until="load", timeout=180000)
        log("loaded, waiting for boot")
        await page.wait_for_timeout(10000)
        r = await asyncio.wait_for(page.evaluate(RUNNER), 60)
        log("runner install: " + str(r))

        # proven menu recipe: gallery -> suit 27 -> play
        async def step(desc, coro, ms=500):
            try:
                await asyncio.wait_for(coro, 30)
                log(f"step ok: {desc}")
            except Exception as e:
                log(f"STEP-FAIL {desc}: {str(e)[:160]}")
            await page.wait_for_timeout(ms)
        await step("KeyG", page.keyboard.press("KeyG"), 1200)
        for _ in range(27):
            await asyncio.wait_for(page.keyboard.press("ArrowRight"), 15)
            await page.wait_for_timeout(40)
        log("gallery arrows done")
        await step("Enter1", page.keyboard.press("Enter"), 1500)
        await step("KeyY", page.keyboard.press("KeyY"), 5000)
        log("=== play ===")
        await step("Enter2", page.keyboard.press("Enter"), 500)
        try:
            await asyncio.wait_for(page.evaluate(f'window.__RUNMODE="{args.run}"'), 20)
        except Exception as e:
            log("RUNMODE-SET-FAIL: " + str(e)[:160])

        # drive the playtest phases (all waits/inputs inside the driver)
        log(f"=== drive {args.run} ===")
        try:
            if args.run == "swing":
                await drive_swing(page, log)
            else:
                await drive_air(page, log)
        except Exception as e:
            log("DRIVER-FAIL: " + str(e)[:300])

        t_end = time.time() + 20
        hb = 0
        while time.time() < t_end and not done["flag"]:
            await asyncio.sleep(2)
            if page.is_closed():
                log("PAGE CLOSED (renderer died)")
                break
            hb += 1
            if hb % 10 == 0:
                log(f"heartbeat {hb} samples={len(samples)} marks={len(marks)}")

        report = {"run": args.run, "url": args.url,
                  "live_bytes": 19937689, "live_sha256": "9b1dd74722b5a4b1a7bd6fe7fa1fab4ed7c23f5c1a50ad201293f251538c6e4b",
                  "samples": samples, "marks": marks,
                  "console_errors": cerr, "pageerrors": perr,
                  "failed_requests": failed, "warnings_tail": misc[-20:],
                  "t2": t2, "t2g": t2g, "done": done["flag"]}
        rp = out / f"sp-v65-feel-{args.run}.json"
        rp.write_text(json.dumps(report, indent=1))
        log("saved " + str(rp))
        log(f"SUMMARY: done={done['flag']} samples={len(samples)} cerr={len(cerr)} perr={len(perr)} failed_req={len(failed)}")
        await browser.close()
    if httpd:
        httpd.shutdown()

if __name__ == "__main__":
    import signal
    _args = None
    try:
        asyncio.run(asyncio.wait_for(main(), timeout=500))
    except Exception as _e:
        print(ts(), f"HARD-FAIL (partial evidence in last heartbeat log): {str(_e)[:200]}", flush=True)
