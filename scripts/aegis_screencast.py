#!/usr/bin/env python3
"""AEGIS screencast probe: force continuous compositor frame production.

Page.captureScreenshot waits for a frame that a static/idle page may never
produce (and a pending capture wedges other CDP commands). Page.startScreencast
instead DRIVES frame production continuously and delivers frames as events —
the mechanism headless recorders use. Collect N frames, ack each, save all.

Usage: python3 scripts/aegis_screencast.py [--only rehost|original] [--settle 12]
Writes: report/cast-<label>-NN.png, report/cast-<label>.json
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


async def cast(pw, url, label, out, settle, want):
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
    got_all = asyncio.Event()

    def on_frame(params):
        frames.append(params)
        # ack promptly so the next frame can be produced
        try:
            sid = params.get("sessionId")
            if sid:
                asyncio.ensure_future(
                    cdp.send("Page.screencastFrameAck", {"sessionId": sid}))
        except Exception:
            pass
        if len(frames) >= want:
            got_all.set()

    cdp.on("Page.screencastFrame", on_frame)
    await cdp.send("Page.startScreencast", {
        "format": "png", "everyFrame": True,
        "maxWidth": 1280, "maxHeight": 720,
    })
    try:
        await asyncio.wait_for(got_all.wait(), timeout=75)
    except asyncio.TimeoutError:
        print(f"  [{label}] collected {len(frames)}/{want} frames in 75 s", flush=True)
    try:
        await cdp.send("Page.stopScreencast")
    except Exception:
        pass

    saved = []
    for i, f in enumerate(frames):
        data = f.get("data")
        if data:
            b = base64.b64decode(data)
            name = f"cast-{label}-{i:02d}.png"
            (out / name).write_bytes(b)
            saved.append({"frame": i, "file": name, "bytes": len(b)})
            print(f"  [{label}] cast frame {i}: {len(b)} B", flush=True)

    try:
        await asyncio.wait_for(browser.close(), timeout=15)
    except Exception:
        pass
    return {"label": label, "settle_s": settle, "want": want,
            "collected": len(frames), "saved": saved,
            "console_errors": cerr, "pageerrors": perr,
            "failed_requests": failed}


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
    ap.add_argument("--port", type=int, default=8234)
    ap.add_argument("--out", default=str(here / "report"))
    ap.add_argument("--only", choices=["both", "original", "rehost"], default="both")
    ap.add_argument("--settle", type=float, default=12.0)
    ap.add_argument("--frames", type=int, default=10)
    a = ap.parse_args()
    out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)

    res = {}
    async with async_playwright() as pw:
        if a.only in ("both", "original"):
            res["original"] = await cast(pw, a.orig_url, "original", out,
                                         a.settle, a.frames)
        if a.only in ("both", "rehost"):
            httpd = serve_dir(a.ref, a.port)
            try:
                res["rehost"] = await cast(
                    pw, f"http://127.0.0.1:{a.port}/index.html", "rehost", out,
                    a.settle, a.frames)
            finally:
                httpd.shutdown()

    for label, m in res.items():
        (out / f"cast-{label}.json").write_text(json.dumps(m, indent=2))
    print(json.dumps({k: {"collected": v["collected"],
                          "sizes": [s["bytes"] for s in v["saved"]]}
                      for k, v in res.items()}))
    return 0


if __name__ == "__main__":
    _code = asyncio.run(main())
    sys.stdout.flush(); sys.stderr.flush()
    os._exit(_code)
