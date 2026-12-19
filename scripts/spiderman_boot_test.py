"""Boot + visual test for the Spider-Man suit #28 mod build.

Sequence: boot to hangar -> screenshot -> cycle to suit 28 (ArrowRight x27)
-> screenshot (badge + podium) -> KeyY suit-up -> wait for flight -> screenshot
(the real Spider-Man glTF should be the visible pilot). Records console
errors, page errors and failed requests; PASS requires zero of each.
"""
import argparse, asyncio, base64, json, pathlib, sys, threading, time
TS0 = time.time()
def ts(): return f"[{time.strftime('%H:%M:%S')} +{time.time()-TS0:.0f}s]"
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.async_api import async_playwright

FLAGS = [
    "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
    "--disable-frame-rate-limit",
]
# Proven gate recipe: throttle rAF before page scripts so swiftshader does
# not saturate the main thread and the compositor keeps handing frames.
RAF_THROTTLE = (
    "window.requestAnimationFrame = (function(orig){"
    "  return function(cb){ return orig(function(t){"
    "    setTimeout(function(){ cb(t); }, 450); }); };"
    "})(window.requestAnimationFrame.bind(window));"
)
VIEW = {"width": 800, "height": 450}
ROOT = pathlib.Path(__file__).resolve().parent.parent


def serve(port):
    handler = lambda *a, **kw: SimpleHTTPRequestHandler(*a, directory=str(ROOT / "mod-dist"), **kw)
    httpd = ThreadingHTTPServer(("127.0.0.1", port), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


async def grab(cdp, page, path, label, ps_tries=1):
    path = pathlib.Path(path)
    # One long-timeout attempt per path; no viewport priming (resizes force
    # extra multi-second software frames under swiftshader).
    for attempt in range(ps_tries):
        try:
            task = asyncio.ensure_future(page.screenshot(type="png", timeout=110000))
            done, _ = await asyncio.wait({task}, timeout=115)
            if done and not task.exception():
                data = task.result()
                if data:
                    path.write_bytes(data)
                    print(ts(), f"  [{label}] frame saved via page.screenshot (attempt {attempt+1})", flush=True)
                    return True
        except Exception as e:
            print(ts(), f"  [{label}] page.screenshot error {type(e).__name__}", flush=True)
    try:
        task = asyncio.ensure_future(cdp.send("Page.captureScreenshot", {"format": "png"}))
        done, _ = await asyncio.wait({task}, timeout=115)
        if done:
            data = task.result().get("data")
            if data:
                path.write_bytes(base64.b64decode(data))
                print(ts(), f"  [{label}] frame saved via CDP", flush=True)
                return True
    except Exception as e:
        print(ts(), f"  [{label}] CDP error {type(e).__name__}", flush=True)
    print(ts(), f"  [{label}] NO FRAME", flush=True)
    return False


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8239)
    ap.add_argument("--out", default=str(ROOT / "report"))
    ap.add_argument("--skip-boot", action="store_true")
    args = ap.parse_args()
    out = pathlib.Path(args.out); out.mkdir(exist_ok=True)
    serve(args.port)
    url = f"http://127.0.0.1:{args.port}/index.html"

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True, args=FLAGS)
        page = await browser.new_page(viewport=VIEW)
        await page.add_init_script(RAF_THROTTLE)
        cerr, perr, failed = [], [], []
        page.on("console", lambda m: cerr.append(m.text[:500]) if m.type == "error" else None)
        page.on("pageerror", lambda e: perr.append(str(e)[:500]))
        page.on("requestfailed", lambda r: failed.append({"url": r.url[:300], "failure": str(r.failure)}))
        page.on("response", lambda r: failed.append({"url": r.url[:300], "status": r.status}) if r.status >= 400 else None)

        await page.goto(url, wait_until="load", timeout=90000)
        canvas_ok = True
        try:
            await page.wait_for_selector("#game", state="attached", timeout=15000)
        except Exception:
            canvas_ok = False
        await page.wait_for_timeout(7000)
        cdp = await page.context.new_cdp_session(page)
        if not args.skip_boot:
            await grab(cdp, page, out / "sp-hangar-boot.png", "boot")

        # hangar overview (KeyG), cycle 0 -> 27 (28th suit), confirm, suit up
        await page.keyboard.press("KeyG")
        await page.wait_for_timeout(1500)
        for i in range(27):
            await page.keyboard.press("ArrowRight")
            await page.wait_for_timeout(60)
        await page.wait_for_timeout(2000)
        hud = {}
        for sel in ["suitName", "suitLabel"]:
            try:
                hud[sel] = await page.locator(f"#{sel}").first.inner_text()
            except Exception:
                hud[sel] = "?"
        print(ts(), "HUD:", hud, flush=True)
        await grab(cdp, page, out / "sp-hangar-selected.png", "select", ps_tries=0)
        await page.keyboard.press("Enter")
        await page.wait_for_timeout(2500)
        await page.keyboard.press("KeyY")
        await page.wait_for_timeout(12000)
        await grab(cdp, page, out / "sp-flight.png", "flight", ps_tries=0)

        report = {
            "canvas_ok": canvas_ok, "hud": hud,
            "console_errors": cerr, "pageerrors": perr, "failed_requests": failed,
        }
        (out / "spiderman-boot.json").write_text(json.dumps(report, indent=1))
        verdict = canvas_ok and not cerr and not perr and not failed
        print(json.dumps({k: (v if not isinstance(v, list) else v[:5]) for k, v in report.items()}, indent=1))
        print("VERDICT:", "PASS" if verdict else "FAIL", flush=True)
        await browser.close()
        sys.exit(0 if verdict else 1)


asyncio.run(main())
