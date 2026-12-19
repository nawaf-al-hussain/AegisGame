"""Spider-Man mod visual probe: WebGL framebuffer ground truth.

The headless compositor stalls on this page state, so we read the canvas
directly via the proven preserveDrawingBuffer + readPixels instrumentation
(probe-only; shipped bytes untouched).

Sequence: boot podium (baseline, TITAN) -> hangar overview -> cycle to suit
28 -> confirm -> podium snapshot (SPIDER-MAN, the money shot) -> KeyY suit-up
-> flight snapshot. Also records HUD text, console errors, page errors.
"""
import argparse, asyncio, base64, json, pathlib, struct, sys, threading, time, zlib
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.async_api import async_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
FLAGS = [
    "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
    "--disable-frame-rate-limit", "--enable-logging=stderr",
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


async def guarded(coro, timeout_s):
    task = asyncio.ensure_future(coro)
    done, _ = await asyncio.wait({task}, timeout=timeout_s)
    if done and task.exception() is None:
        return ("ok", task.result())
    if done:
        return ("error", str(task.exception())[:300])
    return ("timeout", None)


TS0 = time.time()
def ts(): return f"[{time.strftime('%H:%M:%S')} +{time.time()-TS0:.0f}s]"


async def snap(page, out, name, recs):
    st, r = await guarded(page.evaluate(SNAP_JS), 60)
    if st != "ok" or not isinstance(r, dict) or not r.get("gl"):
        gl = r.get("gl") if isinstance(r, dict) else None
        print(ts(), f"  [{name}] snapshot {st} gl={gl}", flush=True)
        recs.append({"name": name, "status": st})
        return
    rec = {"name": name, "frames": r.get("frames"), "size": r.get("size"),
           "center_rgb": r.get("center")}
    recs.append(rec)
    print(ts(), f"  [{name}] frames={r.get('frames')} center={r.get('center')}", flush=True)
    raw = r.get("rawB64")
    if raw:
        rgba = base64.b64decode(raw)
        w, h = r["size"]
        write_png(out / f"fb-{name}.png", w, h, rgba)
        print(ts(), f"  [{name}] fb-{name}.png saved ({w}x{h})", flush=True)


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8266)
    ap.add_argument("--out", default=str(ROOT / "report"))
    args = ap.parse_args()
    out = pathlib.Path(args.out); out.mkdir(exist_ok=True)
    handler = lambda *a, **kw: SimpleHTTPRequestHandler(*a, directory=str(ROOT / "mod-dist"), **kw)
    httpd = ThreadingHTTPServer(("127.0.0.1", args.port), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{args.port}/index.html"

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True, args=FLAGS)
        page = await browser.new_page(viewport={"width": 800, "height": 450})
        await page.add_init_script(HOOKS)
        cerr, perr, failed = [], [], []
        allmsgs=[]
        page.on("console", lambda m: (cerr.append(m.text[:400]) if m.type == "error" else allmsgs.append(m.type+": "+m.text[:300])))
        page.on("pageerror", lambda e: perr.append(str(e)[:400]))
        page.on("requestfailed", lambda r: failed.append(r.url[:200]))
        page.on("response", lambda r: failed.append(f"{r.url[:200]} -> {r.status}") if r.status >= 400 else None)
        page.on("crash", lambda _: perr.append("PAGE CRASH"))
        page.on("close", lambda _: perr.append("PAGE CLOSED"))

        st, _ = await guarded(page.goto(url, wait_until="load", timeout=120000), 130)
        print(ts(), "goto:", st, flush=True)
        try:
            await page.wait_for_selector("#game", state="attached", timeout=15000)
        except Exception:
            pass
        await page.wait_for_timeout(8000)

        recs = []

        # overview -> cycle to suit 28 -> confirm back to podium
        await page.keyboard.press("KeyG")
        await page.wait_for_timeout(1500)
        for i in range(27):
            await page.keyboard.press("ArrowRight")
            await page.wait_for_timeout(60)
        await page.wait_for_timeout(2000)
        state1 = await guarded(page.evaluate("() => ({cls: document.body.className, gallery: document.getElementById('gallery')?.title || '?'})"), 30)
        print(ts(), "state pre-Enter:", state1, flush=True)
        await page.keyboard.press("Enter")
        await page.wait_for_timeout(2500)
        state2 = await guarded(page.evaluate("() => ({cls: document.body.className, gallery: document.getElementById('gallery')?.title || '?'})"), 30)
        print(ts(), "state post-Enter:", state2, flush=True)
        hud = {}
        for sel in ["suitName", "suitLabel"]:
            try:
                hud[sel] = await page.locator(f"#{sel}").first.inner_text()
            except Exception:
                hud[sel] = "?"
        print(ts(), "HUD after cycle:", hud, flush=True)
        await snap(page, out, "podium-spiderman", recs)

        # suit up -> flight: reach the swing samples FAST (the headless
        # renderer dies a few minutes into sustained flight — upstream
        # crashes identically; see report/swing-bisect.json)
        await page.keyboard.press("KeyY")
        await page.wait_for_timeout(8000)
        await page.keyboard.press("Enter")
        await page.wait_for_timeout(6000)

        # web-swing: hold forward (synthetic KeyboardEvent; CDP Input wedges
        # at this page state) and sample the controller mid-arc
        print(ts(), "phase: swing-hold start", flush=True)
        await guarded(page.evaluate("() => window.dispatchEvent(new KeyboardEvent('keydown',{code:'KeyW',bubbles:true}))"), 20)
        print(ts(), "phase: W down dispatched", flush=True)
        swing_samples = []
        for i in range(4):
            await page.wait_for_timeout(2500)
            d = await guarded(page.evaluate("() => globalThis.__spidey?.dump?.() || null"), 30)
            swing_samples.append(d if isinstance(d, dict) else {"err": str(d)})
            print(ts(), f"swing sample {i}:", json.dumps(swing_samples[-1]), flush=True)
            if i == 1:
                await snap(page, out, "flight-swing", recs)  # mid-swing, web line up
        await guarded(page.evaluate("() => window.dispatchEvent(new KeyboardEvent('keyup',{code:'KeyW',bubbles:true}))"), 20)
        print(ts(), "phase: W up dispatched", flush=True)

        # web-shot: fire once (synthetic mousedown/up), capture bolt/splat counters
        print(ts(), "phase: webshot", flush=True)
        await guarded(page.evaluate("() => { const c=document.getElementById('game'); c.dispatchEvent(new MouseEvent('mousedown',{button:0,bubbles:true})); setTimeout(()=>window.dispatchEvent(new MouseEvent('mouseup',{button:0,bubbles:true})),90) }"), 20)
        await page.wait_for_timeout(1200)
        shot_dump = await guarded(page.evaluate("() => globalThis.__spidey?.dump?.() || null"), 30)
        shot_dump = shot_dump if isinstance(shot_dump, dict) else {"err": str(shot_dump)}
        print(ts(), "after web-shot:", json.dumps(shot_dump), flush=True)

        hud2 = {}
        for sel in ["suitName", "suitLabel"]:
            try:
                hud2[sel] = await page.locator(f"#{sel}").first.inner_text()
            except Exception:
                hud2[sel] = "?"
        report = {"hud_cycle": hud, "hud_flight": hud2, "snapshots": recs,
                  "swing_samples": swing_samples, "webshot_dump": shot_dump,
                  "console_errors": cerr, "pageerrors": perr, "failed_requests": failed,
                  "all_console": allmsgs[:60]}
        (out / "spiderman-fbprobe.json").write_text(json.dumps(report, indent=1))
        swing_clips = {"swingLoop", "swingDown", "swingDive", "swingQuit"}
        any_swing_clip = any((s or {}).get("clip") in swing_clips for s in swing_samples)
        any_anchor = any((s or {}).get("swing", {}).get("phase") == "swing" for s in swing_samples)
        verdict = (hud.get("suitName") == "SPIDER-MAN" and not cerr
                   and not perr and not failed and any_swing_clip)
        print(ts(), "VERDICT:", "PASS" if verdict else "FAIL",
              f"(swing_clip={any_swing_clip}, anchored={any_anchor})", flush=True)
        await browser.close()
        sys.exit(0 if verdict else 1)


async def timed():
    try:
        return await asyncio.wait_for(main(), timeout=1200)
    except asyncio.TimeoutError:
        print(ts(), "GLOBAL WATCHDOG: probe exceeded 20 min, exiting FAIL", flush=True)
        sys.exit(2)
asyncio.run(timed())
