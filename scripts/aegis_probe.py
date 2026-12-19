#!/usr/bin/env python3
"""AEGIS scene probe: why does the WebGL scene sometimes stay black?

Boots a target, instruments rAF (frame counter via init script), samples at
t=10/40/70 s: rAF frames so far, canvas + WebGL drawing-buffer state, and
grabs a primed CDP screenshot at each sample. Compares ORIGINAL vs REHOST.

Usage: python3 scripts/aegis_probe.py [--ref DIR]
Writes: report/scene-probe.json, report/probe-<label>-<t>s.png
"""
import argparse
import asyncio
import base64
import datetime
import functools
import json
import os
import pathlib
import sys
import threading
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

from playwright.async_api import async_playwright

FLAGS = [
    "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
    "--disable-frame-rate-limit",
]
RAF_COUNT = (
    "window.__frames=0;"
    "window.requestAnimationFrame = (function(orig){"
    "  return function(cb){ return orig(function(t){"
    "    window.__frames++;"
    "    setTimeout(function(){ cb(t); }, 450); }); };"
    "})(window.requestAnimationFrame.bind(window));"
)

SAMPLE_JS = """() => {
  const c = document.getElementById('game');
  if (!c) return {canvas: false};
  let gl = null;
  try { gl = c.getContext('webgl2') || c.getContext('webgl'); } catch (e) {}
  return {
    canvas: true,
    css: [c.clientWidth, c.clientHeight],
    buf: c.width && c.height ? [c.width, c.height] : null,
    gl: !!gl,
    drawingBuffer: gl ? [gl.drawingBufferWidth, gl.drawingBufferHeight] : null,
    ctxAttrs: gl ? gl.getContextAttributes() : null,
    frames: window.__frames,
    hidden: document.hidden,
    vis: document.visibilityState,
  };
}"""


async def probe_one(pw, url, label, out, port, throttle=""):
    browser = await pw.chromium.launch(headless=True, args=FLAGS)
    page = await browser.new_page(viewport={"width": 1280, "height": 720})
    if throttle:
        await page.add_init_script(throttle)
    msgs, perr = [], []
    page.on("console", lambda m: msgs.append({"t": m.type, "text": m.text[:300]}))
    page.on("pageerror", lambda e: perr.append(str(e)[:300]))
    await page.goto(url, wait_until="load", timeout=90000)
    samples = []
    cdp = await page.context.new_cdp_session(page)
    for t in (10, 40, 70):
        try:
            await page.wait_for_timeout((t - (samples[-1]["t"] if samples else 0)) * 1000
                                        if samples else t * 1000)
            state = await page.evaluate(SAMPLE_JS)
        except Exception as e:
            print(f"  [{label}] sample t={t}s failed: {type(e).__name__}", flush=True)
            break
        shot_b = 0
        try:
            await page.set_viewport_size({"width": 1281, "height": 721})
            await page.wait_for_timeout(400)
            await page.set_viewport_size({"width": 1280, "height": 720})
            await page.wait_for_timeout(400)
            task = asyncio.ensure_future(
                cdp.send("Page.captureScreenshot", {"format": "png"}))
            done, _ = await asyncio.wait({task}, timeout=45)
            if done:
                data = task.result().get("data")
                if data:
                    b = base64.b64decode(data)
                    (out / f"probe-{label}-{t}s.png").write_bytes(b)
                    shot_b = len(b)
        except Exception as e:
            state["shot_err"] = type(e).__name__
            print(f"  [{label}] capture t={t}s failed: {type(e).__name__}", flush=True)
        state.update({"t": t, "screenshot_bytes": shot_b})
        samples.append(state)
        print(f"  [{label}] t={t}s frames={state.get('frames')} gl={state.get('gl')} "
              f"buf={state.get('drawingBuffer')} shot={shot_b}B", flush=True)
    try:
        await asyncio.wait_for(browser.close(), timeout=15)
    except Exception:
        pass
    return {"label": label, "url": url, "samples": samples,
            "console": msgs[:60], "pageerrors": perr}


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
    ap.add_argument("--port", type=int, default=8232)
    ap.add_argument("--out", default=str(here / "report"))
    ap.add_argument("--only", choices=["both", "original", "rehost"], default="both")
    ap.add_argument("--no-throttle", action="store_true",
                    help="skip the 450ms rAF throttle (test if throttling starves the scene boot)")
    a = ap.parse_args()
    out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)

    throttle = "" if a.no_throttle else RAF_COUNT

    res = {}
    async with async_playwright() as pw:
        if a.only in ("both", "original"):
            res["original"] = await probe_one(pw, a.orig_url, "original", out, a.port,
                                              throttle)
        if a.only in ("both", "rehost"):
            httpd = serve_dir(a.ref, a.port)
            try:
                res["rehost"] = await probe_one(
                    pw, f"http://127.0.0.1:{a.port}/index.html", "rehost", out, a.port,
                    throttle)
            finally:
                httpd.shutdown()

    (out / "scene-probe.json").write_text(json.dumps(res, indent=2))
    for label, m in res.items():
        for s in m["samples"]:
            print(label, s)
    return 0


if __name__ == "__main__":
    _code = asyncio.run(main())
    sys.stdout.flush(); sys.stderr.flush()
    os._exit(_code)
