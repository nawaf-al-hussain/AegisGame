"""Online visual gate: boot the deployed site, cycle to suit 28, capture
podium framebuffer (spider on the podium) + suit-up + play-mode frames."""
import asyncio, base64, json, pathlib, struct, sys, threading, time, zlib
from playwright.async_api import async_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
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
    cerr, perr, failed = [], [], []
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True, args=FLAGS)
        page = await browser.new_page(viewport={"width": 640, "height": 360})
        await page.add_init_script(HOOKS)
        page.on("console", lambda m: cerr.append(m.text[:300]) if m.type == "error" else None)
        page.on("pageerror", lambda e: perr.append(str(e)[:300]))
        page.on("requestfailed", lambda r: failed.append(r.url[:200]))
        page.on("response", lambda r: failed.append(f"{r.url[:200]} -> {r.status}") if r.status >= 400 else None)

        await page.goto(URL, wait_until="load", timeout=120000)
        await page.wait_for_timeout(8000)
        print(ts(), "booted, frames:", await guarded(page.evaluate("() => window.__frames"), 15))

        # gallery -> suit 28 -> podium snap
        await page.keyboard.press("KeyG")
        await page.wait_for_timeout(1300)
        for _ in range(27):
            await page.keyboard.press("ArrowRight")
            await page.wait_for_timeout(40)
        await page.wait_for_timeout(1500)
        hud = {}
        for sel in ["suitName", "suitLabel"]:
            try:
                hud[sel] = await page.locator(f"#{sel}").first.inner_text()
            except Exception:
                hud[sel] = "?"
        print(ts(), "HUD:", hud, flush=True)
        st, r = await guarded(page.evaluate(SNAP), 90)
        if st == "ok":
            w, h = r["size"]
            write_png(out / "sp2-online-podium.png", w, h, base64.b64decode(r["b64"]))
            print(ts(), f"saved sp2-online-podium.png frames={r['frames']}", flush=True)

        # suit-up -> play -> snap
        await page.keyboard.press("KeyY")
        await page.wait_for_timeout(6000)
        await page.keyboard.press("Enter")
        await page.wait_for_timeout(4000)
        spd = await guarded(page.evaluate("() => globalThis.__SPD ? globalThis.__SPD() : null"), 30)
        print(ts(), "play SPD:", json.dumps(spd[1])[:220] if spd[0] == "ok" else spd, flush=True)
        st, r = await guarded(page.evaluate(SNAP), 90)
        if st == "ok":
            w, h = r["size"]
            write_png(out / "sp2-online-play.png", w, h, base64.b64decode(r["b64"]))
            print(ts(), f"saved sp2-online-play.png frames={r['frames']}", flush=True)

        (out / "sp2-online-visual.json").write_text(json.dumps({
            "url": URL, "hud": hud, "console_errors": cerr, "pageerrors": perr,
            "failed_requests": failed}, indent=1))
        verdict = hud.get("suitName", "").upper() == "SPIDER-MAN" and not cerr and not perr and not failed
        print(ts(), "VISUAL VERDICT:", "PASS" if verdict else "FAIL", flush=True)
        await browser.close()
        sys.exit(0 if verdict else 1)

asyncio.run(asyncio.wait_for(main(), timeout=420))
