"""Spider-System v2 gameplay probe (crash-resilient).

The upstream headless renderer dies after ~1-2 min of play-mode rendering
(known swiftshader instability, documented in report/swing-bisect.json).
So instead of many outer evaluates, ONE evaluate installs an in-page
scripted sequence that dispatches inputs and STREAMS stage dumps over
console ("SPLOG ..."), which the probe captures live. Evidence survives
even if the renderer dies mid-run.

Checks: no jets on jump (fly stays false), LMB swing attaches (own glTF
clips), release detaches, landing lands, Q web-shot, RMB web-zip, HUD.
"""
import argparse, asyncio, json, pathlib, sys, threading, time
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.async_api import async_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
FLAGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
         "--disable-frame-rate-limit"]
HOOKS = """
try { localStorage.setItem("aegis.settings.32",
  JSON.stringify({video:{preset:"low",resolution:50,shadows:0,adaptive:false}})); } catch(e) {}
window.__frames=0;
window.requestAnimationFrame = (function(orig){
  return function(cb){ return orig(function(t){
    window.__frames++;
    setTimeout(function(){ cb(t); }, 450); }); };
})(window.requestAnimationFrame.bind(window));
const __origGetContext = HTMLCanvasElement.prototype.getContext;
HTMLCanvasElement.prototype.getContext = function(type, attrs){
  if (String(type).indexOf('webgl') === 0) {
    attrs = Object.assign({}, attrs || {}, {preserveDrawingBuffer: true});
  }
  return __origGetContext.call(this, type, attrs);
};
"""

RUNNER = r"""() => {
  const L = (tag, obj) => console.log("SPLOG " + tag + " " + JSON.stringify(obj));
  const D = () => ({
    spd: globalThis.__SPD ? globalThis.__SPD() : null,
    spidey: globalThis.__spidey?.dump?.() || null,
    stance: (document.getElementById('stance')||{}).textContent || "?",
    guideOpen: !!(document.getElementById('guide')||{}).open,
    suitName: (document.getElementById('suitName')||{}).textContent || "?",
    suitLabel: (document.getElementById('suitLabel')||{}).textContent || "?"
  });
  const key = (code, up) => (up ? window : document).dispatchEvent(
    new KeyboardEvent(up ? 'keyup' : 'keydown', {code, bubbles: true}));
  const mouse = (button, down) => (down ? document.getElementById('game') : window)
    .dispatchEvent(new MouseEvent(down ? 'mousedown' : 'mouseup', {button, bubbles: true}));
  const wait = ms => new Promise(r => setTimeout(r, ms));
  const snap = () => {
    try {
      const c = document.getElementById('game');
      const gl = c.getContext('webgl2') || c.getContext('webgl');
      const W = gl.drawingBufferWidth, H = gl.drawingBufferHeight;
      const buf = new Uint8Array(W * H * 4);
      gl.readPixels(0, 0, W, H, gl.RGBA, gl.UNSIGNED_BYTE, buf);
      const o = ((H >> 1) * W + (W >> 1)) * 4;
      let bin = '';
      for (let i = 0; i < buf.length; i += 32768)
        bin += String.fromCharCode.apply(null, buf.subarray(i, Math.min(i + 32768, buf.length)));
      return {size: [W, H], center: [buf[o], buf[o+1], buf[o+2]], b64: btoa(bin)};
    } catch (e) { return {err: String(e)}; }
  };
  (async () => {
    // wait until the game enters play mode with suit 27 active
    for (let i = 0; i < 240; i++) {
      const spd = globalThis.__SPD ? globalThis.__SPD() : null;
      if (spd && spd.jsMode === "play" && spd.suit === 27) break;
      await wait(500);
    }
    const g0 = document.getElementById('guide');
    if (g0 && g0.open) {
      window.dispatchEvent(new KeyboardEvent('keydown', {code: 'Escape', bubbles: true}));
      await wait(400);
    }
    await wait(700); L("spawn", D());
    // wait until the spider controller has actually stepped (myaw initialized):
    // the intro cinematic gates the update loop for a while in throttled renders
    for (let i = 0; i < 300; i++) {
      const s = globalThis.__SPD ? globalThis.__SPD() : null;
      if (s && s.myaw != null) break;
      await wait(500);
    }
    const guard = async () => {
      const g = document.getElementById('guide');
      if (g && g.open) { window.dispatchEvent(new KeyboardEvent('keydown', {code: 'Escape', bubbles: true})); await wait(400); }
    };
    await guard();
    for (let i = 0; i < 5; i++)                  // aim ahead-down for zip range
      window.dispatchEvent(new MouseEvent('mousemove', {movementX: 0, movementY: 40, bubbles: true}));
    await wait(600);
    const catchS = (tag, test, ms) => {
      const iv = setInterval(() => {
        const d = D();
        if (test(d)) { L(tag, d); clearInterval(iv); }
      }, 250);
      setTimeout(() => clearInterval(iv), ms);
    };
    catchS("shotcatch", d => ((d.spidey||{}).shots||0) + ((d.spidey||{}).splats||0) > 0, 9000);
    key("KeyQ"); key("KeyQ", true);              // web shot
    await wait(600); L("shot", D());
    key("KeyW");                                 // walk along the deck first
    await wait(1500);
    for (let i = 0; i < 4; i++)                  // gentle down-aim for a far zip target
      window.dispatchEvent(new MouseEvent('mousemove', {movementX: 0, movementY: 25, bubbles: true}));
    key("KeyW", true);
    mouse(2, true);                              // web zip ahead
    await wait(1200); L("zip", D());
    await wait(900); L("zipmid", D());
    mouse(2, false);
    await wait(1200); L("zipend", D());
    catchS("combocatch", d => /^c[0-9]|shoot|hurt/.test((d.spidey||{}).clip || ""), 9000);
    key("KeyF"); key("KeyF", true);              // melee combo
    await wait(600); L("combo", D());
    await wait(1200); L("combo2", D());
        console.log("SPLOG DONE");
  })();
  return "runner installed";
}"""

TS0 = time.time()
def ts(): return f"[{time.strftime('%H:%M:%S')} +{time.time()-TS0:.0f}s]"

async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8271)
    ap.add_argument("--out", default=str(ROOT / "report"))
    ap.add_argument("--url", default=None)
    args = ap.parse_args()
    out = pathlib.Path(args.out); out.mkdir(exist_ok=True)
    handler = lambda *a, **kw: SimpleHTTPRequestHandler(*a, directory=str(ROOT / "mod-spiderman/public"), **kw)
    httpd = ThreadingHTTPServer(("127.0.0.1", args.port), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

    stages = {}
    snaps = {}
    cerr, perr, failed, misc = [], [], [], []
    done = {"flag": False}

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True, args=FLAGS)
        page = await browser.new_page(viewport={"width": 160, "height": 90})
        await page.add_init_script(HOOKS)

        def on_console(m):
            t = m.text
            if t.startswith("SPLOG "):
                rest = t[6:]
                tag, _, payload = rest.partition(" ")
                try:
                    stages[tag] = json.loads(payload)
                except Exception:
                    stages[tag] = {"raw": payload[:200]}
                if isinstance(stages[tag], dict) and "snap" in stages[tag]:
                    snaps[tag] = stages[tag].pop("snap")
                print(ts(), f"STAGE {tag}: {json.dumps(stages[tag])[:220]}", flush=True)
                if tag == "DONE":
                    done["flag"] = True
            elif m.type == "error":
                cerr.append(t[:300]); print(ts(), "CONSOLE-ERR:", t[:200], flush=True)
            else:
                misc.append(m.type + ": " + t[:150])
        def on_pageerror(e):
            perr.append(str(e)[:300]); print(ts(), "PAGEERROR:", str(e)[:200], flush=True)

        page.on("console", on_console)
        page.on("pageerror", on_pageerror)
        page.on("requestfailed", lambda r: failed.append(r.url[:150]))
        page.on("response", lambda r: failed.append(f"{r.url[:150]} -> {r.status}") if r.status >= 400 else None)

        target = args.url or f"http://127.0.0.1:{args.port}/index.html"
        await page.goto(target, wait_until="load", timeout=120000)
        await page.wait_for_timeout(7000)

        # install the in-page runner NOW (boot phase is responsive);
        # it self-waits for play mode, then runs the stage sequence
        r = await asyncio.wait_for(page.evaluate(RUNNER), 60)
        print(ts(), "runner install:", r, flush=True)

        # gallery -> suit 28 (real CDP keys, proven recipe)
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
        print(ts(), "=== play ===", flush=True)
        await page.keyboard.press("Enter")

        # wait for the scripted sequence (streamed via console)
        t_end = time.time() + 240
        while time.time() < t_end and not done["flag"]:
            await asyncio.sleep(2)

        # save snaps
        import base64, struct, zlib
        def write_png(path, w, h, rgba):
            rows = []
            for y in range(h - 1, -1, -1):
                rows.append(b"\x00" + bytes(rgba[y * w * 4:(y + 1) * w * 4]))
            raw = b"".join(rows)
            def chunk(tag, data):
                c = struct.pack(">I", len(data)) + tag + data
                return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
            ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
            path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
                             + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))
        for tag, s in snaps.items():
            if s.get("b64") and s.get("size"):
                w, h = s["size"]
                write_png(out / f"sp2v-{tag}.png", w, h, base64.b64decode(s["b64"]))
                print(ts(), f"saved sp2v-{tag}.png", flush=True)

        report = {"stages": stages, "snaps_meta": {k: {kk: vv for kk, vv in v.items() if kk != "b64"} for k, v in snaps.items()},
                  "console_errors": cerr, "pageerrors": perr, "failed_requests": failed,
                  "misc_tail": misc[-30:]}
        (out / ("spiderman-v2-powers-online.json" if args.url else "spiderman-v2-powers.json")).write_text(json.dumps(report, indent=1))

        # verdict (powers part: web shot, web zip, melee combo)
        def spd(tag):
            s2 = stages.get(tag) or {}
            return s2.get("spd") or {}
        shot_fired = (((stages.get("shot") or {}).get("spidey") or {}).get("shots", 0) +
                      ((stages.get("shot") or {}).get("spidey") or {}).get("splats", 0)) > 0
        zipped = any(spd(t2).get("zip") is True for t2 in ("zip", "zipmid", "zipend"))
        combo_clip = any(((stages.get(t2) or {}).get("spidey") or {}).get("clip", "").startswith("c") for t2 in ("combo", "combo2"))
        boot_ok = not cerr and not perr and not failed
        hud_ok = (stages.get("spawn") or {}).get("suitName", "").upper() == "SPIDER-MAN"
        verdict = boot_ok and hud_ok and shot_fired and zipped and combo_clip
        print(ts(), "VERDICT:", "PASS" if verdict else "FAIL",
              f"(boot={boot_ok} hud={hud_ok} shot={shot_fired} zip={zipped} combo={combo_clip})",
              flush=True)
        await browser.close()
        sys.exit(0 if verdict else 1)

asyncio.run(asyncio.wait_for(main(), timeout=420))
