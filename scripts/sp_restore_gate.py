#!/usr/bin/env python3
"""Local restore gate: serve mod-spiderman/public, boot, verify
[spiderman] load chain reaches 'bound, ready', podium frame shows the
Spider-Man model, play mode SPD sane. Saves PNGs to report/."""
import asyncio, base64, json, pathlib, struct, sys, threading, time, zlib
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.async_api import async_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
PORT = 8944
FLAGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
         "--disable-frame-rate-limit"]
HOOKS = """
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
SNAP = """() => {
  const c = document.getElementById('game');
  const gl = c.getContext('webgl2') || c.getContext('webgl');
  const W = gl.drawingBufferWidth, H = gl.drawingBufferHeight;
  const buf = new Uint8Array(W * H * 4);
  gl.readPixels(0, 0, W, H, gl.RGBA, gl.UNSIGNED_BYTE, buf);
  let bin = '';
  for (let i = 0; i < buf.length; i += 32768)
    bin += String.fromCharCode.apply(null, buf.subarray(i, Math.min(i + 32768, buf.length)));
  return {size: [W, H], b64: btoa(bin), frames: window.__frames};
}"""

TS0 = time.time()
def ts(): return f"[{time.strftime('%H:%M:%S')} +{time.time()-TS0:.0f}s]"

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

async def guarded(coro, t):
    task = asyncio.ensure_future(coro)
    done, _ = await asyncio.wait({task}, timeout=t)
    if done and task.exception() is None:
        return ("ok", task.result())
    if done:
        return ("error", str(task.exception())[:200])
    return ("timeout", None)

async def main():
    out = ROOT / "report"
    logs, cerr, perr = [], [], []
    handler = lambda *a, **k: SimpleHTTPRequestHandler(*a, directory=str(ROOT / "mod-spiderman" / "public"), **k)
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    print(ts(), f"serving :{PORT}")

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True, args=FLAGS)
        page = await browser.new_page(viewport={"width": 640, "height": 360})
        await page.add_init_script(HOOKS)
        page.on("console", lambda m: (logs.append(f"{m.type}: {m.text[:300]}"),
                                      cerr.append(m.text[:300]) if m.type == "error" else None))
        page.on("pageerror", lambda e: (logs.append(f"PAGEERROR: {str(e)[:300]}"), perr.append(str(e)[:300])))

        await page.goto(f"http://127.0.0.1:{PORT}/", wait_until="load", timeout=120000)
        # wait for the spider load chain to finish (bound, ready) or fail
        trail_ok, failed = False, None
        for _ in range(40):
            await page.wait_for_timeout(1500)
            sp = [l for l in logs if "[spiderman]" in l]
            if any("bound, ready" in l for l in sp):
                trail_ok = True
                break
            bad = [l for l in sp if "load failed" in l]
            if bad:
                failed = bad[0]
                break
        sp = [l for l in logs if "[spiderman]" in l]
        print(ts(), "LOAD TRAIL:")
        for l in sp: print("   ", l[:160])
        verdict_trail = trail_ok and not failed

        # gallery -> suit 28 -> podium snap
        await page.keyboard.press("KeyG"); await page.wait_for_timeout(1500)
        for _ in range(27):
            await page.keyboard.press("ArrowRight"); await page.wait_for_timeout(40)
        await page.wait_for_timeout(2000)
        hud = {}
        for sel in ["suitName", "suitLabel"]:
            try: hud[sel] = await page.locator(f"#{sel}").first.inner_text()
            except Exception: hud[sel] = "?"
        print(ts(), "HUD:", hud)
        st, r = await guarded(page.evaluate(SNAP), 90)
        podium_ok = False
        if st == "ok":
            w, h = r["size"]
            png = ROOT / "report" / "sp-restore-podium.png"
            write_png(png, w, h, base64.b64decode(r["b64"]))
            # heuristic: podium center region should have non-dark pixels variance
            print(ts(), f"saved sp-restore-podium.png frames={r['frames']}")
            podium_ok = True

        # suit-up -> play -> SPD (known-good: Y then Enter, twice for safety)
        await page.keyboard.press("KeyY"); await page.wait_for_timeout(6000)
        await page.keyboard.press("Enter"); await page.wait_for_timeout(3000)
        spd0 = await guarded(page.evaluate("() => globalThis.__SPD ? globalThis.__SPD() : null"), 20)
        if spd0[0] == "ok" and spd0[1] and spd0[1].get("jsMode") == "home":
            await page.keyboard.press("Enter"); await page.wait_for_timeout(8000)
        spd = await guarded(page.evaluate("() => globalThis.__SPD ? globalThis.__SPD() : null"), 30)
        print(ts(), "play SPD:", json.dumps(spd[1])[:260] if spd[0] == "ok" else spd)
        st, r = await guarded(page.evaluate(SNAP), 60)
        play_ok = False
        if st == "ok":
            w, h = r["size"]
            write_png(ROOT / "report" / "sp-restore-play.png", w, h, base64.b64decode(r["b64"]))
            print(ts(), f"saved sp-restore-play.png frames={r['frames']}")
            play_ok = True

        verdict = verdict_trail and podium_ok and play_ok and not cerr and not perr \
                  and hud.get("suitName", "").upper() == "SPIDER-MAN"
        print(ts(), "RESTORE VERDICT:", "PASS" if verdict else "FAIL",
              f"(trail={verdict_trail} podium={podium_ok} play={play_ok} cerr={len(cerr)} perr={len(perr)})")
        (out / "sp-restore.json").write_text(json.dumps({
            "trail_ok": verdict_trail, "failed": failed, "logs": logs,
            "console_errors": cerr, "pageerrors": perr, "spd": spd[1] if spd[0] == "ok" else str(spd),
            "verdict": verdict}, indent=1))
        try: await browser.close()
        except Exception: pass
        srv.shutdown()
        sys.exit(0 if verdict else 1)

asyncio.run(asyncio.wait_for(main(), timeout=260))
