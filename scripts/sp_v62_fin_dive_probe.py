#!/usr/bin/env python3
"""Spider-System v6.2 finisher + dive-landing glitch probe (crash-resilient).

Two runs, one browser each (renderer dies after minutes of play rendering):

  --run fin   enter play, press F x8 at 3.1 s real intervals (game runs ~1/3
              real speed under the 150 ms rAF throttle + 50 ms dt clamp),
              then stream dumps and record the whole finisher cinematic:
              fin1 -> fin1t2 -> fin2 -> fin3 -> seal1 -> seal2 -> seal3 -> sealHold
  --run dive  enter play,
              B1 standing high jump (Space) then hold E (dive) -> land
                 (expected DEFECT G1: highJump flag wins over landDive ->
                  clip jumpHiEnd + 0.67 s lock instead of diveStraight + 1.67 s)
              B2 web-swing (hold LMB) then press E while attached -> dive
                 release -> land (highJump already cleared by B1 landing ->
                 expect the correct diveStraight)

All evidence is streamed over console as "SPLOG <tag> <json>" and stored
progressively, so a renderer death mid-run still leaves the samples.
"""
import argparse, asyncio, json, pathlib, sys, threading, time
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
  const L = (tag, obj) => console.log("SPLOG " + tag + " " + JSON.stringify(obj));
  const D = () => {
    const spd = globalThis.__SPD ? globalThis.__SPD() : null;
    const sp = globalThis.__spidey && globalThis.__spidey.dump ? globalThis.__spidey.dump() : null;
    return {
      t: +((performance.now() - (window.__t0 || performance.now())) / 1000).toFixed(2),
      clip: sp ? sp.clip : null, clipT: sp ? +(sp.clipTime || 0).toFixed(2) : null,
      ov: sp ? sp.ov : null, ovT: sp ? sp.ovT : null, ready: sp ? sp.ready : null,
      stance: spd ? spd.stance : null, grounded: spd ? spd.grounded : null,
      vy: spd ? spd.vy : null, vel: spd ? spd.vel : null, myaw: spd ? spd.myaw : null,
      pos: spd ? spd.pos : null
    };
  };
  const key = (code, up) => (up ? window : document).dispatchEvent(
    new KeyboardEvent(up ? 'keyup' : 'keydown', {code, bubbles: true}));
  const mouse = (button, down) => (down ? document.getElementById('game') : window)
    .dispatchEvent(new MouseEvent(down ? 'mousedown' : 'mouseup', {button, bubbles: true}));
  const wait = ms => new Promise(r => setTimeout(r, ms));
  window.__t0 = performance.now();
  window.__n = 0;
  const sample = tag => L(tag + "_" + (++window.__n), D());
  const sampleFor = (frames, every) => new Promise(resolve => {
    // rAF-driven sampling: setTimeout gets intensively throttled in long-lived
    // headless pages; the throttled rAF keeps firing once per game frame
    let n = 0;
    const tick = () => { n++; if (n % every === 0) sample("s"); if (n < frames) requestAnimationFrame(tick); else resolve(); };
    requestAnimationFrame(tick);
  });
  (async () => {
    for (let i = 0; i < 300; i++) {
      const s = globalThis.__SPD ? globalThis.__SPD() : null;
      if (s && s.jsMode === "play" && s.suit === 27) break;
      if (i % 10 === 0) L("w", {i, spd: s ? {mode: s.jsMode, suit: s.suit, myaw: s.myaw, stance: s.stance, pos: s.pos} : null});
      await wait(500);
    }
    const g0 = document.getElementById('guide');
    if (g0 && g0.open) {
      window.dispatchEvent(new KeyboardEvent('keydown', {code: 'Escape', bubbles: true}));
      await wait(400);
    }
    await wait(1200); sample("ready");
    const mode = window.__RUNMODE || "fin";
    if (mode === "fin") {
      // brief walk so steering initializes myaw (never set from V)
      key("KeyW"); await wait(2000); key("KeyW", true); sample("walked");
      await wait(1200);
      const tryFin = async (id) => {
        // one F per rAF frame: each game frame decays attackT/comboT by dt,
        // so per-frame dispatches land deterministically - combo climbs once
        // per ~5 frames and the finisher fires on the press after hit 7
        return new Promise(resolve => {
          let n = 0;
          const tick = () => {
            key("KeyF"); key("KeyF", true);
            n++;
            if (n % 6 === 0) L("press_" + (++window.__n), D());
            const d = D();
            if (d.stance === "Finisher") { L("fin_fired_" + (++window.__n), d); resolve(true); return; }
            if (n >= 110) { L("fin_try" + id, d); resolve(false); return; }
            requestAnimationFrame(tick);
          };
          requestAnimationFrame(tick);
        });
      };
      let ok = await tryFin("A");
      if (!ok) { await wait(3000); ok = await tryFin("B"); }
      L("fin_started", D());
      await sampleFor(340, 2);
      sample("end");
    } else {
      // B0: plain standing high jump (no dive) -> land on jumpHiEnd
      key("Space"); key("Space", true);
      L("b0_jump", D());
      await sampleFor(22, 2);
      sample("b0_end");
      await wait(2000);
      // B1: standing high jump + hold E -> dive -> land
      key("Space"); key("Space", true);
      await wait(800);
      key("KeyE");
      L("b1_jump", D());
      await sampleFor(40, 2);
      key("KeyE", true);
      sample("b1_end");
      await wait(4000);
      // B2: swing attach, then E while attached -> dive release -> land
      mouse(0, true);
      await wait(4200);
      L("b2_swing", D());
      key("KeyE");
      await wait(550);
      mouse(0, false);
      L("b2_dive", D());
      await sampleFor(44, 2);
      key("KeyE", true);
      sample("end");
    }
    console.log("SPLOG DONE " + JSON.stringify(D()));
  })();
  return "runner installed";
}"""

TS0 = time.time()
def ts(): return f"[{time.strftime('%H:%M:%S')} +{time.time()-TS0:.0f}s]"

async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", choices=("fin", "dive"), required=True)
    ap.add_argument("--port", type=int, default=8272)
    ap.add_argument("--out", default=str(ROOT / "report"))
    args = ap.parse_args()
    out = pathlib.Path(args.out); out.mkdir(exist_ok=True)
    handler = lambda *a, **kw: SimpleHTTPRequestHandler(*a, directory=str(ROOT / "mod-spiderman/public"), **kw)
    httpd = ThreadingHTTPServer(("127.0.0.1", args.port), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

    samples, marks, cerr, perr, failed, misc = [], {}, [], [], [], []
    done = {"flag": False}

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True, args=FLAGS)
        page = await browser.new_page(viewport={"width": 160, "height": 90})
        await page.add_init_script(HOOKS)

        def on_console(m):
            try:
                t = m.text
                if not t.startswith("SPLOG "):
                    misc.append(m.type + ": " + t[:120])
                    if m.type in ("warning", "error") or "spiderman" in t:
                        print(ts(), f"cv[{m.type}] {t[:110]}", flush=True)
                if t.startswith("SPLOG "):
                    rest = t[6:]
                    tag, _, payload = rest.partition(" ")
                    try:
                        rec = json.loads(payload)
                    except Exception:
                        rec = {"raw": payload[:200]}
                    if tag == "DONE":
                        done["flag"] = True; marks["DONE"] = rec
                    elif tag == "w":
                        samples.append({"tag": "w", **rec})
                    elif tag.startswith("s_") or ("_" in tag and tag.split("_")[0].isdigit()):
                        samples.append({"tag": tag, **rec})
                    else:
                        marks[tag] = rec
                    print(ts(), f"{tag}: {json.dumps(rec)[:170]}", flush=True)
                elif m.type == "error":
                    cerr.append(t[:300]); print(ts(), "CONSOLE-ERR:", t[:200], flush=True)
            except Exception:
                pass
        def on_pageerror(e):
            perr.append(str(e)[:300]); print(ts(), "PAGEERROR:", str(e)[:200], flush=True)

        page.on("console", on_console)
        page.on("pageerror", on_pageerror)
        page.on("requestfailed", lambda r: failed.append(r.url[:150]))
        page.on("response", lambda r: failed.append(f"{r.url[:150]} -> {r.status}") if r.status >= 400 else None)

        await page.goto(f"http://127.0.0.1:{args.port}/index.html", wait_until="load", timeout=120000)
        await page.wait_for_timeout(7000)
        r = await asyncio.wait_for(page.evaluate(RUNNER), 60)
        print(ts(), "runner install:", r, flush=True)

        # gallery -> suit selection -> play (proven recipe), each step guarded
        async def step(desc, coro, ms=500):
            try:
                await asyncio.wait_for(coro, 30)
                print(ts(), f"step ok: {desc}", flush=True)
            except Exception as e:
                print(ts(), f"STEP-FAIL {desc}: {str(e)[:160]}", flush=True)
            await page.wait_for_timeout(ms)

        await step("KeyG", page.keyboard.press("KeyG"), 1200)
        for _ in range(27):
            await asyncio.wait_for(page.keyboard.press("ArrowRight"), 15)
            await page.wait_for_timeout(40)
        print(ts(), "gallery arrows done", flush=True)
        await step("Enter1", page.keyboard.press("Enter"), 1500)
        await step("KeyY", page.keyboard.press("KeyY"), 5000)
        print(ts(), "=== play ===", flush=True)
        await step("Enter2", page.keyboard.press("Enter"), 500)
        try:
            await asyncio.wait_for(page.evaluate(f"window.__RUNMODE='{args.run}'"), 20)
        except Exception as e:
            print(ts(), "RUNMODE-SET-FAIL:", str(e)[:160], flush=True)

        t_end = time.time() + (420 if args.run == "fin" else 260)
        hb = 0
        while time.time() < t_end and not done["flag"]:
            await asyncio.sleep(2)
            if page.is_closed():
                print(ts(), "PAGE CLOSED (renderer died)", flush=True)
                break
            hb += 1
            if hb % 10 == 0:
                print(ts(), "heartbeat", hb, "samples=", len(samples), "marks=", list(marks), flush=True)

        report = {"run": args.run, "samples": samples, "marks": marks,
                  "console_errors": cerr, "pageerrors": perr,
                  "failed_requests": failed, "misc_tail": misc[-20:],
                  "done": done["flag"]}
        rp = out / f"sp-v62-{args.run}-probe.json"
        rp.write_text(json.dumps(report, indent=1))
        print(ts(), "saved", rp, flush=True)
        print(ts(), "SUMMARY: done=", done["flag"], "samples=", len(samples),
              "cerr=", len(cerr), "perr=", len(perr), flush=True)
        await browser.close()

asyncio.run(asyncio.wait_for(main(), timeout=320))
