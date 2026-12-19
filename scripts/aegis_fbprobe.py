#!/usr/bin/env python3
"""AEGIS framebuffer probe: read the WebGL canvas content DIRECTLY, bypassing
the headless compositor (which can starve/stall and produce black captures).

Init-script hooks (documented instrumentation, applied identically to both
sides; they change nothing about shipped bytes):
  - force preserveDrawingBuffer:true on WebGL contexts so readPixels works
  - rAF frame counter
  - unhandledrejection logging
Samples at t=15/45 s: frame count, center-pixel RGB, plus a downsampled copy
of the whole framebuffer returned as base64 and rebuilt into a PNG.

Usage: python3 scripts/aegis_fbprobe.py [--only rehost|original]
Writes: report/fb-<label>-<t>s.png, report/fbprobe-<label>.json
"""
import argparse
import asyncio
import base64
import functools
import json
import os
import pathlib
import struct
import sys
import threading
import zlib
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

from playwright.async_api import async_playwright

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
addEventListener('unhandledrejection', (e) => {
  const r = e.reason;
  console.error('[hook] UNHANDLED REJECTION: ' + (r && (r.stack || r.message || String(r))));
});
"""

SNAP_JS = """() => {
  const c = document.getElementById('game');
  if (!c) return {canvas: false};
  const gl = c.getContext('webgl2') || c.getContext('webgl');
  if (!gl) return {canvas: true, gl: false, frames: window.__frames};
  const W = gl.drawingBufferWidth, H = gl.drawingBufferHeight;
  const buf = new Uint8Array(W * H * 4);
  gl.readPixels(0, 0, W, H, gl.RGBA, gl.UNSIGNED_BYTE, buf);
  // center pixel (full res)
  const cx = W >> 1, cy = H >> 1;
  const o = (cy * W + cx) * 4;
  const center = [buf[o], buf[o+1], buf[o+2]];
  // brightness histogram on a 16x16 grid + downsample 320x180
  const SW = 320, SH = 180;
  const small = new Uint8Array(SW * SH * 4);
  let lit = 0;
  for (let y = 0; y < SH; y++) {
    for (let x = 0; x < SW; x++) {
      const sx = Math.floor(x * W / SW), sy = Math.floor(y * H / SH);
      const so = (sy * W + sx) * 4, doo = (y * SW + x) * 4;
      small[doo] = buf[so]; small[doo+1] = buf[so+1];
      small[doo+2] = buf[so+2]; small[doo+3] = 255;
      if (buf[so] + buf[so+1] + buf[so+2] > 90) lit++;
    }
  }
  // alpha-encode as PNG-ish raw; ship base64 of the raw small buffer
  let bin = '';
  const CH = 32768;
  for (let i = 0; i < small.length; i += CH) {
    bin += String.fromCharCode.apply(null, small.subarray(i, Math.min(i + CH, small.length)));
  }
  return {
    canvas: true, gl: true, frames: window.__frames,
    size: [W, H], center, litGrid: lit, rawB64: btoa(bin),
  };
}"""


def write_png(path, w, h, rgba):
    # rows are bottom-up (GL origin) -> flip
    rows = []
    for y in range(h - 1, -1, -1):
        row = rgba[y * w * 4:(y + 1) * w * 4]
        rows.append(b"\x00" + bytes(row))
    raw = b"".join(rows)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
           + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))
    path.write_bytes(png)


async def guarded(coro, timeout_s):
    task = asyncio.ensure_future(coro)
    done, _ = await asyncio.wait({task}, timeout=timeout_s)
    if done and task.exception() is None:
        return ("ok", task.result())
    if done:
        return ("error", str(task.exception())[:200])
    return ("timeout", None)


async def probe(pw, url, label, out):
    browser = await pw.chromium.launch(headless=True, args=FLAGS)
    page = await browser.new_page(viewport={"width": 1280, "height": 720})
    await page.add_init_script(HOOKS)
    msgs = []
    page.on("console", lambda m: msgs.append({"t": m.type, "text": m.text[:200]}))
    st, _ = await guarded(page.goto(url, wait_until="load", timeout=120000), 130)
    print(f"  [{label}] goto: {st}", flush=True)

    samples = []
    t_prev = 0
    for t in (15, 45):
        s, _ = await guarded(page.wait_for_timeout(int((t - t_prev) * 1000)), t - t_prev + 10)
        t_prev = t
        st2, snap = await guarded(page.evaluate(SNAP_JS), 40)
        if st2 != "ok":
            print(f"  [{label}] t={t}s snapshot: {st2}", flush=True)
            samples.append({"t": t, "status": st2})
            continue
        rec = {"t": t, "frames": snap.get("frames"), "gl": snap.get("gl"),
               "size": snap.get("size"), "center_rgb": snap.get("center"),
               "lit16": snap.get("litGrid")}
        samples.append(rec)
        print(f"  [{label}] t={t}s frames={rec['frames']} center={rec['center_rgb']} "
              f"lit_cells={rec['lit16']}/256", flush=True)
        raw = snap.get("rawB64")
        if raw:
            rgba = base64.b64decode(raw)
            write_png(out / f"fb-{label}-{t}s.png", 320, 180, rgba)
    try:
        await asyncio.wait_for(browser.close(), timeout=15)
    except Exception:
        pass
    (out / f"fbprobe-{label}.json").write_text(json.dumps(
        {"label": label, "url": url, "samples": samples,
         "console": msgs[:30]}, indent=2))
    return samples


def serve_dir(dir_path, port):
    handler = functools.partial(SimpleHTTPRequestHandler, directory=str(dir_path))
    httpd = ThreadingHTTPServer(("127.0.0.1", port), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


async def main():
    here = pathlib.Path(__file__).resolve().parents[1]
    ap = argparse.ArgumentParser()
    ap.add_argument("--orig-url", default="https://aegis.mnimiy.com/")
    ap.add_argument("--ref", default=str(here / "reference"))
    ap.add_argument("--port", type=int, default=8236)
    ap.add_argument("--out", default=str(here / "report"))
    ap.add_argument("--only", choices=["both", "original", "rehost"], default="both")
    a = ap.parse_args()
    out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)

    async with async_playwright() as pw:
        if a.only in ("both", "rehost"):
            httpd = serve_dir(a.ref, a.port)
            try:
                await probe(pw, f"http://127.0.0.1:{a.port}/index.html", "rehost", out)
            finally:
                httpd.shutdown()
        if a.only in ("both", "original"):
            await probe(pw, a.orig_url, "original", out)
    return 0


if __name__ == "__main__":
    _code = asyncio.run(main())
    sys.stdout.flush(); sys.stderr.flush()
    os._exit(_code)
