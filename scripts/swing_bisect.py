"""Focused swing-crash bisect probe: boot -> suit 28 -> fly -> hold W ->
sample __spidey. Skips screenshots; short; flags via --no-trace/--no-line/--no-kick.
"""
import argparse, asyncio, json, sys, time
from playwright.async_api import async_playwright

FLAGS = [
    "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
    "--disable-frame-rate-limit",
]
URL = "http://127.0.0.1:8266/index.html"


def ts():
    return time.strftime("%H:%M:%S")


async def guarded(coro, t):
    try:
        return await asyncio.wait_for(coro, timeout=t)
    except Exception as e:
        return f"timeout/err: {type(e).__name__}: {e}"


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8266)
    ap.add_argument("--no-trace", action="store_true")
    ap.add_argument("--no-line", action="store_true")
    ap.add_argument("--no-kick", action="store_true")
    ap.add_argument("--dir", default="mod-dist")
    args = ap.parse_args()

    from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
    import pathlib, threading
    root = pathlib.Path(__file__).resolve().parent.parent / args.dir
    handler = lambda *a, **kw: SimpleHTTPRequestHandler(*a, directory=str(root))
    httpd = ThreadingHTTPServer(("127.0.0.1", args.port), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True, args=FLAGS)
        page = await browser.new_page(viewport={"width": 640, "height": 360})
        cerr, perr = [], []
        page.on("console", lambda m: cerr.append(m.text[:200]) if m.type == "error" else None)
        page.on("pageerror", lambda e: perr.append(str(e)[:200]))
        page.on("crash", lambda _: perr.append("PAGE CRASH"))
        logbuf = []
        page.on("console", lambda m: logbuf.append(f"{m.type}:{m.text[:160]}"))

        def dump_tail(tag):
            print(ts(), f"--- console tail [{tag}] (last 8) ---", flush=True)
            for l in logbuf[-8:]:
                print(ts(), "   ", l, flush=True)

        st = await guarded(page.goto(URL, wait_until="load", timeout=120000), 130)
        print(ts(), "goto:", str(st)[:60], flush=True)
        await guarded(page.wait_for_selector("#game", state="attached", timeout=25000), 30)
        await page.wait_for_timeout(25000)  # let the city/podium fully build

        # health telemetry: main-thread responsiveness + JS heap every 10s
        async def health(tag):
            t0 = time.time()
            r = await guarded(page.evaluate("() => new Promise(res=>{const t0=performance.now(); requestAnimationFrame(()=>res({dt:performance.now()-t0, heap:performance.memory?performance.memory.usedJSHeapSize>>20:-1}))})"), 25)
            if isinstance(r, dict):
                print(ts(), f"  HEALTH[{tag}] frame-gap={r['dt']:.0f}ms heap={r['heap']}MB", flush=True)
            else:
                print(ts(), f"  HEALTH[{tag}] UNRESPONSIVE: {str(r)[:60]}", flush=True)
                dump_tail(tag)
        async def telemetry():
            for i in range(28):
                await asyncio.sleep(10)
                await health(i)
        telemetry_task = asyncio.create_task(telemetry())

        # straight to suit 28: G, 27x right, Enter, Y, Enter
        await guarded(page.keyboard.press("KeyG"), 15)
        await page.wait_for_timeout(1200)
        for _ in range(27):
            await guarded(page.keyboard.press("ArrowRight"), 10)
            await page.wait_for_timeout(40)
        await page.wait_for_timeout(1500)
        await guarded(page.keyboard.press("Enter"), 15)
        await page.wait_for_timeout(2500)
        await guarded(page.keyboard.press("KeyY"), 15)   # suit up
        await page.wait_for_timeout(9000)
        await guarded(page.keyboard.press("Enter"), 15)  # launch
        await page.wait_for_timeout(9000)
        d = await guarded(page.evaluate("() => globalThis.__spidey?.dump?.()"), 30)
        print(ts(), "pre-W dump:", json.dumps(d) if isinstance(d,dict) else str(d)[:80], flush=True)

        # set bisect flags
        fl = []
        if args.no_trace: fl.append("flags.trace=false")
        if args.no_line: fl.append("flags.line=false")
        if args.no_kick: fl.append("flags.kick=false")
        if fl:
            await guarded(page.evaluate(f"() => {{const f=globalThis.__spidey.flags; {fl.join(';')}}}"), 20)

        # hold W via synthetic event
        await guarded(page.evaluate("() => window.dispatchEvent(new KeyboardEvent('keydown',{code:'KeyW',bubbles:true}))"), 15)
        print(ts(), "W down", flush=True)
        samples = []
        for i in range(5):
            await page.wait_for_timeout(2500)
            d = await guarded(page.evaluate("() => globalThis.__spidey?.dump?.()"), 20)
            samples.append(d if isinstance(d, dict) else {"err": str(d)})
            print(ts(), f"sample {i}:", json.dumps(samples[-1])[:220], flush=True)
        await guarded(page.evaluate("() => window.dispatchEvent(new KeyboardEvent('keyup',{code:'KeyW',bubbles:true}))"), 15)

        crashed = any("crashed" in str(s) or "PAGE CRASH" in str(s) for s in samples) or \
                  any("PAGE CRASH" in str(p) for p in perr)
        report = {"samples": samples, "console_errors": cerr, "pageerrors": perr,
                  "crashed": crashed,
                  "flags": {"no_trace": args.no_trace, "no_line": args.no_line, "no_kick": args.no_kick}}
        print(ts(), "RESULT:", "CRASHED" if crashed else "STABLE", flush=True)
        pathlib.Path(__file__).parent.parent.joinpath("report", "swing-bisect.json").write_text(
            json.dumps(report, indent=1))
        try:
            await asyncio.wait_for(browser.close(), timeout=10)
        except Exception:
            pass
        sys.exit(1 if crashed else 0)


async def timed():
    try:
        return await asyncio.wait_for(main(), timeout=560)
    except asyncio.TimeoutError:
        print(ts(), "WATCHDOG exit", flush=True)
        sys.exit(2)

asyncio.run(timed())
