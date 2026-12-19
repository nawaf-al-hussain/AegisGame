#!/usr/bin/env python3
"""AEGIS boot gate: boot the ORIGINAL live site and the LOCAL rehost with an
identical validated recipe (swiftshader GL + rAF throttle), record every
request / console error / pageerror / failed request, screenshot both.

The game is a single self-contained HTML file: the expected request profile
for both boots is exactly [document, inline blob: script] — no external
requests of any kind.

Capture recipe notes (evidence-driven, 2026-12-17):
  - page.screenshot() and Page.captureScreenshot stall forever if the page
    sits still: the AEGIS menu leaves the compositor idle, and the capture
    waits for a frame that never comes.
  - Fix: prime the compositor with a viewport round-trip (+1px and back)
    BEFORE each attempt — guaranteed pending damage, no page mutation.
  - browser.close() can stall draining cancelled capture futures -> timebox
    it; the playwright driver kills the browser when this process exits.

Usage:
  python3 scripts/aegis_boot_gate.py [--only both|original|rehost]
Writes: report/original-boot.png, report/rehost-boot.png,
        report/boot-gate-aegis.json (merged across --only runs)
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
RAF_THROTTLE = (
    "window.requestAnimationFrame = (function(orig){"
    "  return function(cb){ return orig(function(t){"
    "    setTimeout(function(){ cb(t); }, 450); }); };"
    "})(window.requestAnimationFrame.bind(window));"
)
SETTLE_S = 10.0
VIEW = {"width": 1280, "height": 720}


async def boot_one(pw, url, png_path, label):
    browser = await pw.chromium.launch(headless=True, args=FLAGS)
    page = await browser.new_page(viewport=VIEW)
    await page.add_init_script(RAF_THROTTLE)
    reqs, cerr, perr, failed = [], [], [], []

    page.on("request", lambda r: reqs.append(
        {"url": r.url, "type": r.resource_type, "method": r.method}))
    page.on("console", lambda m: cerr.append(m.text[:500]) if m.type == "error" else None)
    page.on("pageerror", lambda e: perr.append(str(e)[:500]))
    page.on("requestfailed", lambda r: failed.append(
        {"url": r.url[:300], "failure": str(r.failure)}))
    page.on("response", lambda r: failed.append(
        {"url": r.url[:300], "status": r.status}) if r.status >= 400 else None)

    await page.goto(url, wait_until="load", timeout=90000)
    canvas_ok = True
    try:
        await page.wait_for_selector("#game", state="attached", timeout=15000)
    except Exception:
        canvas_ok = False
    await page.wait_for_timeout(int(SETTLE_S * 1000))

    shot = None
    cdp = await page.context.new_cdp_session(page)
    for attempt in range(3):
        try:
            # prime: pending damage so the compositor has a frame to hand over
            await page.set_viewport_size({"width": VIEW["width"] + 1, "height": VIEW["height"] + 1})
            await page.wait_for_timeout(350)
            await page.set_viewport_size(VIEW)
            await page.wait_for_timeout(350)
            print(f"  [{label}] Page.captureScreenshot (attempt {attempt + 1}) ...", flush=True)
            # NEVER cancel a playwright call (cancelling a pending CDP send
            # wedges the protocol connection -> every later call hangs).
            # Fire as a task and wait WITHOUT cancelling instead.
            task = asyncio.ensure_future(
                cdp.send("Page.captureScreenshot", {"format": "png"}))
            done, _ = await asyncio.wait({task}, timeout=45)
            if done:
                data = task.result().get("data")
                if data:
                    shot = base64.b64decode(data)
                    png_path.write_bytes(shot)
                    print(f"  [{label}] frame saved (attempt {attempt + 1})", flush=True)
                    break
            else:
                print(f"  [{label}] attempt {attempt + 1}: no frame in 45 s", flush=True)
        except Exception as e:
            print(f"  [{label}] attempt {attempt + 1} failed: {type(e).__name__}", flush=True)
    if not shot:
        try:
            await page.set_viewport_size({"width": VIEW["width"] + 1, "height": VIEW["height"] + 1})
            await page.wait_for_timeout(350)
            await page.set_viewport_size(VIEW)
            await page.wait_for_timeout(350)
            t2 = asyncio.ensure_future(page.screenshot())
            done, _ = await asyncio.wait({t2}, timeout=45)
            if done and not t2.exception():
                shot = await t2
                png_path.write_bytes(shot)
                print(f"  [{label}] frame saved via playwright.screenshot", flush=True)
            else:
                print(f"  [{label}] playwright.screenshot: no frame in 45 s", flush=True)
        except Exception as e:
            print(f"  [{label}] playwright.screenshot failed: {type(e).__name__}", flush=True)
    try:
        await asyncio.wait_for(browser.close(), timeout=20)
    except Exception as e:
        print(f"  [{label}] browser.close: {type(e).__name__} (proceeding)", flush=True)
    return {
        "label": label, "url": url, "canvas_seen": canvas_ok,
        "requests": reqs, "console_errors": cerr,
        "pageerrors": perr, "failed_requests": failed,
        "screenshot": str(png_path), "screenshot_bytes": len(shot) if shot else 0,
    }


def serve_dir(dir_path, port):
    handler = functools.partial(SimpleHTTPRequestHandler, directory=str(dir_path))
    httpd = ThreadingHTTPServer(("127.0.0.1", port), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def profile_of(meta, doc_url, port):
    """Request profile: resource types + any URL that is neither the
    document itself nor an inline blob: (i.e. external requests)."""
    types = [r["type"] for r in meta["requests"]]
    doc = doc_url.rstrip("/")
    external = []
    for r in meta["requests"]:
        u = r["url"]
        if u.startswith("blob:"):
            continue
        if u.rstrip("/") != doc:
            external.append(u)
    return {"types": types, "external_requests": external}


async def main():
    here = pathlib.Path(__file__).resolve().parents[1]
    ap = argparse.ArgumentParser()
    ap.add_argument("--orig-url", default="https://aegis.mnimiy.com/")
    ap.add_argument("--ref", default=str(here / "reference"))
    ap.add_argument("--port", type=int, default=8231)
    ap.add_argument("--out", default=str(here / "report"))
    ap.add_argument("--only", choices=["both", "original", "rehost"], default="both")
    a = ap.parse_args()
    out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)

    orig = rehost = None
    async with async_playwright() as pw:
        if a.only in ("both", "original"):
            orig = await boot_one(pw, a.orig_url, out / "original-boot.png", "original")
        if a.only in ("both", "rehost"):
            httpd = serve_dir(a.ref, a.port)
            try:
                rehost = await boot_one(pw, f"http://127.0.0.1:{a.port}/index.html",
                                        out / "rehost-boot.png", "rehost")
            finally:
                httpd.shutdown()

    report_path = out / "boot-gate-aegis.json"
    result = {}
    if report_path.exists() and a.only != "both":
        try:
            result = json.loads(report_path.read_text())
        except Exception:
            result = {}
    result.setdefault("date", datetime.datetime.now(datetime.timezone.utc).isoformat())
    result["date_rehost"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    result["viewport"] = VIEW
    result["settle_s"] = SETTLE_S

    if orig:
        orig_prof = profile_of(orig, a.orig_url, a.port)
        result["original"] = {**orig, "profile": orig_prof}
        result["verdict_original"] = "PASS" if (
            orig["canvas_seen"] and not orig["console_errors"]
            and not orig["pageerrors"] and not orig["failed_requests"]
            and orig["screenshot_bytes"] > 0 and not orig_prof["external_requests"]
        ) else "FAIL"
    if rehost:
        rehost_prof = profile_of(rehost, f"http://127.0.0.1:{a.port}/index.html", a.port)
        result["rehost"] = {**rehost, "profile": rehost_prof}
        result["verdict_rehost"] = "PASS" if (
            rehost["canvas_seen"] and not rehost["console_errors"]
            and not rehost["pageerrors"] and not rehost["failed_requests"]
            and rehost["screenshot_bytes"] > 0 and not rehost_prof["external_requests"]
        ) else "FAIL"

    report_path.write_text(json.dumps(result, indent=2))
    o, r = result.get("original", {}), result.get("rehost", {})
    print("original:", result.get("verdict_original"),
          "| shot:", o.get("screenshot_bytes"), "B",
          "| types:", o.get("profile", {}).get("types"),
          "| external:", o.get("profile", {}).get("external_requests"))
    print("rehost:  ", result.get("verdict_rehost"),
          "| shot:", r.get("screenshot_bytes"), "B",
          "| types:", r.get("profile", {}).get("types"),
          "| external:", r.get("profile", {}).get("external_requests"))
    ok = (result.get("verdict_original") == "PASS"
          and result.get("verdict_rehost") == "PASS")
    print("BOOT GATE:", "PASS" if ok else "FAIL")
    return 0 if ok else 3


if __name__ == "__main__":
    # os._exit: skip asyncio.run's cancellation of pending playwright futures
    # (cancelling them at shutdown can hang the interpreter). The OS reaps the
    # driver + browser processes when we exit.
    _code = asyncio.run(main())
    sys.stdout.flush(); sys.stderr.flush()
    os._exit(_code)
