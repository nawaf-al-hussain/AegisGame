"""Spider-Man mod DEPLOYED-URL probe: same recipe as spiderman_fbprobe.py
but navigates to the live deployment instead of a local server, with longer
waits for the ~33 MB glTF download over the network.

Probe-only instrumentation (preserveDrawingBuffer + readPixels); shipped
bytes untouched. Writes report/deployed-fb-*.png and
report/spiderman-deploy-fbprobe.json.

    python3 scripts/spiderman_deploy_probe.py --url https://aegisgame-spiderman.vercel.app
"""
import argparse, asyncio, base64, json, pathlib, struct, sys, time, zlib
from playwright.async_api import async_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
FLAGS = [
    "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
    "--disable-frame-rate-limit",
]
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

SNAP_JS = """() => {
  const c = document.getElementById('game');
  if (!c) return {canvas: false};
  const gl = c.getContext('webgl2') || c.getContext('webgl');
  if (!gl) return {canvas: true, gl: false, frames: window.__frames};
  const W = gl.drawingBufferWidth, H = gl.drawingBufferHeight;
  const buf = new Uint8Array(W * H * 4);
  gl.readPixels(0, 0, W, H, gl.RGBA, gl.UNSIGNED_BYTE, buf);
  const cx = W >> 1, cy = H >> 1;
  const o = (cy * W + cx) * 4;
  const center = [buf[o], buf[o+1], buf[o+2]];
  let bin = '';
  const CH = 32768;
  for (let i = 0; i < buf.length; i += CH) {
    bin += String.fromCharCode.apply(null, buf.subarray(i, Math.min(i + CH, buf.length)));
  }
  return {canvas: true, gl: true, frames: window.__frames,
          size: [W, H], center, rawB64: btoa(bin)};
}"""


def ts():
    return time.strftime("%H:%M:%S")


async def guarded(coro, timeout_s):
    """Never leave a pending CDP send wedging the connection (documented
    headless-compositor workaround; see scripts/ notes in the repo README)."""
    try:
        return await asyncio.wait_for(coro, timeout=timeout_s)
    except Exception as e:
        return f"timeout/err: {type(e).__name__}"


def write_png(path, w, h, rgba):
    rows = []
    for y in range(h - 1, -1, -1):
        rows.append(b"\x00" + bytes(rgba[y * w * 4:(y + 1) * w * 4]))
    raw = b"".join(rows)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 6))
           + chunk(b"IEND", b""))
    path.write_bytes(png)


async def snap(page, out, name, recs):
    r = await guarded(page.evaluate(SNAP_JS), 120)
    if isinstance(r, str):
        recs.append({"name": name, "error": r})
        print(ts(), f"  [{name}] snapshot skipped: {r}", flush=True)
        return
    rec = {"name": name, **{k: v for k, v in (r or {}).items() if k != "rawB64"}}
    recs.append(rec)
    print(ts(), f"  [{name}] frames={r.get('frames')} center={r.get('center')}", flush=True)
    raw = r.get("rawB64")
    if raw:
        rgba = base64.b64decode(raw)
        w, h = r["size"]
        write_png(out / f"deployed-fb-{name}.png", w, h, rgba)
        print(ts(), f"  [{name}] deployed-fb-{name}.png saved ({w}x{h})", flush=True)


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="https://aegisgame-spiderman.vercel.app")
    ap.add_argument("--out", default=str(ROOT / "report"))
    args = ap.parse_args()
    out = pathlib.Path(args.out); out.mkdir(exist_ok=True)

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True, args=FLAGS)
        page = await browser.new_page(viewport={"width": 800, "height": 450})
        await page.add_init_script(HOOKS)
        cerr, perr, failed = [], [], []
        page.on("console", lambda m: cerr.append(m.text[:400]) if m.type == "error" else None)
        page.on("pageerror", lambda e: perr.append(str(e)[:400]))
        page.on("requestfailed", lambda r: failed.append(r.url[:200]))
        page.on("response", lambda r: failed.append(f"{r.url[:200]} -> {r.status}") if r.status >= 400 else None)

        resp = await guarded(page.goto(args.url, wait_until="load", timeout=180000), 190)
        print(ts(), "goto:", str(resp)[:120], flush=True)
        try:
            await page.wait_for_selector("#game", state="attached", timeout=15000)
        except Exception:
            pass
        await page.wait_for_timeout(8000)

        recs = []

        # overview -> cycle to suit 28 (longer wait: 33 MB glTF over network)
        await page.keyboard.press("KeyG")
        await page.wait_for_timeout(1500)
        for i in range(27):
            await page.keyboard.press("ArrowRight")
            await page.wait_for_timeout(60)
        await page.wait_for_timeout(25000)
        state1 = await page.evaluate("() => ({cls: document.body.className, gallery: document.getElementById('gallery')?.title || '?'})")
        print(ts(), "state pre-Enter:", state1, flush=True)
        await page.keyboard.press("Enter")
        await page.wait_for_timeout(4000)
        hud = {}
        for sel in ["suitName", "suitLabel"]:
            try:
                hud[sel] = await page.locator(f"#{sel}").first.inner_text()
            except Exception:
                hud[sel] = "?"
        print(ts(), "HUD after cycle:", hud, flush=True)
        await snap(page, out, "podium-spiderman", recs)

        # suit up -> flight
        # flight + swing sampling (best effort: the headless swiftshader
        # renderer dies a few minutes into sustained flight even upstream)
        await page.keyboard.press("KeyY")
        await page.wait_for_timeout(8000)
        await page.keyboard.press("Enter")
        await page.wait_for_timeout(6000)
        print(ts(), "phase: swing-hold start", flush=True)
        await guarded(page.evaluate("() => window.dispatchEvent(new KeyboardEvent('keydown',{code:'KeyW',bubbles:true}))"), 20)
        swing_samples = []
        for i in range(4):
            await page.wait_for_timeout(2500)
            d = await guarded(page.evaluate("() => globalThis.__spidey?.dump?.() || null"), 30)
            swing_samples.append(d if isinstance(d, dict) else {"err": str(d)})
            print(ts(), f"swing sample {i}:", json.dumps(swing_samples[-1]), flush=True)
            if i == 1:
                await snap(page, out, "flight-swing", recs)
        await guarded(page.evaluate("() => window.dispatchEvent(new KeyboardEvent('keyup',{code:'KeyW',bubbles:true}))"), 20)

        report = {"url": args.url, "hud_cycle": hud, "snapshots": recs,
                  "swing_samples": swing_samples,
                  "console_errors": cerr, "pageerrors": perr, "failed_requests": failed}
        (out / "spiderman-deploy-fbprobe.json").write_text(json.dumps(report, indent=1))
        swing_clips = {"swingLoop", "swingDown", "swingDive", "swingQuit"}
        any_swing_clip = any((s or {}).get("clip") in swing_clips for s in swing_samples)
        verdict = (hud.get("suitName") == "SPIDER-MAN" and not cerr
                   and not failed and any_swing_clip)
        print(ts(), "VERDICT:", "PASS" if verdict else "FAIL", flush=True)
        try:
            await asyncio.wait_for(browser.close(), timeout=15)
        except Exception:
            pass
        sys.exit(0 if verdict else 1)


asyncio.run(main())
