import asyncio, threading, time, pathlib, subprocess
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.async_api import async_playwright
ROOT=pathlib.Path("/home/z/my-project/AegisGame")
FLAGS=["--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader","--disable-frame-rate-limit","--process-per-site","--js-flags=--max-old-space-size=1024","--in-process-gpu"]
HOOKS="""
try { localStorage.setItem("aegis.settings.32",
  JSON.stringify({video:{preset:"low",resolution:50,shadows:0,adaptive:false}})); } catch(e) {}
window.requestAnimationFrame=(function(o){return function(cb){return o(function(t){setTimeout(function(){cb(t)},450)})}})(window.requestAnimationFrame.bind(window));
"""
stop=False
def watch():
    peak=0
    while not stop:
        try:
            out=subprocess.run(["ps","-eo","rss,comm","--no-headers"],capture_output=True,text=True).stdout
            tot=sum(int(l.split()[0]) for l in out.splitlines() if "chrome" in l)
            peak=max(peak,tot)
            print(f"[rss] chrome total {tot//1024}MB peak {peak//1024}MB",flush=True)
        except Exception: pass
        time.sleep(4)
threading.Thread(target=watch,daemon=True).start()
async def main():
    out=ROOT/"report/_bisect"
    BASE=(ROOT/"mod-spiderman/public/index.html.bak-v3").read_bytes()
    MOD4=(open("/home/z/my-project/AegisGame/scripts/spider_module_stub.js","rb").read() if __import__("os").environ.get("STUB") else (ROOT/"scripts/spider_module_v4.js").read_text().encode())
    CTL4=(ROOT/"scripts/spider_controller_v4.js").read_text().encode()
    SI_HEAD=b"function SI(NA){if(__spActive()&&!ZA.dead){__spStep(NA);return}if(ZA.dead){"
    V3=b"/*SPIDER_SYSTEM_V3*/"
    Y3_START=b"function y3({rig:g}){"; Y3_END=b"var iu={pulse:"
    h=BASE; i=h.find(Y3_START); j=h.find(Y3_END); h=h[:i]+MOD4+h[j:]
    i=h.find(V3); j=h.find(SI_HEAD)+len(SI_HEAD); h=h[:i]+b"/*RSS*/"+CTL4+b"\n"+SI_HEAD+h[j:]
    (out/"index.html").write_bytes(h)
    handler=lambda *a,**kw: SimpleHTTPRequestHandler(*a,directory=str(out),**kw)
    httpd=ThreadingHTTPServer(("127.0.0.1",8299),handler)
    threading.Thread(target=httpd.serve_forever,daemon=True).start()
    async with async_playwright() as pw:
        browser=await pw.chromium.launch(headless=True,args=FLAGS)
        page=await browser.new_page(viewport={"width":160,"height":90})
        page.on("pageerror", lambda e: print("[PAGE-ERR]", str(e)[:300], flush=True))
        page.on("console", lambda m: print("[CON]", m.type, m.text[:200], flush=True) if m.type in ("error","warning") or "[spiderman]" in m.text or "HOOK" in m.text else None)
        await page.add_init_script(HOOKS)
        await page.add_init_script("window.addEventListener('error',e=>console.log('HOOKERR '+(e.message||'?')+' @'+e.filename+':'+e.lineno));window.addEventListener('unhandledrejection',e=>console.log('HOOKREJ '+String(e.reason).slice(0,250)))")
        await page.goto("http://127.0.0.1:8299/index.html",wait_until="load",timeout=120000)
        for _ in range(60):
            try:
                ok=await asyncio.wait_for(page.evaluate("()=>typeof globalThis.__SPD==='function'"),8)
            except Exception: ok=None
            if ok: break
            await asyncio.sleep(1)
        print("[t0] booting, __SPD ready:",ok,flush=True)
        await page.keyboard.press("KeyG"); await page.wait_for_timeout(1200)
        for _ in range(27): await page.keyboard.press("ArrowRight"); await page.wait_for_timeout(40)
        await page.wait_for_timeout(1200)
        await page.keyboard.press("Enter"); await page.wait_for_timeout(1500)
        print("[t1] suit confirmed",flush=True)
        import os
        if os.environ.get("SKIPY"):
            print("[t2] skipping Y",flush=True)
        else:
            await page.keyboard.press("KeyY"); await page.wait_for_timeout(5000)
            print("[t2] suit-up, gltf parsed",flush=True)
        await page.keyboard.press("Enter")
        print("[t3] play pressed",flush=True)
        for i in range(20):
            await asyncio.sleep(4)
            try:
                r=await asyncio.wait_for(page.evaluate("()=>({f:window.__frames||0,s:globalThis.__SPD?globalThis.__SPD():null,h:performance.memory?{used:(performance.memory.usedJSHeapSize/1048576)|0,limit:(performance.memory.jsHeapSizeLimit/1048576)|0}:null})"),5)
                print(f"[t+{i*4}s] frames={r['f']} jsMode={(r['s'] or {}).get('jsMode')} myaw={(r['s'] or {}).get('myaw')} heap={r.get('h')}",flush=True)
            except Exception as e:
                print(f"[t+{i*4}s] EVAL FAIL {str(e)[:80]}",flush=True); break
        try: await browser.close()
        except Exception: pass
asyncio.run(main())
