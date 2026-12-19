#!/usr/bin/env python3
"""AEGIS boot-death probe: find why launch() never starts the render loop on
the local rehost (black canvas, zero errors, zero compositor damage).

Hooks injected BEFORE page scripts:
  - Worker lifecycle logging (created / error / messageerror / first message)
  - unhandledrejection -> console.error (a rejected boot promise is otherwise
    INVISIBLE: it is not a pageerror and not a console error)
  - window.onerror

Every playwright call is guarded with task+asyncio.wait (never cancel).
Usage: python3 scripts/aegis_bootprobe.py [--only rehost|original]
"""
import argparse
import asyncio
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
HOOKS = """
window.__frames=0;
window.requestAnimationFrame = (function(orig){
  return function(cb){ return orig(function(t){
    window.__frames++;
    setTimeout(function(){ cb(t); }, 450); }); };
})(window.requestAnimationFrame.bind(window));
window.__workers=[];
const __OrigWorker = window.Worker;
window.Worker = function(u, o){
  const w = new __OrigWorker(u, o);
  const rec = {url: String(u).slice(0, 60), msgs: 0, err: null, msgerr: null, closed: false};
  window.__workers.push(rec);
  console.info('[hook] worker created len=' + (String(u).length));
  w.addEventListener('message', () => { rec.msgs++; });
  w.addEventListener('error', (e) => { rec.err = String(e.message || e.filename || 'error');
    console.error('[hook] worker error: ' + rec.err); });
  w.addEventListener('messageerror', () => { rec.msgerr = 'messageerror';
    console.error('[hook] worker messageerror'); });
  return w;
};
addEventListener('unhandledrejection', (e) => {
  const r = e.reason;
  console.error('[hook] UNHANDLED REJECTION: ' + (r && (r.stack || r.message || String(r))));
});
window.onerror = (m, s, l, c, e) => {
  console.error('[hook] window.onerror: ' + m + ' @' + (s||'') + ':' + l);
};
"""

STATE_JS = """() => {
  const c = document.getElementById('game');
  let gl = null;
  try { gl = c && (c.getContext('webgl2') || c.getContext('webgl')); } catch (e) {}
  return {
    readyState: document.readyState,
    frames: window.__frames,
    canvas: !!c,
    gl: !!gl,
    workers: (window.__workers || []).map(w => ({...w})),
  };
}"""


async def guarded(coro, timeout_s):
    task = asyncio.ensure_future(coro)
    done, _ = await asyncio.wait({task}, timeout=timeout_s)
    if done:
        return ("ok", task.result())
    return ("timeout", None)


async def probe(pw, url, label, out, settle=60.0):
    browser = await pw.chromium.launch(headless=True, args=FLAGS)
    page = await browser.new_page(viewport={"width": 1280, "height": 720})
    await page.add_init_script(HOOKS)
    msgs, perr = [], []
    page.on("console", lambda m: msgs.append({"t": m.type, "text": m.text[:400]}))
    page.on("pageerror", lambda e: perr.append(str(e)[:400]))

    st, _ = await guarded(page.goto(url, wait_until="load", timeout=120000), 130)
    print(f"  [{label}] goto: {st}", flush=True)

    samples = []
    t_prev = 0
    for t in (5, 15, 30, 60):
        wait = max(0.5, t - t_prev) if samples else t
        t_prev = t
        s, _ = await guarded(page.wait_for_timeout(int(wait * 1000)), wait + 10)
        st2, state = await guarded(page.evaluate(STATE_JS), 20)
        if st2 == "ok":
            samples.append({"t": t, **state})
            print(f"  [{label}] t={t}s frames={state['frames']} gl={state['gl']} "
                  f"ready={state['readyState']} workers={json.dumps(state['workers'])[:220]}",
                  flush=True)
        else:
            samples.append({"t": t, "evaluate": st2})
            print(f"  [{label}] t={t}s evaluate: {st2} (main thread likely blocked)", flush=True)

    # any hook console lines?
    hook_lines = [m for m in msgs if m["text"].startswith("[hook]")]
    try:
        await asyncio.wait_for(browser.close(), timeout=15)
    except Exception:
        pass
    report = {"label": label, "url": url, "samples": samples,
              "hook_console": hook_lines[:50], "pageerrors": perr[:20],
              "other_console": [m for m in msgs if not m["text"].startswith("[hook]")][:40]}
    (out / f"bootprobe-{label}.json").write_text(json.dumps(report, indent=2))
    print(f"  [{label}] hook console: {json.dumps(hook_lines[:12], indent=1)[:1200]}", flush=True)
    print(f"  [{label}] pageerrors: {perr[:3]}", flush=True)
    return report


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
    ap.add_argument("--port", type=int, default=8235)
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
