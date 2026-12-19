#!/usr/bin/env python3
"""AEGIS frame-burst probe: is the 'black scene' a capture race artifact?

Boots a target, waits SETTLE seconds, then takes N primed CDP screenshots at
short intervals. If the WebGL scene appears in ANY frame, the game renders
correctly and the black frames were compositor-timing artifacts.

Usage: python3 scripts/aegis_frames.py [--only rehost|original] [--settle 12]
Writes: report/burst-<label>-NN.png, report/frames-<label>.json
"""
import argparse
import asyncio
import base64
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
RAF_THROTTLE = (
    "window.requestAnimationFrame = (function(orig){"
    "  return function(cb){ return orig(function(t){"
    "    setTimeout(function(){ cb(t); }, 450); }); };"
    "})(window.requestAnimationFrame.bind(window));"
)


async def burst(pw, url, label, out, settle, n, gap_s):
    browser = await pw.chromium.launch(headless=True, args=FLAGS)
    page = await browser.new_page(viewport={"width": 1280, "height": 720})
    await page.add_init_script(RAF_THROTTLE)
    cerr, perr, failed = [], [], []
    page.on("console", lambda m: cerr.append(m.text[:300]) if m.type == "error" else None)
    page.on("pageerror", lambda e: perr.append(str(e)[:300]))
    page.on("response", lambda r: failed.append({"url": r.url[:200], "status": r.status})
            if r.status >= 400 else None)
    await page.goto(url, wait_until="load", timeout=90000)
    await page.wait_for_timeout(int(settle * 1000))
    cdp = await page.context.new_cdp_session(page)
    frames = []
    for i in range(n):
        try:
            await page.set_viewport_size({"width": 1281, "height": 721})
            await page.wait_for_timeout(300)
            await page.set_viewport_size({"width": 1280, "height": 720})
            await page.wait_for_timeout(300)
            task = asyncio.ensure_future(
                cdp.send("Page.captureScreenshot", {"format": "png"}))
            done, _ = await asyncio.wait({task}, timeout=25)
            if done and task.exception() is None:
                data = task.result().get("data")
                if data:
                    b = base64.b64decode(data)
                    name = f"burst-{label}-{i:02d}.png"
                    (out / name).write_bytes(b)
                    frames.append({"frame": i, "file": name, "bytes": len(b)})
                    print(f"  [{label}] frame {i}: {len(b)} B", flush=True)
                else:
                    frames.append({"frame": i, "bytes": 0})
                    print(f"  [{label}] frame {i}: empty", flush=True)
            else:
                frames.append({"frame": i, "bytes": -1})
                print(f"  [{label}] frame {i}: capture stalled", flush=True)
        except Exception as e:
            frames.append({"frame": i, "error": type(e).__name__})
            print(f"  [{label}] frame {i}: {type(e).__name__}", flush=True)
        await page.wait_for_timeout(int(gap_s * 1000))
    try:
        await asyncio.wait_for(browser.close(), timeout=15)
    except Exception:
        pass
    return {"label": label, "settle_s": settle, "frames": frames,
            "console_errors": cerr, "pageerrors": perr, "failed_requests": failed}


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
    ap.add_argument("--port", type=int, default=8233)
    ap.add_argument("--out", default=str(here / "report"))
    ap.add_argument("--only", choices=["both", "original", "rehost"], default="both")
    ap.add_argument("--settle", type=float, default=12.0)
    ap.add_argument("--frames", type=int, default=8)
    ap.add_argument("--gap", type=float, default=1.6)
    a = ap.parse_args()
    out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)

    res = {}
    async with async_playwright() as pw:
        if a.only in ("both", "original"):
            res["original"] = await burst(pw, a.orig_url, "original", out,
                                          a.settle, a.frames, a.gap)
        if a.only in ("both", "rehost"):
            httpd = serve_dir(a.ref, a.port)
            try:
                res["rehost"] = await burst(
                    pw, f"http://127.0.0.1:{a.port}/index.html", "rehost", out,
                    a.settle, a.frames, a.gap)
            finally:
                httpd.shutdown()

    for label, m in res.items():
        (out / f"frames-{label}.json").write_text(json.dumps(m, indent=2))
    print(json.dumps({k: [f.get("bytes") for f in v["frames"]] for k, v in res.items()}))
    return 0


if __name__ == "__main__":
    _code = asyncio.run(main())
    sys.stdout.flush(); sys.stderr.flush()
    os._exit(_code)
