#!/usr/bin/env python3
"""Light probe: boot the v6 page, collect console/page errors during script
evaluation + early load, then close BEFORE the heavy glTF parse OOMs the
sandbox chromium (1.5 GB cgroup limit, environmental - see v4/v5 records)."""
import asyncio, json, sys
from playwright.async_api import async_playwright

URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8788/index.html"

async def main():
    errors, logs = [], []
    async with async_playwright() as p:
        browser = await p.chromium.launch(args=["--disable-gpu", "--no-sandbox"])
        page = await browser.new_page(viewport={"width": 420, "height": 320})
        page.on("console", lambda m: logs.append(f"{m.type}: {m.text[:160]}") or (m.type in ("error",) and errors.append(m.text[:300])))
        page.on("pageerror", lambda e: errors.append("PAGEERROR: " + str(e)[:300]))
        try:
            await page.goto(URL, wait_until="domcontentloaded", timeout=30000)
            await asyncio.sleep(6)  # scripts evaluate; glTF fetch starts (we bail before parse finishes)
        finally:
            await browser.close()
    print(json.dumps({"console_errors": errors, "log_count": len(logs), "sample": logs[:6]}, indent=1))
    sys.exit(1 if errors else 0)

asyncio.run(main())
