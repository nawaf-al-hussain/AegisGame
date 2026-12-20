#!/usr/bin/env python3
"""Build Spider-System v6.1 on top of v6 - the "close the gaps" pass.

User directive: wire the remaining combat extras + movement variants, fix
existing-system gaps, keep the TASM2 virtual-sky anchor (no building attach),
landing = normal + crouch roll types.

v6.1 wiring:
 - skill attacks on X/U/J/K/L/T (were swallowed, dead keys):
   KeyX Heavy  : heavy_attack a3toh1 -> h1toh2 -> special heavy d7 (1 pulse 88)
   KeyU Range  : skill e5 -> e6 / alt e7, pulse at 11 m (46)
   KeyJ Float  : launchers_start -> launchers -> skill f6, upward pulse (38)
   KeyK Rush   : skill d4 -> d5 -> d5_2/d5_3 alt, 2 pulses 34 + dash
   KeyL Twist  : web_twist a3tot1, web pulse (52)
   KeyT Clap   : crouch webclap a4toa5 -> a5toa6, pulse (58)
 - combo extras: punchA1 entry alt, entKick entry alt, spFist2 hit-4 alt,
   kickA2t3 hit-5, blow hit-6, kickA3t4 hit-7
 - landing severity tiers (was roll/landS only):
   roll | jumpHiEnd (high jump) | diveStraight (slow dive) | landB (hard)
   | jumpEnd/jumpIdleEnd (soft jump) | landS
 - standing high jump: jump_from_idle_high family (k.y 15.1 vs 13.4)
 - swing idle transitions: swIdleDown (slow S), swMoveDown2Idle / swHeadFix
   (recover), swMoveUpToDown (rise->fall), swUp2 alt, swIdleJump (slow quit)
 - wall: climb cycle (climb1/2/3/3b) on upward crawl, walk->run (wWalk2Run,
   vertical walls become runnable), run->walk (wRun2Walk, stays attached)
 - quit variants: ovOutP1-4 (rising), ovOutDive (fast-fall E), ovOutBack (S),
   ovAirDive (Space+S dive out), swIdleJump (slow Space out)
 - misc: shootEnd tail, gRun2I combat-idle exit, wPullOK, zip rotate tricks,
   3-cycle idle fidgets (sign), hopL, rush alt stages (skill2c)

The TASM2 fact fix stays untouched: swing cast = VIRTUAL SKY ANCHOR, never
a building (v6 controller lines, kept verbatim).
"""
import hashlib, pathlib, subprocess, sys

ROOT = pathlib.Path("/home/z/my-project/AegisGame")
MOD = ROOT / "mod-spiderman/public/index.html"
M6 = ROOT / "scripts/spider_module_v6.js"
C6 = ROOT / "scripts/spider_controller_v6.js"

html = MOD.read_bytes()
print(f"input: {len(html)} bytes  sha256 {hashlib.sha256(html).hexdigest()[:16]}")

V6 = b"/*SPIDER_SYSTEM_V6*/"
SI_HEAD = b"function SI(NA){if(__spActive()&&!ZA.dead){__spStep(NA);return}if(ZA.dead){"
Y3_START = b"function y3({rig:g}){"
Y3_END = b"var iu={pulse:"

if V6 not in html:
    sys.exit("FATAL: v6 marker missing - run build_spider_v6.py first")

def patches(src, table, name):
    for n, (old, new, want) in enumerate(table):
        c = src.count(old)
        if c != want:
            print(f"PATCH FAIL [{name} #{n}]: expected {want} occurrence(s), found {c}\n  old: {old[:110]!r}")
            sys.exit(1)
        src = src.replace(old, new)
    return src

# =========================== MODULE v6.1 ====================================
M = M6.read_text()

MODULE_PATCHES = [
# M1: skill-attack family in animMachine (after the ultimate line)
(' if(U.ultT>0)return U.ultAlt?(U.ultT>3.35?"ultPre":U.ultT>2.55?"ult":U.ultT>1.9?"z1":U.ultT>1.3?"z1t2":U.ultT>.7?"z2":"z3"):U.ultT>3.35?"ultPre":"ult";',
''' if(U.ultT>0)return U.ultAlt?(U.ultT>3.35?"ultPre":U.ultT>2.55?"ult":U.ultT>1.9?"z1":U.ultT>1.3?"z1t2":U.ultT>.7?"z2":"z3"):U.ultT>3.35?"ultPre":"ult";
 if(U.skillT>0){let s=U.skillT;return U.skillKind==="Heavy"?(s>1.05?"heavyA3t1":s>.62?"heavy1t2":"heavy"):U.skillKind==="Range"?(s>.8?"skillR":U.skillAlt?"range3":"skillR2"):U.skillKind==="Float"?(s>1.0?"launcherS":s>.4?"launcher":"skillF"):U.skillKind==="Rush"?(s>1.05?"skill1":s>.45?"skill2":U.skillAlt?"skill2c":"skill2b"):U.skillKind==="Twist"?"webTwist":U.skillKind==="Clap"?(s>.95?"clap1":"clap2"):"skillH"}''', 1),
# M2: S while hanging slow = swIdleDown (TASM2 lowers on the web)
('  if(U.swDown)return"swMoveDown";',
 '  if(U.swDown)return U.speed<7?"swIdleDown":"swMoveDown";', 1),
# M3: S-release recovery + rise->fall transition
('  if(U.swVert)return U.swVertAlt?"swVert2":"swVert1";',
'''  if(U.swVert)return U.swVertAlt?"swVert2":"swVert1";
  if(U.swRecT>0)return U.speed<7?"swMoveDown2Idle":"swHeadFix";
  if(U.vy<-9&&(U.vyPrev||0)>2.5)return"swMoveUpToDown";''', 1),
# M4: rising swing alternates swUp / swUp2 per cast
('  return J>2.6?"swUp":J<-9?"swDown":U.speed>27?"swHead":"swLoop"}',
 '  return J>2.6?(U.swVertAlt?"swUp2":"swUp"):J<-9?"swDown":U.speed>27?"swHead":"swLoop"}', 1),
# M5: web-shot tail plays far_attack_to_idle
(' if(U.shootT>0)return"shoot";',
 ' if(U.shootT>0)return U.shootT<.13?"shootEnd":"shoot";', 1),
# M6: landing severity tiers
(' if(U.landT>0)return U.landRoll?"roll":"landS";',
 ' if(U.landT>0){if(U.landRoll)return"roll";if(U.highJump)return"jumpHiEnd";if(U.landDive)return"diveStraight";if(U.landVy<-17)return"landB";if(U.landVy<=-8.2&&U.speedPrev<9)return U.speedPrev<3?"jumpIdleEnd":"jumpEnd";return"landS"}', 1),
# M7: standing high-jump takeoff anims
(' if(U.jumpT<.34)return U.speedPrev>13?"jumpDeep":U.speedPrev>7?"jump":"jumpIdle";',
 ' if(U.jumpT<.34)return U.highJump?(U.jumpT<.16?"jumpHighStart":"jumpHigh"):U.speedPrev>13?"jumpDeep":U.speedPrev>7?"jump":"jumpIdle";', 1),
# M8: wall climb cycle
(''' if(wl&&wl.on){
  if(wl.charge>.04)return"catReady";
  if(wl.mode==="run")return"wallRun";
  return wl.mvT>0?"wallWalk":"wallIdle"}''',
''' if(wl&&wl.on){
  if(wl.charge>.04)return"catReady";
  if(wl.mode==="run")return"wallRun";
  if(wl.climbT>0)return"climb"+(wl.climbN||1);
  return wl.mvT>0?"wallWalk":"wallIdle"}''', 1),
# M9: combat-idle exit uses ground_fight_run_to_idle
(' if(U.comboT<1.4&&U.attackT<=0)return U.moveT<.12&&U.speed>6.5?"gRun":"gFIdle";',
 ' if(U.comboT<1.4&&U.attackT<=0)return U.moveT<.12&&U.speed>6.5?"gRun":U.comboT>1.05&&U.speed<3.5?"gRun2I":"gFIdle";', 1),
# M10b: high-jump rise plays the idle-high family in the air
('  if(U.airT>.45&&(U.vy||0)>3)return U.speed>9?"jumpRise":"jumpIdleRise";',
 '  if(U.highJump&&(U.vy||0)>1)return U.airT<.16?"jumpHighStart":"jumpHigh";\n  if(U.airT>.45&&(U.vy||0)>3)return U.speed>9?"jumpRise":"jumpIdleRise";', 1),
# M10: crossfades for every new v6.1 state
('wRoofDnRun:.12,idle2Wall:.14,wPull:.08,wPullLoop:.1,wPullOK:.08,wPullFail:.1};',
'''wRoofDnRun:.12,idle2Wall:.14,wPull:.08,wPullLoop:.1,wPullOK:.08,wPullFail:.1,
 skill1:.07,skill2:.06,skill2b:.06,skill2c:.06,skill2d:.06,skillR:.07,skillR2:.07,skillF:.08,skillH:.08,
 heavy:.08,heavyA3t1:.08,heavy1t2:.08,blow:.08,range3:.08,webTwist:.08,launcher:.08,launcherS:.09,
 punchA1:.07,punchA1t2:.08,kickA2t3:.08,kickA3t4:.08,holdB:.12,
 shootEnd:.09,jumpHighStart:.08,jumpEnd:.1,jumpIdleEnd:.1,
 climb1:.1,climb2:.1,climb3:.1,climb3b:.1,wWalk2Run:.12,wRun2Walk:.12,
 swUp2:.14,swHeadFix:.14,swIdleJump:.12,swIdleDown:.14,swMoveUpToDown:.12,swMoveDown2Idle:.16,
 hopL:.08,zipStep:.1,zipHand:.1,ovAirDive:.08,ovOutP1:.09,ovOutP2:.09,ovOutP3:.09,ovOutP4:.09,ovOutDive:.09,ovOutBack:.09,
 sign:.14};''', 1),
]

# ========================== CONTROLLER v6.1 =================================
C = C6.read_text()

CONTROLLER_PATCHES = [
# C0: header
('/* ===== SPIDER-SYSTEM v6 :: TASM2-exact swing core + virtual-sky anchor + full clip wiring =====',
'''/* ===== SPIDER-SYSTEM v6.1 :: skill attacks, landing tiers, wall transitions ====
   v6.1 gap pass: skills on X/U/J/K/L/T (heavy d7 chain, range e5/e6+e7, float
   launcherS->launcher->f6, rush d4->d5 x2 + dash, web twist, web clap), punch/
   kick/blow combo extras, landing severity (jumpEnd/jumpIdleEnd/landS/landB/
   diveStraight/roll/jumpHiEnd), standing high jump (jump_from_idle_high),
   swing idle transitions (swIdleDown/swMoveDown2Idle/swHeadFix/swUp2/
   swMoveUpToDown/swIdleJump), wall climb cycle + walk<->run, quit variants
   (ovOutP1-4/ovOutDive/ovOutBack/ovAirDive), shootEnd, gRun2I, wPullOK,
   zip rotate tricks, 3-cycle idle fidgets (sign), hopL, entKick, spFist2 =====''', 1),
# C1: state fields
('catAirQ:0,landT:0,landRoll:!1,swVert:!1,swVertAlt:!1,',
 'catAirQ:0,landT:0,landRoll:!1,landDive:!1,swVert:!1,swVertAlt:!1,skillT:0,skillKind:"",skillHits:[],skillCool:0,skillAlt:!1,highJump:!1,swRecT:0,fxN:0,', 1),
# C2: wall climb fields
('mantleT:0,top:new gE}};',
 'mantleT:0,climbT:0,climbN:0,top:new gE}};', 1),
# C3: skill keys (were swallowed dead)
(' if(TA==="Digit5"||TA==="Digit6"||TA==="KeyX"||TA==="KeyU"||TA==="KeyJ"||TA==="KeyK"||TA==="KeyL"||TA==="KeyT"||TA==="Tab")return !0;',
''' if(TA==="KeyX"||TA==="KeyU"||TA==="KeyJ"||TA==="KeyK"||TA==="KeyL"||TA==="KeyT"){__spSkill(TA);return !0}
 if(TA==="Digit5"||TA==="Digit6"||TA==="Tab")return !0;''', 1),
# C4: __spSkill definition (before __spKey)
('function __spKey(QA,TA){',
'''function __spSkill(QA){let TA=SP;
 if(!b||TA.skillT>0||TA.attackT>0||TA.finT>0||TA.ultT>0||TA.ctrT>0||TA.dodgeT>0||TA.skillCool>0||TA.sw.attached||TA.zip.on||TA.wall.on)return;
 TA.skillAlt=!TA.skillAlt,
 TA.skillKind=QA==="KeyX"?"Heavy":QA==="KeyU"?"Range":QA==="KeyJ"?"Float":QA==="KeyK"?"Rush":QA==="KeyL"?"Twist":"Clap",
 TA.skillT=TA.skillKind==="Heavy"?1.62:TA.skillKind==="Range"?1.5:TA.skillKind==="Float"?1.35:TA.skillKind==="Rush"?1.9:TA.skillKind==="Twist"?1.55:1.9,
 TA.skillHits=TA.skillKind==="Heavy"?[.62]:TA.skillKind==="Range"?[.72]:TA.skillKind==="Float"?[.68]:TA.skillKind==="Rush"?[1.05,.45]:TA.skillKind==="Twist"?[.78]:[.95],
 TA.skillCool=TA.skillT+2.2,TA.attackT=TA.skillT,TA.moveT=0,TA.combo=0,TA.comboT=0,
 gQ("Skill   /   "+TA.skillKind,.7),e.click()}
function __spKey(QA,TA){''', 1),
# C5: Space while attached: S = dive out (ovAirDive), slow = swIdleJump
('  if(JB.sw.attached){__spDetach(!0),k.length()>16&&__spOv("ovAirJump",.5);return !0}',
 '  if(JB.sw.attached){H("KeyS")?(__spDetach(!1),__spOv("ovAirDive",.5,1),k.y=Math.min(k.y,-6)):(__spDetach(!0),k.length()>16?__spOv("ovAirJump",.5):k.length()<7&&__spOv("swIdleJump",.6,1.1));return !0}', 1),
# C6: E quit while fast-falling = ovOutDive
('   __spOv(zQ>0?"ovQuitFR":zQ<0?"ovQuitFL":"ovQuit",zQ?.55:.4)}',
 '   __spOv(zQ>0?"ovQuitFR":zQ<0?"ovQuitFL":k.y<-3?"ovOutDive":"ovQuit",zQ?.55:.4)}', 1),
# C7: release overlay: S-back -> ovOutBack, rising -> parachute band
('function __spOutOv(){let QA=k.length();return QA<18?"ovOut1":QA<26?"ovOut2":QA<34?"ovOut3":Math.random()<.5?"swHead2Out":"ovOut4"}',
 'function __spOutOv(){let QA=k.length();return +H("KeyS")&&!+H("KeyW")&&QA>4?"ovOutBack":k.y>7?(QA<22?"ovOutP1":QA<30?"ovOutP2":QA<38?"ovOutP3":"ovOutP4"):QA<18?"ovOut1":QA<26?"ovOut2":QA<34?"ovOut3":Math.random()<.5?"swHead2Out":"ovOut4"}', 1),
# C8: combo entry/hit extras (punchA1, entKick, spFist2, kickA2t3, blow, kickA3t4)
('''   else{JB.combo===1&&Math.hypot(k.x,k.z)>7&&__spOv((+H("KeyD")-H("KeyA"))>0?"sw2AtkR":(+H("KeyD")-H("KeyA"))<0?"sw2AtkL":"sw2AtkB",.45,1.2),
    JB.combo===1&&Math.hypot(k.x,k.z)<=3&&__spOv("entStart",.45,1.15),
    JB.combo=JB.combo>=(JB.chainB>0?5:7)?1:JB.combo+1,
    JB.combo===4&&Math.random()<.5&&__spOv(Math.random()<.5?"spFist":"spShield",.55,1.1),''',
'''   else{JB.combo===1&&Math.hypot(k.x,k.z)>7&&__spOv(Math.random()<.45?"entKick":(+H("KeyD")-H("KeyA"))>0?"sw2AtkR":(+H("KeyD")-H("KeyA"))<0?"sw2AtkL":"sw2AtkB",.45,1.2),
    JB.combo===1&&Math.hypot(k.x,k.z)<=3&&__spOv(Math.random()<.4?"punchA1":"entStart",.45,1.15),
    JB.combo=JB.combo>=(JB.chainB>0?5:7)?1:JB.combo+1,
    JB.combo===4&&Math.random()<.6&&__spOv(["spFist","spShield","spFist2"][Math.random()*3|0],.55,1.1),
    JB.combo===5&&Math.random()<.45&&__spOv("kickA2t3",.55,1.1),
    JB.combo===6&&Math.random()<.35&&__spOv("blow",.6,1.1),
    JB.combo===7&&Math.random()<.45&&__spOv("kickA3t4",.6,1.05),''', 1),
# C9: vault low obstacle left-hand support variant
('  De<.75?__spOv(br>0?"hurdleR":br<0?"hurdleL":"hop",.62,1.7):',
 '  De<.75?__spOv(br>0?"hurdleR":br<0?"hurdleL":Math.random()<.5?"hop":"hopL",.62,1.7):', 1),
# C10: timers for the skill state
('TA.finT-=QA,TA.finCool-=QA,TA.ultT-=QA,TA.ultCool-=QA,TA.dodgeT-=QA,TA.ctrT-=QA,TA.ctrCool-=QA,TA.vaultCool-=QA,',
 'TA.finT-=QA,TA.finCool-=QA,TA.ultT-=QA,TA.ultCool-=QA,TA.dodgeT-=QA,TA.ctrT-=QA,TA.ctrCool-=QA,TA.vaultCool-=QA,TA.skillT-=QA,TA.skillCool-=QA,', 1),
# C11: web-pull success tail
(' TA.catAirQ>0&&TA.catAirQ-QA<=0&&__spOv("catAir",.5,1);',
''' TA.catAirQ>0&&TA.catAirQ-QA<=0&&__spOv("catAir",.5,1);
 TA.pullT<=0&&TA.pullT>-QA&&TA.pullOK&&(TA.pullOK=!1,__spOv("wPullOK",.4,1));''', 1),
# C12: climb timer runs with the wall timers
(' if(WA.on){TA.mode="wall",WA.t+=QA,WA.mvT-=QA;',
 ' if(WA.on){TA.mode="wall",WA.t+=QA,WA.mvT-=QA,WA.climbT-=QA;', 1),
# C13: crawl -> run on vertical walls (wWalk2Run), fresh run timer
('''    if(WA.mantleT<=0){
     if(WA.mode==="run"){''',
'''    if(WA.mantleT<=0){
     fwIn>0&&WA.mode==="crawl"&&WA.n.y<.18&&WA.t>.6&&TA.spDn<=0&&(WA.mode="run",WA.t=0,WA.runDir=og(__spCy(),0).dot(WA.right)>=0?1:-1,TA.ovCool<=0&&__spOv("wWalk2Run",.5,1));
     if(WA.mode==="run"){''', 1),
# C14: upward crawl cycles the climb clips
('      T.addScaledVector(GD,De?Math.max(0,De.distance-.035):Xr*QA),WA.mvT=.14}',
 '      T.addScaledVector(GD,De?Math.max(0,De.distance-.035):Xr*QA),WA.mvT=.14,GD.y>0&&WA.climbT<=0&&(WA.climbT=.92,WA.climbN=(WA.climbN||0)%4+1)}', 1),
# C15: S in wall run slows to crawl (wRun2Walk) instead of dropping off
('''      (!Xr||WA.t>3)?(k.copy(WA.right).multiplyScalar(WA.runDir*10.5).addScaledVector(WA.n,4.5).addScaledVector(QE,7.5),
       b=!1,__spWallOff(),__spOv("wOut",.5,1)):
       fwIn<0&&(__spWallOff(),k.set(0,0,0))''',
'''      (!Xr||WA.t>3)?(k.copy(WA.right).multiplyScalar(WA.runDir*10.5).addScaledVector(WA.n,4.5).addScaledVector(QE,7.5),
       b=!1,__spWallOff(),__spOv("wOut",.5,1)):
       fwIn<0&&(WA.mode="crawl",TA.ovCool<=0&&__spOv("wRun2Walk",.5,1),k.set(0,0,0))''', 1),
# C16: standing jump = high jump (both consume sites)
('k.y=13.4,TA.jumpBuf=0,TA.jumpT=0,b=!1,TA.airT=0,sA=Math.max(sA,.012),i.scuff(T.clone(),dB)',
 'k.y=Math.hypot(k.x,k.z)<3?15.1:13.4,TA.highJump=Math.hypot(k.x,k.z)<3,TA.jumpBuf=0,TA.jumpT=0,b=!1,TA.airT=0,sA=Math.max(sA,.012),i.scuff(T.clone(),dB)', 2),
# C17: skill damage pulses (after the ultimate lock block)
('  k.x=Og(k.x,0,20,QA),k.z=Og(k.z,0,20,QA),k.y=Math.max(-8,k.y-12*QA)}',
'''  k.x=Og(k.x,0,20,QA),k.z=Og(k.z,0,20,QA),k.y=Math.max(-8,k.y-12*QA)}
 if(TA.skillT>0)for(let pi=0;pi<TA.skillHits.length;pi++){let ht=TA.skillHits[pi];
  if(ht>0){TA.skillHits[pi]=ht-QA;
   if(TA.skillHits[pi]<=0){let JB=og(__spCy(),0),zQ=new gE().copy(T).addScaledVector(JB,TA.skillKind==="Range"?11:2.2),
    DMG=TA.skillKind==="Heavy"?88:TA.skillKind==="Range"?46:TA.skillKind==="Float"?38:TA.skillKind==="Rush"?34:TA.skillKind==="Twist"?52:58;
    ZA.incidents&&ZA.incidents.area(zQ,TA.skillKind==="Range"?3.4:3.1,DMG*LA.damage,TA.skillKind==="Float"?new gE(0,1,0):JB,TA.skillKind==="Twist"?"web":"melee"),
    s.hit(zQ,JB,1.6,!0),e.combat("hit"),sA=Math.max(sA,.09),
    TA.skillKind==="Rush"&&pi===0&&(k.addScaledVector(JB,8.5),TA.moveT=0)}}}''', 1),
# C18: wall state exports the climb cycle
('mantleT:QA.wall.mantleT,',
 'mantleT:QA.wall.mantleT,climbT:+QA.wall.climbT.toFixed(2),climbN:QA.wall.climbN,', 1),
# C19: v6.1 state exports
('sealT:QA.sealT,landT:QA.landT,landRoll:QA.landRoll,pullT:QA.pullT,pullFailT:QA.pullFailT,hSpd:Math.hypot(k.x,k.z),swVert:QA.swVert,swVertAlt:QA.swVertAlt,',
 'sealT:QA.sealT,landT:QA.landT,landRoll:QA.landRoll,landDive:QA.landDive,highJump:QA.highJump,skillT:QA.skillT,skillKind:QA.skillKind,skillAlt:QA.skillAlt,swRecT:+QA.swRecT.toFixed(2),vyPrev:+QA.prevVy.toFixed(2),pullT:QA.pullT,pullFailT:QA.pullFailT,hSpd:Math.hypot(k.x,k.z),swVert:QA.swVert,swVertAlt:QA.swVertAlt,', 1),
# C20: landing bookkeeping with severity flags
(''' if(!TA.prevB&&b&&TA.prevVy<-8){
  i.scuff(T.clone(),dB),TA.prevVy<-17&&(e.impact(),sA=Math.max(sA,.085));
  TA.landT=.62,TA.landRoll=Math.hypot(k.x,k.z)>11||TA.prevVy<-26||TA.diveLand,TA.diveLand=!1;
  TA.sw.quitT>0&&(TA.sw.quitT=0)}''',
''' if(!TA.prevB&&b&&TA.prevVy<-8){
  i.scuff(T.clone(),dB),TA.prevVy<-17&&(e.impact(),sA=Math.max(sA,.085));
  {let lr=Math.hypot(k.x,k.z)>11||TA.prevVy<-26;
   TA.landT=.62,TA.landRoll=lr,TA.landDive=TA.diveLand&&!lr&&Math.hypot(k.x,k.z)<7,TA.diveLand=!1,TA.highJump=!1}
  TA.sw.quitT>0&&(TA.sw.quitT=0)}''', 1),
# C21: idle fidgets cycle 3 clips (idle2I / idleTricky / sign)
('  TA.idleFxT>7&&TA.speed<2&&(TA.fxAlt=!TA.fxAlt,__spOv(TA.fxAlt?"idleTricky":"idle2I",1.4,1),TA.idleFxT=0)}',
 '  TA.idleFxT>7&&TA.speed<2&&(TA.fxN=((TA.fxN||0)+1)%3,__spOv(TA.fxN===2?"sign":TA.fxN===1?"idleTricky":"idle2I",1.4,1),TA.idleFxT=0)}', 1),
# C22: HUD stance shows the skill
('  QA.sw.attached?"Web swing":QA.zip.on?"Web zip":QA.attackT>0?"Combo":',
 '  QA.skillT>0?"Skill   /   "+QA.skillKind:QA.sw.attached?"Web swing":QA.zip.on?"Web zip":QA.attackT>0?"Combo":', 1),
# C23: zip tricks include the rotate variants
('  TA.zip.t>.55&&TA.ovCool<=0&&Math.random()<.35&&__spOv(Math.random()<.5?"zipGyroL":"zipGyroR",.7,1.1);',
 '  TA.zip.t>.55&&TA.ovCool<=0&&Math.random()<.35&&__spOv(["zipGyroL","zipGyroR","zipRotL","zipRotR"][Math.random()*4|0],.7,1.1);', 1),
# C24: S-release edge arms the recovery timer
('  TA.swDown=H("KeyS");',
 '  {let _sd=H("KeyS");TA.swRecT-=QA,!_sd&&TA.swDown&&(TA.swRecT=.55),TA.swDown=_sd}', 1),
# C26: terrain clamp records impact vy (BUG FIX: landings on terrain never set
#      landVy, so landing severity read stale data on the most common surface)
('''let Mc=M.ground(T.x,T.z);
 if(T.y<=Mc+.025){
  T.y=Mc+.021,k.y=Math.max(0,k.y);''',
'''let Mc=M.ground(T.x,T.z);
 if(T.y<=Mc+.025){
  TA.landVy=Math.min(TA.prevVy,k.y),
  T.y=Mc+.021,k.y=Math.max(0,k.y);''', 1),
]

M = patches(M, MODULE_PATCHES, "module")
C = patches(C, CONTROLLER_PATCHES, "controller")
M6.write_text(M)
C6.write_text(C)
print(f"module v6.1: {len(M)} B   controller v6.1: {len(C)} B")

for f in (M6, C6):
    r = subprocess.run(["node", "--check", str(f)], capture_output=True, text=True)
    if r.returncode != 0:
        print("SYNTAX FAIL", f.name, ":\n", r.stderr[:1500])
        sys.exit(1)
    print("  ok: node --check", f.name)

# ---- swap into index.html --------------------------------------------------
must1 = lambda p, w: sys.exit(f"ANCHOR FAIL: count={html.count(p)}") if html.count(p) != w else None
must1(Y3_START, 1); must1(Y3_END, 1); must1(SI_HEAD, 1); must1(V6, 1)

i = html.find(Y3_START); j = html.find(Y3_END)
old_len = j - i
html = html[:i] + M.encode() + html[j:]
print(f"  ok: y3 module swapped ({old_len} -> {len(M.encode())} bytes)")

i = html.find(V6); j = html.find(SI_HEAD) + len(SI_HEAD)
old_len = j - i
html = html[:i] + V6 + C.encode() + b"\n" + SI_HEAD + html[j:]
print(f"  ok: controller swapped ({old_len} -> {len(V6)+len(C.encode())+1+len(SI_HEAD)} bytes)")

i = html.rfind(b"<script>"); j = html.rfind(b"</script>")
js = html[i + 8:j]
(ROOT / "report/_syntax_check.js").write_bytes(js)
r = subprocess.run(["node", "--check", str(ROOT / "report/_syntax_check.js")], capture_output=True, text=True)
if r.returncode != 0:
    print("SYNTAX FAIL main script:\n", r.stderr[:2000]); sys.exit(1)
print("  ok: node --check main script")

if b"spiderman-animations-trim.gltf" in html:
    sys.exit("REGRESSION: trim gltf referenced")
if html.count(b'fetch(P3+"spiderman-animations.gltf")') != 1:
    sys.exit("REGRESSION: original gltf fetch missing or duplicated")
if b"SPIDER_SYSTEM_V5" in html:
    sys.exit("REGRESSION: v5 marker resurfaced")

MOD.write_bytes(html)
print(f"output: {len(html)} bytes  sha256 {hashlib.sha256(html).hexdigest()}")
