import asyncio, pathlib, threading
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.async_api import async_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
FLAGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--disable-frame-rate-limit"]

def serve(port):
    handler = lambda *a, **kw: SimpleHTTPRequestHandler(*a, directory=str(ROOT / "mod-dist"), **kw)
    httpd = ThreadingHTTPServer(("127.0.0.1", port), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

async def main():
    serve(8253)
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True, args=FLAGS)
        page = await browser.new_page(viewport={"width": 1280, "height": 720})
        page.on("pageerror", lambda e: print("PAGEERROR STACK:\n", getattr(e, "stack", str(e)), flush=True))
        page.on("console", lambda m: print("CONSOLE", m.type, m.text[:300], flush=True) if m.type in ("error", "warning") else None)
        await page.goto("http://127.0.0.1:8253/index.html", wait_until="load", timeout=90000)
        await page.wait_for_timeout(8000)
        print("done waiting")
        await browser.close()

asyncio.run(main())
