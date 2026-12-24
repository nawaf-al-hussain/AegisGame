#!/usr/bin/env python3
"""Build _feeldebug-v66/index.html: the v6.6 bundle + SPDBG probe points
(cast gate, clearance probe, attach, mouse path, watchdog). Diagnostic copy
only - the byte-locked public/index.html is never modified."""
import pathlib, sys

ROOT = pathlib.Path("/home/z/my-project/AegisGame")
src = (ROOT / "mod-spiderman/public/index.html").read_text()

def one(needle, name):
    c = src.count(needle)
    if c != 1:
        sys.exit(f"FATAL [{name}]: count={c}")
    return c

patches = [
    # SPDBG helper right after the controller marker
    ("/*SPIDER_SYSTEM_V6*/",
     '/*SPIDER_SYSTEM_V6*/\nfunction SPDBG(s){try{console.log("SPDBG "+s)}catch(e){}}',
     "spdbg helper"),
    # mouse entry
    ("function __spMouse(QA,TA){\n if(QA===0){",
     'function __spMouse(QA,TA){SPDBG("mouse btn="+QA+" down="+TA+" active="+__spActive()+" play="+J+" riding="+!!o.riding);\n if(QA===0){',
     "mouse probe"),
    # listener entry
    ('Qe.addEventListener("mousedown",NA=>{',
     'Qe.addEventListener("mousedown",NA=>{SPDBG("listener mdown play="+J+" dead="+ZA.dead+" riding="+!!o.riding+" active="+__spActive()+" trusted="+NA.isTrusted);',
     "listener probe"),
    # gate entry + probe result
    ("  maxRope=pr?pr.distance-.4-T2.swing.clearPad:rope0,refuse=!1;",
     '  maxRope=pr?pr.distance-.4-T2.swing.clearPad:rope0,refuse=!1;\n  SPDBG("probe d="+(pr?+pr.distance.toFixed(1):"miss")+" surfH="+(+surfH.toFixed(1))+" maxRope="+(+maxRope.toFixed(1))+" refuse="+refuse+" rope0="+(+rope0.toFixed(1)));',
     "probe result"),
    # attach
    ("  else{\n  TA.webCastT=.06,TA.wall.on&&__spWallOff();",
     '  else{\n  SPDBG("attach rope0="+(+rope0.toFixed(1))+" ropeTo="+(maxRope<rope0?+maxRope.toFixed(1):0)+" reel="+!!(maxRope<rope0));\n  TA.webCastT=.06,TA.wall.on&&__spWallOff();',
     "attach probe"),
    # watchdog fire
    ("TA.sw.stuckT>T2.swing.watchdog&&(__spOv(\"swFail\",.5,1),__spDetach(!1),TA.sw.cool=.6)",
     'TA.sw.stuckT>T2.swing.watchdog&&(SPDBG("watchdog fire"),__spOv("swFail",.5,1),__spDetach(!1),TA.sw.cool=.6)',
     "watchdog probe"),
]
for needle, repl, name in patches:
    one(needle, name)
    src = src.replace(needle, repl)

out = ROOT / "_feeldebug-v66"
out.mkdir(exist_ok=True)
(out / "index.html").write_text(src)
(out / "spiderman").mkdir(exist_ok=True)
import shutil
for f in ("spiderman-animations.gltf", "spiderman-animations.bin"):
    p = ROOT / "mod-spiderman/public/spiderman" / f
    d = out / "spiderman" / f
    if not d.exists():
        shutil.copy(p, d)
print(f"ok: {out}/index.html {len(src)} bytes")
