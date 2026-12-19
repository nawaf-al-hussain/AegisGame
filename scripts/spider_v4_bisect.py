#!/usr/bin/env python3
"""Bisect the v4 crash: build variants from the v3 base in-memory, serve each,
boot to play, and poll which variant survives (rAF frames + __SPD.myaw)."""
import argparse, asyncio, hashlib, json, pathlib, threading, time
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.async_api import async_playwright

ROOT = pathlib.Path("/home/z/my-project/AegisGame")
BASE = (ROOT / "mod-spiderman/public/index.html.bak-v3").read_bytes()
MOD4 = (ROOT / "scripts/spider_module_v4.js").read_text().encode()
MOD3 = (ROOT / "scripts/spider_module_v2.js").read_text().encode()
CTL4 = (ROOT / "scripts/spider_controller_v4.js").read_text().encode()
CTL3 = (ROOT / "scripts/spider_controller_v2.js").read_text().encode()

SI_HEAD = b"function SI(NA){if(__spActive()&&!ZA.dead){__spStep(NA);return}if(ZA.dead){"
V3 = b"/*SPIDER_SYSTEM_V3*/"
Y3_START = b"function y3({rig:g}){"
Y3_END = b"var iu={pulse:"

CAM = [
 (b"YQ=Og(YQ,.79*(1-zQ)*(1-d)+.168*lB-.73*EQ-.24*f.slip*(1-Y)+Y*.13-.74*O-.34*JB+.68*QB,6,NA)",
  b"YQ=Og(YQ,__spActive()?__spCamSide():.79*(1-zQ)*(1-d)+.168*lB-.73*EQ-.24*f.slip*(1-Y)+Y*.13-.74*O-.34*JB+.68*QB,6,NA)"),
 (b"let DE=.113*d*(1-Math.max(Y,_))*(1-XA.smoothstep(wQ.spawnZ-T.z,1,14)),OE=WB.clone().multiplyScalar(-kB-.46*aC+.45*IA*(1-d)).addScaledVector(dB,YQ).addScaledVector(jE,.48+O*.16+DE*kB)",
  b"let DE=.113*d*(1-Math.max(Y,_))*(1-XA.smoothstep(wQ.spawnZ-T.z,1,14)),OE=__spActive()?WB.clone().multiplyScalar(-kB-.42).addScaledVector(dB,YQ):WB.clone().multiplyScalar(-kB-.46*aC+.45*IA*(1-d)).addScaledVector(dB,YQ).addScaledVector(jE,.48+O*.16+DE*kB)"),
 (b'Q.rotation.set(BA-DE-.0405*EC+sA*Math.sin($*83)*.047,V,S*(.13+f.drift*.27)-.26*f.slip*(1-Y)+.062*Math.sin(f.roll)+sA*Math.cos($*95)*.045,"YXZ")',
  b'Q.rotation.set(__spActive()?__spCamPitch()+sA*Math.sin($*83)*.047:BA-DE-.0405*EC+sA*Math.sin($*83)*.047,__spActive()?__spCamYaw()+sA*Math.cos($*95)*.045:V,S*(.13+f.drift*.27)-.26*f.slip*(1-Y)+.062*Math.sin(f.roll)+sA*Math.cos($*95)*.045,"YXZ")'),
 (b"let sQ=BQ>0&&!j&&!X&&!p&&!bI(TA.action);",
  b"let sQ=BQ>0&&!j&&!X&&!p&&!__spActive()&&!bI(TA.action);"),
 (b'let TD=VB.name==="Vertical loop"?Math.sin(VB.phase*Math.PI)**2:0;',
  b'let TD=!__spActive()&&VB.name==="Vertical loop"?Math.sin(VB.phase*Math.PI)**2:0;'),
 (b"BA=QD(BA-TA*QB,-1.43,1.43)}",
  b"BA=QD(BA-TA*QB,-1.43,1.43),__spLookMark&&__spLookMark()}"),
 (b'addEventListener("keyup",NA=>{XI.down(NA.code)||HA?.down(NA.code)||(U.delete(NA.code),NA.code==="Digit6"&&pB.release())})',
  b'addEventListener("keyup",NA=>{XI.down(NA.code)||HA?.down(NA.code)||(U.delete(NA.code),NA.code==="Digit6"&&pB.release()),__spActive()&&__spKeyUp(NA.code)})'),
]


def build(module4, controller4, camhooks):
    h = BASE
    i = h.find(Y3_START); j = h.find(Y3_END)
    h = h[:i] + (MOD4 if module4 is True else (STUB_MOD if module4 == b"STUB" else MOD3)) + h[j:]
    i = h.find(V3); j = h.find(SI_HEAD) + len(SI_HEAD)
    h = h[:i] + (b"/*SPBISECT*/" + (CTL4 if controller4 else CTL3) + b"\n" + SI_HEAD) + h[j:]
    if camhooks:
        for a, b in CAM:
            assert h.count(a) == 1, a[:60]
            h = h.replace(a, b, 1)
    return h



STUB_MOD = b"""function y3({rig:g}){
let A=new _B;A.name=\"SpiderMan\",A.visible=!1,g.root.add(A);
let B={ready:!1,failed:!1,want:!1,loading:!1,cutscene:!1,mixer:null,actions:new Map,current:null,base:\"idle\",model:null,hands:[null,null],hide:[],shots:[],splats:[],ov:null,ovT:0,ovTs:1};
function P(){if(!B.ready||B.failed)return;let h=B.want&&!B.cutscene;for(let R of B.hide)R.visible=!h;A.visible=h}
function w(){let box=new wB(new _g(.5,1.84,.34),new SB({color:15158332}));
 box.position.y=.92,A.add(box),B.ready=!0;
 g.root.traverse(Z=>{if(!(!Z.isMesh||Z.material?.isShaderMaterial)){for(let m=Z.parent;m;m=m.parent)if(m===A)return;B.hide.push(Z)}}),P()}
function I(){return null}
function M(h){return null}
let z=0,qc=0;
function q(){g.root.traverse(h=>{if(!(!h.isMesh||h.material?.isShaderMaterial||h.userData.__spHidden)){for(let R=h.parent;R;R=R.parent)if(R===A)return;h.userData.__spHidden=!0,h.visible=!1,B.hide.push(h)}})}
function l(h,R=0){
 if(!B.ready)w();
 if(!B.want)return;
 let N=h!=null&&h.assembly!=null&&h.assembly>=0;
 if(N!==B.cutscene&&(B.cutscene=N,P()),!B.cutscene&&(z=z+1&15)===0&&q(),B.cutscene||h&&h.statue)return;
 {let _w=h&&h.web||null,_y=_w&&_w.yaw!=null?_w.yaw:h&&h.yaw,_m=_w&&_w.myaw!=null?_w.myaw:h&&h.myaw;
  if(_y!=null&&_m!=null){let U=_m-_y;A.rotation.y=Math.atan2(Math.sin(U),Math.cos(U))}}
 let U=h&&h.web||null;
 if(U&&U.shotEvt&&U.shotEvt.length)qc+=U.shotEvt.length;
 return}
function L(h){if(B.want=!!h,P(),!B.ready)w();P()}
return typeof globalThis<\"u\"&&(globalThis.__spidey={dump(){let h=globalThis.__SPD?globalThis.__SPD():null;
  return{ready:B.ready,failed:B.failed,cutscene:B.cutscene,want:B.want,clip:null,clipTime:0,base:B.base,ov:B.ov,ovT:+B.ovT.toFixed(2),rotY:+(A.rotation.y.toFixed(3)),shots:qc,
   mode:h?h.mode:\"-\",spider:h,swing:h?{on:h.swing,rope:+h.rope.toFixed(1)}:null,zip:h?h.zip:null,wall:h?h.wall:null}},setClip(h){}}),{set:L,update:l,webShot(){},captureRest(){},get ready(){return B.ready}}}
"""

VARIANTS = {
    "A_mod4_ctl3": (True, False, False),
    "B_mod3_ctl4": (False, True, False),
    "C_mod4_ctl4": (True, True, False),
    "D_full_v4": (True, True, True),
    "F_stub_mod4_ctl4": (b"STUB", True, True),
    "E_pure_v3": (False, False, False),
}

FLAGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
         "--disable-frame-rate-limit",
         "--disable-frame-rate-limit", "--process-per-site", "--js-flags=--max-old-space-size=1024"]
HOOKS = """
try { localStorage.setItem("aegis.settings.32",
  JSON.stringify({video:{preset:"low",resolution:50,shadows:0,adaptive:false}})); } catch(e) {}

window.addEventListener('error',e=>{try{console.log('HOOKERR '+(e.message||'?')+' @'+(e.filename||'?')+':'+e.lineno+':'+e.colno)}catch(_){}});
window.addEventListener('unhandledrejection',e=>{try{console.log('HOOKREJ '+String(e.reason).slice(0,300))}catch(_){}});
window.addEventListener('console-error-probe',()=>{});

window.__frames=0;
window.requestAnimationFrame = (function(orig){
  return function(cb){ return orig(function(t){
    window.__frames++;
    setTimeout(function(){ cb(t); }, 450); }); };
})(window.requestAnimationFrame.bind(window));
"""

TS0 = time.time()
def ts(): return f"[{time.strftime('%H:%M:%S')} +{time.time()-TS0:.0f}s]"


async def run_variant(pw, name, html, port):
    out = ROOT / "report/_bisect"
    out.mkdir(exist_ok=True)
    (out / "index.html").write_bytes(html)
    link = out / "spiderman"
    if not link.exists():
        link.symlink_to("../../mod-spiderman/public/spiderman", target_is_directory=True)
    handler = lambda *a, **kw: SimpleHTTPRequestHandler(*a, directory=str(out), **kw)
    httpd = ThreadingHTTPServer(("127.0.0.1", port), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    browser = await pw.chromium.launch(headless=True, args=FLAGS)
    page = await browser.new_page(viewport={"width": 160, "height": 90})
    await page.add_init_script(HOOKS)
    perr = []
    page.on("pageerror", lambda e: perr.append(str(e)[:200]))
    dead = {"f": False}
    def on_close(*a): dead["f"] = True
    page.on("crash", on_close)
    browser.on("disconnected", on_close)
    result = {"name": name, "crashed_at": None, "myaw_at": None, "perr": perr[:4]}
    try:
        await page.goto(f"http://127.0.0.1:{port}/index.html", wait_until="load", timeout=120000)
        await page.wait_for_timeout(5000)
        await page.keyboard.press("KeyG"); await page.wait_for_timeout(1200)
        for _ in range(27):
            await page.keyboard.press("ArrowRight"); await page.wait_for_timeout(40)
        await page.wait_for_timeout(1200)
        await page.keyboard.press("Enter"); await page.wait_for_timeout(1500)
        await page.keyboard.press("KeyY"); await page.wait_for_timeout(5000)
        await page.keyboard.press("Enter")
        for i in range(30):
            await asyncio.sleep(4)
            if dead["f"]:
                result["crashed_at"] = i * 4
                break
            try:
                r = await asyncio.wait_for(page.evaluate(
                    "() => ({f: window.__frames, s: globalThis.__SPD ? globalThis.__SPD() : null})"), 6)
                spd = r["s"] or {}
                if spd.get("myaw") is not None and result["myaw_at"] is None:
                    result["myaw_at"] = i * 4
                if i % 4 == 0:
                    print(ts(), f"{name}: i={i} frames={r['f']} myaw={spd.get('myaw')} jsMode={spd.get('jsMode')}", flush=True)
            except Exception as e:
                result["crashed_at"] = i * 4
                result["eval_err"] = str(e)[:120]
                print(ts(), f"{name}: EVAL FAIL at i={i}: {str(e)[:100]}", flush=True)
                break
    except Exception as e:
        result["boot_err"] = str(e)[:150]
        print(ts(), f"{name}: BOOT FAIL {str(e)[:120]}", flush=True)
    try:
        await asyncio.wait_for(browser.close(), timeout=10)
    except Exception:
        pass
    return result


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variants", default="A_mod4_ctl3,B_mod3_ctl4,C_mod4_ctl4,D_full_v4")
    ap.add_argument("--port", type=int, default=8280)
    ap.add_argument("--window", type=int, default=100)
    args = ap.parse_args()
    async with async_playwright() as pw:
        results = []
        port = args.port
        for name in args.variants.split(","):
            html = build(*VARIANTS[name])
            print(ts(), f"=== variant {name} ({len(html)} bytes) ===", flush=True)
            r = await run_variant(pw, name, html, port)
            print(ts(), f"{name} RESULT: {json.dumps(r)}", flush=True)
            results.append(r)
            port += 1
        (ROOT / "report/sp4-bisect.json").write_text(json.dumps(results, indent=1))

asyncio.run(main())
