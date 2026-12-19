#!/usr/bin/env python3
"""Build Spider-System v6 on top of v5.

Fact fix (user-confirmed TASM2 android behaviour): the web NEVER attaches to
a building - it fires to a VIRTUAL anchor in the sky ahead of travel and
casting always succeeds. One web = one arc: past the bottom the web releases
by itself, holding the button chains the next cast. Rope is fixed per arc
(no reel; S pays out to descend).

Plus:
 - landing reduced to the two TASM2 types: normal (landS) and crouch roll
   (roll), chosen by touchdown horizontal speed / impact, with a real
   0.62 s landing lock (no more instant idle snap)
 - wires ~73 more genuine clips: pre-counter windups, counter range
   variants, avoid/qt-roll/air dodges, web-seal finisher chain, enemy-type
   specials, energy z-chain ultimate alt, combat idle entry/fidgets/run,
   switch-to-attack, swing variants (back/parachute/straight-up/start->head,
   headup->out), rising jump loops, car/roof parkour jumps, run-climb,
   zip gyro + run/crouch landings, wall idle entry, web-pull (KeyV)
"""
import hashlib, pathlib, shutil, subprocess, sys

ROOT = pathlib.Path("/home/z/my-project/AegisGame")
MOD = ROOT / "mod-spiderman/public/index.html"
M5 = ROOT / "scripts/spider_module_v5.js"
C5 = ROOT / "scripts/spider_controller_v5.js"
M6 = ROOT / "scripts/spider_module_v6.js"
C6 = ROOT / "scripts/spider_controller_v6.js"

html = MOD.read_bytes()
print(f"input: {len(html)} bytes  sha256 {hashlib.sha256(html).hexdigest()[:16]}")

V5 = b"/*SPIDER_SYSTEM_V5*/"
V6 = b"/*SPIDER_SYSTEM_V6*/"
SI_HEAD = b"function SI(NA){if(__spActive()&&!ZA.dead){__spStep(NA);return}if(ZA.dead){"
Y3_START = b"function y3({rig:g}){"
Y3_END = b"var iu={pulse:"

# ---- idempotency -----------------------------------------------------------
if V6 in html:
    print("already v6 - rebuilding in place (module/controller re-swap)")
if V5 not in html and V6 not in html:
    sys.exit("FATAL: v5/v6 marker missing - run build_spider_v5.py first")

def patches(src, table, name):
    for n, (old, new) in enumerate(table):
        c = src.count(old)
        if c != 1:
            print(f"PATCH FAIL [{name} #{n}]: expected 1 occurrence, found {c}\n  old: {old[:90]!r}")
            sys.exit(1)
        src = src.replace(old, new)
    return src

# =========================== MODULE v6 ======================================
M = M5.read_text()

MODULE_PATCHES = [
# bank additions
('hold:"ground_fight_hold_h1",holdB:"ground_fight_hold_h1_b"};',
'''hold:"ground_fight_hold_h1",holdB:"ground_fight_hold_h1_b",
 // v6: combat extras
 preCtB:"ground_fight_pre_counter_back",preCtBL:"ground_fight_pre_counter_back_left",preCtBR:"ground_fight_pre_counter_back_right",
 ctrBkFr:"ground_fight_counter_back_front",ctrBkRg:"ground_fight_counter_back_range",ctrFrRg:"ground_fight_counter_front_range",
 ctrLRg:"ground_fight_counter_left_range",ctrRRg:"ground_fight_counter_right_range",
 entStart:"ground_fight_enter_start",entKick:"ground_fight_enter_kicking",
 avoid:"ground_fight_avoid",gRun:"ground_fight_run",gRun2I:"ground_fight_run_to_idle",
 sw2AtkB:"ground_fight_swith_to_attack_back",sw2AtkL:"ground_fight_swith_to_attack_left",sw2AtkR:"ground_fight_swith_to_attack_right",
 seal1:"ground_fight_seal_onground01_a1",seal2:"ground_fight_seal_onground01_a2",seal3:"ground_fight_seal_onground01_a3",sealHold:"ground_fight_seal_onground_hold",
 sealW1:"ground_fight_seal_onwall01_a1",sealW2:"ground_fight_seal_onwall01_a2",
 spFist:"ground_fight_special_attack01_fist_enemy",spShield:"ground_fight_special_attack01_shield_enemy",spFist2:"ground_fight_special_attack02_fist_enemy",
 z1:"ground_fight_energy_thomasattack_z1",z1t2:"ground_fight_energy_thomasattack_z1toz2",z2:"ground_fight_energy_thomasattack_z2toz3",z3:"ground_fight_energy_thomasattack_z3toz4",
 idle2NI:"ground_fight_idle_to_normalidle",idleTricky:"ground_fight_idle_tricky",idle2I:"ground_fight_idle_to_idle",idle2Run:"ground_fight_idle_to_run",
 farIn:"idle_to_far_attack",
 qtRoll:"ground_fight_qt_roll_toa2",qtRollL:"ground_fight_qt_roll_toa2_left",qtRollR:"ground_fight_qt_roll_toa2_right",
 clap1:"ground_fight_crouch_heavy_webclap_a4toa5",clap2:"ground_fight_crouch_heavy_webclap_a5toa6",
 airDodL:"mc_bosselectro_air_dodge_left",airDodR:"mc_bosselectro_air_dodge_right",
 die:"die",die2FI:"die_to_fight_idle",struggle:"struggle_loop",struggleUp:"struggle_stand_up",floatHurt:"float_hurt",
 // v6: movement variants
 swBackSp:"swing_back_special",swHead2Out:"swing_basic_headup_to_swing_out",swStart2Head:"swing_basic_start_to_headdown",
 swStartPara:"swing_start_front_parachute",swVert1:"swing_straight_up1",swVert2:"swing_straight_up2",
 jumpRise:"jump_from_run",jumpIdleRise:"jump_from_idle_start",jumpHiEnd:"jump_from_idle_hight_end",
 pkCar1:"parkour_jump_car_1",pkCar2:"parkour_jump_car_2",pkCar3:"parkour_jump_car_3",
 pkRoof:"parkour_jump_roof",pkRoofStar:"parkour_jump_roof_star",runClimb:"run_climb_parkour_twohands",
 zipGyroL:"grapple_gyro_left",zipGyroR:"grapple_gyro_right",zipRotL:"grapple_rotate_left",zipRotR:"grapple_rotate_right",
 zip2Cr:"grapple_to_crouch",zip2Run:"grapple_to_run",
 wRoofDnRun:"wall_run_to_roof_down_run",idle2Wall:"idle_to_wall_idle",
 wPull:"extra_web_pull",wPullLoop:"extra_web_pull_loop",wPullOK:"extra_web_pull_success",wPullFail:"extra_web_pull_fail"};'''),
('var LOOP=new Set(["idle","walk","run","gFIdle","swUp","swLoop","swDown","swHead","swHeadDown","swIdle","swMoveDown",\n "dive","fall","zipFly","wallIdle","wallWalk","wallRun","catReady","hold","holdB"]);',
 'var LOOP=new Set(["idle","walk","run","gFIdle","swUp","swLoop","swDown","swHead","swHeadDown","swIdle","swMoveDown",\n "dive","fall","zipFly","wallIdle","wallWalk","wallRun","catReady","hold","holdB","gRun","swVert1","swVert2","wPullLoop","struggle"]);'),
# animMachine: swing straight-up + vertical alt
('  if(U.swDown)return"swMoveDown";',
 '  if(U.swDown)return"swMoveDown";\n  if(U.swVert)return U.swVertAlt?"swVert2":"swVert1";'),
# swing start kinds: back / parachute
('   sw.kind==="rh1"?"swRh1":sw.kind==="rh2"?"swRh2":sw.kind==="rh3"?"swRh3":sw.kind==="rh4"?"swRh4":"swStart";',
 '   sw.kind==="back"?"swBackSp":sw.kind==="para"?"swStartPara":\n   sw.kind==="rh1"?"swRh1":sw.kind==="rh2"?"swRh2":sw.kind==="rh3"?"swRh3":sw.kind==="rh4"?"swRh4":"swStart";'),
# zip landing kinds
('if(U.mode==="zip")return zp.endT>0?"zipLand":zp.t<.3?',
 'if(U.mode==="zip")return zp.endT>0?(zp.endK==="run"?"zip2Run":zp.endK==="crouch"?"zip2Cr":"zipLand"):zp.t<.3?'),
# counter: pre windup + web-seal chain
('if(U.ctrT>0)return"ctr"+(U.ctrDir||"F");',
 'if(U.ctrT>0)return U.ctrT>1.06?"preCt"+(U.ctrPre||"B"):"ctr"+(U.ctrDir||"F");\n if(U.sealT>0)return U.sealT>1.7?"seal1":U.sealT>1.1?"seal2":U.sealT>.4?"seal3":"sealHold";\n if(U.pullT>0)return U.pullT>.3?"wPull":"wPullLoop";\n if(U.pullFailT>0)return"wPullFail";'),
# dodge: avoid / qt rolls
('if(U.dodge&&U.dodge.t>0)return"dodge"+(U.dodge.dir||"B");',
 'if(U.dodge&&U.dodge.t>0){let d=U.dodge.dir||"B";return d==="QL"?"qtRollL":d==="QR"?"qtRollR":d==="A"?"avoid":"dodge"+d}'),
# ultimate alt: energy z-chain
('if(U.ultT>0)return U.ultT>3.35?"ultPre":"ult";',
 'if(U.ultT>0)return U.ultAlt?(U.ultT>3.35?"ultPre":U.ultT>2.55?"ult":U.ultT>1.9?"z1":U.ultT>1.3?"z1t2":U.ultT>.7?"z2":"z3"):U.ultT>3.35?"ultPre":"ult";'),
# combat run inside the combat-idle window
('if(U.comboT<1.4&&U.attackT<=0)return"gFIdle";',
 'if(U.comboT<1.4&&U.attackT<=0)return U.moveT<.12&&U.speed>6.5?"gRun":"gFIdle";'),
# air: rising loops replace the last-frame land clip
('  if(U.airT<.14&&U.landVy<-8)return U.diveLand?"diveStraight":U.landVy<-26?"roll":"landB";\n  if(U.dive||(-U.vy)>17)return"dive";',
 '  if(U.dive||(-U.vy)>17)return"dive";\n  if(U.airT>.45&&(U.vy||0)>3)return U.speed>9?"jumpRise":"jumpIdleRise";'),
# landing: exactly two types, driven by the landT lock
(' if(U.groundedT<.2&&U.landVy<-9)return U.diveLand&&U.landVy>=-26?"diveStraight":U.landVy<-26?"roll":U.landVy<-17?"landB":"landS";',
 ' if(U.landT>0)return U.landRoll?"roll":"landS";'),
# crossfades for every new state
('shoot:.08,turnL:.09,turnR:.09,hurt:.06};',
'''shoot:.08,turnL:.09,turnR:.09,hurt:.06,
 preCtB:.09,preCtBL:.09,preCtBR:.09,ctrBkFr:.07,ctrBkRg:.07,ctrFrRg:.07,ctrLRg:.07,ctrRRg:.07,
 entStart:.12,entKick:.09,avoid:.06,gRun:.14,gRun2I:.1,sw2AtkB:.08,sw2AtkL:.08,sw2AtkR:.08,
 seal1:.09,seal2:.08,seal3:.08,sealHold:.14,sealW1:.1,sealW2:.1,
 spFist:.07,spShield:.07,spFist2:.07,z1:.09,z1t2:.08,z2:.08,z3:.08,
 idle2NI:.14,idleTricky:.16,idle2I:.16,idle2Run:.12,farIn:.08,
 qtRoll:.07,qtRollL:.07,qtRollR:.07,clap1:.08,clap2:.08,airDodL:.07,airDodR:.07,
 die:.3,die2FI:.2,struggle:.2,struggleUp:.15,floatHurt:.08,
 swBackSp:.09,swHead2Out:.08,swStart2Head:.1,swStartPara:.1,swVert1:.16,swVert2:.16,
 jumpRise:.14,jumpIdleRise:.14,jumpHiEnd:.12,pkCar1:.08,pkCar2:.08,pkCar3:.08,pkRoof:.09,pkRoofStar:.09,runClimb:.08,
 zipGyroL:.12,zipGyroR:.12,zipRotL:.12,zipRotR:.12,zip2Cr:.1,zip2Run:.1,
 wRoofDnRun:.12,idle2Wall:.14,wPull:.08,wPullLoop:.1,wPullOK:.08,wPullFail:.1};'''),
# time-scales for the new states
('else if(h==="jumpDeep")R=1.05;',
'''else if(h==="jumpDeep")R=1.05;
 else if(h==="gRun")R=XA.clamp(.7+(U.speed||0)/22,.8,1.5);
 else if(h==="swVert1"||h==="swVert2")R=.9;
 else if(h==="z1"||h==="z1t2"||h==="z2"||h==="z3")R=1.12;
 else if(h==="qtRollL"||h==="qtRollR"||h==="qtRoll")R=1.15;
 else if(h==="seal1"||h==="seal2"||h==="seal3")R=1;'''),
('parsing ALL (v5 full bank)', 'parsing ALL (v6 full bank)'),
('/* ===== SPIDER-SYSTEM v5 module', '/* ===== SPIDER-SYSTEM v6 module'),
]

# ========================== CONTROLLER v6 ===================================
C = C5.read_text()

CONTROLLER_PATCHES = [
# state fields
(' dodgeT:0,dodgeDir:"B",dodgeV:new gE,ctrT:0,ctrDir:"F",ctrCool:0,',
 ' dodgeT:0,dodgeDir:"B",dodgeAlt:!1,dodgeV:new gE,ctrT:0,ctrDir:"F",ctrPre:"B",ctrCool:0,\n sealT:0,finUsed:0,pullT:0,pullFailT:0,pullOK:!1,pullDir:new gE,idleFxT:3,fxAlt:!1,gfiSet:!1,ultAlt:!1,catAirQ:0,landT:0,landRoll:!1,swVert:!1,swVertAlt:!1,'),
# counter: pre windup + range variants
(' TA.ctrT=1.02,TA.ctrDir=TA.dodgeDir,TA.dodgeT=0,TA.ctrCool=1.1,TA.attackT=1.02,TA.combo=0,TA.moveT=0;',
 ' TA.ctrT=1.48,TA.ctrPre=TA.dodgeDir==="L"?"BL":TA.dodgeDir==="R"?"BR":"B",\n TA.ctrDir=Math.random()<.35?(TA.dodgeDir==="L"?"LRg":TA.dodgeDir==="R"?"RRg":TA.dodgeDir==="F"?"FrRg":"BkRg"):TA.dodgeDir,\n TA.dodgeT=0,TA.ctrCool=1.3,TA.attackT=1.48,TA.combo=0,TA.moveT=0;'),
# ultimate: alternate z-chain visuals
('TA.ultT=3.9,TA.ultCool=15,TA.attackT=3.9,TA.ultHits=[.85,1.85,2.85],TA.moveT=0,gQ("Ultimate web-strike",1.1),e.click()}',
 'TA.ultT=3.9,TA.ultCool=15,TA.attackT=3.9,TA.ultHits=[.85,1.85,2.85],TA.moveT=0,TA.ultAlt=!TA.ultAlt,gQ("Ultimate web-strike",1.1),e.click()}'),
('__spOv("ultHit"+(Math.min(3,(QA||0)+1)),.42,1.15),',
 'TA.ultAlt||__spOv("ultHit"+(Math.min(3,(QA||0)+1)),.42,1.15),'),
# finisher arms the web-seal chain
('TA.finT=3.1,TA.finPrev=9,TA.finCool=6,TA.combo=0,TA.attackT=3.1,TA.moveT=0,gQ("Finisher",.9)}',
 'TA.finT=3.1,TA.finPrev=9,TA.finCool=6,TA.combo=0,TA.attackT=3.1,TA.moveT=0,TA.finUsed=1,gQ("Finisher",.9)}'),
# dodge: avoid alternator + sprint qt rolls
(' TA.dodgeT=.52,TA.dodgeV.copy(GD).multiplyScalar(9.6),\n TA.dodgeDir=fw<0||!fw&&!sd?"B":fw>0?"F":sd<0?"L":"R",\n TA.chainB=(TA.chainB%3)+1,',
 ' TA.dodgeT=.52,TA.dodgeV.copy(GD).multiplyScalar(9.6);\n {let hs=Math.hypot(k.x,k.z);\n  TA.dodgeDir=fw<0||!fw&&!sd?(TA.dodgeAlt=!TA.dodgeAlt,TA.dodgeAlt?"A":"B"):fw>0?"F":hs>12?(Math.random()<.5?"QL":"QR"):sd<0?"L":"R"}\n TA.chainB=(TA.chainB%3)+1,'),
# catapult queues the in-air follow-up clip
('__spWallOff(),__spOv("catShoot",.62,1),i.scuff(T.clone(),QA.n),e.impact(!1),',
 '__spWallOff(),__spOv("catShoot",.62,1),TA.catAirQ=.5,i.scuff(T.clone(),QA.n),e.impact(!1),'),
# vault: car-jump variants for tall obstacles, run-climb alternate
(' De<.75?__spOv(br>0?"hurdleR":br<0?"hurdleL":"hop",.62,1.7):__spOv("vault",.85,1.15)}',
 ' De>.95?__spOv(["pkCar1","pkCar2","pkCar3"][Math.random()*3|0],.8,1.35):\n  De<.75?__spOv(br>0?"hurdleR":br<0?"hurdleL":"hop",.62,1.7):\n  __spOv(Math.random()<.5?"vault":"runClimb",.85,1.15)}'),
# web shot from ground: far-attack entry
('function __spWebShot(){let QA=SP;if(QA.shotCool>0)return;QA.shotCool=.42,QA.shootT=.46;',
 'function __spWebShot(){let QA=SP;if(QA.shotCool>0)return;QA.shotCool=.42,QA.shootT=.46,b&&QA.attackT<=0&&QA.ovCool<=0&&__spOv("farIn",.3,1.4);'),
# release overlay band 4 alternates headup->swing-out
('function __spOutOv(){let QA=k.length();return QA<18?"ovOut1":QA<26?"ovOut2":QA<34?"ovOut3":"ovOut4"}',
 'function __spOutOv(){let QA=k.length();return QA<18?"ovOut1":QA<26?"ovOut2":QA<34?"ovOut3":Math.random()<.5?"swHead2Out":"ovOut4"}'),
# KeyC: ground dodge/counter, AIR dodge (airDodL/R)
(''' if(TA==="KeyC"){let JB=SP;
  if(!QA.repeat&&b&&JB.attackT<=0&&!JB.sw.attached&&!JB.zip.on&&!JB.wall.on&&JB.finT<=0&&JB.ultT<=0&&JB.ctrT<=0){
   JB.dodgeT>0&&JB.dodgeT<.46&&JB.ctrCool<=0?__spCounter():JB.dodgeT<=0&&__spDodge()}
  return !0}''',
''' if(TA==="KeyC"){let JB=SP;
  if(!QA.repeat&&JB.attackT<=0&&!JB.sw.attached&&!JB.zip.on&&!JB.wall.on&&JB.finT<=0&&JB.ultT<=0&&JB.ctrT<=0){
   if(b){JB.dodgeT>0&&JB.dodgeT<.46&&JB.ctrCool<=0?__spCounter():JB.dodgeT<=0&&__spDodge()}
   else if(JB.dodgeT<=0&&!JB.sw.attached){let zQ2=+H("KeyD")-H("KeyA");
    JB.dodgeT=.5,JB.dodgeDir="A",__spOv(zQ2>0?"airDodR":zQ2<0?"airDodL":"airDodR",.5,1),
    k.x+=dB.x*(zQ2>=0?8.5:-8.5),k.z+=dB.z*(zQ2>=0?8.5:-8.5),k.y=Math.max(k.y,2.2)}}
  return !0}'''),
# KeyF: switch-to-attack entry + enemy-type specials on hit 4
('   else{JB.combo=JB.combo>=(JB.chainB>0?5:7)?1:JB.combo+1,',
'''   else{JB.combo===1&&Math.hypot(k.x,k.z)>7&&__spOv((+H("KeyD")-H("KeyA"))>0?"sw2AtkR":(+H("KeyD")-H("KeyA"))<0?"sw2AtkL":"sw2AtkB",.45,1.2),
    JB.combo===1&&Math.hypot(k.x,k.z)<=3&&__spOv("entStart",.45,1.15),
    JB.combo=JB.combo>=(JB.chainB>0?5:7)?1:JB.combo+1,
    JB.combo===4&&Math.random()<.5&&__spOv(Math.random()<.5?"spFist":"spShield",.55,1.1),'''),
# KeyV: web pull (extra_web_pull set) - replaces the swallowed key
(' if(TA==="Digit5"||TA==="Digit6"||TA==="KeyX"||TA==="KeyV"||TA==="KeyU"||TA==="KeyJ"||TA==="KeyK"||TA==="KeyL"||TA==="KeyT"||TA==="Tab")return !0;',
''' if(TA==="KeyV"){let JB=SP;
  if(!QA.repeat&&JB.pullT<=0&&JB.pullFailT<=0&&!JB.sw.attached&&!JB.zip.on&&!JB.wall.on&&JB.finT<=0&&JB.ultT<=0&&JB.attackT<=0&&JB.ctrT<=0&&JB.dodgeT<=0){
   let pg=uQ(),GD=og(__spCy(),__spCp()),Xr=Eg(pg,GD,26,.5,!1,!0);
   if(Xr){JB.pullT=.62,JB.pullDir.copy(Xr.point).sub(pg).normalize(),JB.pullOK=Xr.distance>4.5,
    k.addScaledVector(JB.pullDir,JB.pullOK?12:2),b&&(k.y=Math.max(k.y,4.5),b=!1,TA.airT=0)}
   else JB.pullFailT=.62}
  return !0}
 if(TA==="Digit5"||TA==="Digit6"||TA==="KeyX"||TA==="KeyU"||TA==="KeyJ"||TA==="KeyK"||TA==="KeyL"||TA==="KeyT"||TA==="Tab")return !0;'''),
# timers + finisher->seal trigger + catapult follow-up overlay
('TA.finT-=QA,TA.finCool-=QA,TA.ultT-=QA,TA.ultCool-=QA,TA.dodgeT-=QA,TA.ctrT-=QA,TA.ctrCool-=QA,TA.vaultCool-=QA;',
'''TA.finT-=QA,TA.finCool-=QA,TA.ultT-=QA,TA.ultCool-=QA,TA.dodgeT-=QA,TA.ctrT-=QA,TA.ctrCool-=QA,TA.vaultCool-=QA,
 TA.landT-=QA,TA.sealT-=QA,TA.pullT-=QA,TA.pullFailT-=QA,TA.catAirQ-=QA;
 TA.finT<=0&&TA.finT>-QA&&TA.finUsed&&(TA.finUsed=0,TA.sealT=2.05,TA.attackT=2.05,TA.moveT=0);
 TA.catAirQ>0&&TA.catAirQ-QA<=0&&__spOv("catAir",.5,1);'''),
# ===== swing cast: VIRTUAL SKY ANCHOR (TASM2 fact fix) =====
(''' // --- swing cast (LMB held): TASM2 anchor hunt, 62 m, head-clearance 8 m ---
 if(TA.lmb&&!TA.sw.attached&&!TA.zip.on&&TA.sw.cool<=0&&TA.webCastT<=0&&TA.attackT<=0&&TA.finT<=0&&TA.ultT<=0){
  TA.webCastT=.06,TA.wall.on&&__spWallOff();
  let pg=uQ(),wE=[new gE().copy(og(__spCy(),.85)).multiplyScalar(.34).addScaledVector(QE,.94),
   new gE().copy(og(__spCy(),.55)).multiplyScalar(.62).addScaledVector(QE,.79),
   new gE().copy(og(__spCy(),.2)).multiplyScalar(.83).addScaledVector(QE,.56)];
  let hit=null;
  for(let GD of wE){GD.normalize();
   let Xr=Eg(pg,GD,62,.34,!1,!0);
   if(Xr&&Xr.point.y>pg.y+8){hit=Xr;break}}
  if(hit){
   TA.sw.attached=!0,TA.sw.t=0,TA.sw.quitT=0,TA.sw.anchor.copy(hit.point),TA.sw.rope=QD(pg.distanceTo(hit.point),9,62),TA.sw.side=TA.sw.side^1,TA.sw.fromGround=b;
   TA.sw.kind=TA.sw.first?"first":b?(TA.sw.groundAlt=!TA.sw.groundAlt,"ground"+(TA.sw.groundAlt?"Up":"")):
    sdIn>0?"right":sdIn<0?"left":("rh"+((TA.sw.rhN++%4)+1));
   TA.sw.first=!1;
   b?(k.addScaledVector(dB,6.8),k.y=Math.max(k.y,7.8),b=!1):k.addScaledVector(dB,2.4);
   // entry energy: make sure the arc carries a real tangential component
   {let GD2=new gE().copy(T).addScaledVector(QE,1.05).sub(TA.sw.anchor).normalize(),
    vt=k.clone().addScaledVector(GD2,-k.dot(GD2)),ts=vt.length();
    if(ts<9&&TA.sw.rope>10){vt.lengthSq()<.5?vt.copy(og(__spCy(),0)):vt.normalize(),
     k.addScaledVector(vt,(9-ts)*.9)}}
  }else TA.sw.cool=.42,TA.ovCool<=0&&__spOv("swFail",.5)}''',
''' // --- swing cast (LMB held): TASM2 fact fix - the web NEVER attaches to a
 //     building; it fires to a VIRTUAL anchor in the sky ahead of travel ---
 if(TA.lmb&&!TA.sw.attached&&!TA.zip.on&&TA.sw.cool<=0&&TA.webCastT<=0&&TA.attackT<=0&&TA.finT<=0&&TA.ultT<=0){
  TA.webCastT=.06,TA.wall.on&&__spWallOff();
  let pg=uQ(),hs2=Math.hypot(k.x,k.z),
  fw2=hs2>3?new gE(k.x/hs2,0,k.z/hs2):og(__spCy(),0),
  hit=new gE().copy(pg).addScaledVector(fw2,13.5);hit.y=pg.y+34.5;
  TA.sw.attached=!0,TA.sw.t=0,TA.sw.quitT=0,TA.sw.hasBot=!1,TA.sw.anchor.copy(hit),TA.sw.rope=QD(pg.distanceTo(hit),12,58),TA.sw.side=TA.sw.side^1,TA.sw.fromGround=b;
  TA.sw.kind=TA.sw.first?"first":b?(TA.sw.groundAlt=!TA.sw.groundAlt,"ground"+(TA.sw.groundAlt?"Up":"")):
   fwIn<0?"back":k.y<-13?"para":sdIn>0?"right":sdIn<0?"left":("rh"+((TA.sw.rhN++%4)+1));
  TA.sw.first=!1,TA.swVertAlt=!TA.swVertAlt;
  b?(k.addScaledVector(dB,6.8),k.y=Math.max(k.y,7.8),b=!1):k.addScaledVector(dB,2.4);
  // entry energy: make sure the arc carries a real tangential component
  {let GD2=new gE().copy(T).addScaledVector(QE,1.05).sub(TA.sw.anchor).normalize(),
   vt=k.clone().addScaledVector(GD2,-k.dot(GD2)),ts=vt.length();
   if(ts<9&&TA.sw.rope>10){vt.lengthSq()<.5?vt.copy(og(__spCy(),0)):vt.normalize(),
    k.addScaledVector(vt,(9-ts)*.9)}}}'''),
# pendulum: straight-up flag, hasBot, start->headdown blend
(''' if(TA.sw.attached){TA.sw.t+=QA,TA.mode="swing";
  TA.swDown=H("KeyS");
  k.y-=20.5*QA;
  let GD=new gE().copy(T).addScaledVector(QE,1.05).sub(TA.sw.anchor),Xr=GD.length();
  GD.divideScalar(Xr||1);''',
''' if(TA.sw.attached){TA.sw.t+=QA,TA.mode="swing";
  TA.swDown=H("KeyS");
  TA.sw.t>.34&&TA.sw.t-QA<=.34&&TA.ovCool<=0&&__spOv("swStart2Head",.5,1);
  k.y-=20.5*QA;
  let GD=new gE().copy(T).addScaledVector(QE,1.05).sub(TA.sw.anchor),Xr=GD.length();
  GD.divideScalar(Xr||1);
  TA.swVert=GD.y<-.8&&Xr>14;
  Xr>10&&GD.y<-.3&&(TA.sw.hasBot=!0);'''),
# rope: fixed per arc (no reel), S pays out to descend
('  TA.sw.rope=QD(TA.sw.rope-QA*(fwIn>0?4.6:0)+QA*(TA.swDown?5.2:.4),9,55);',
 '  TA.sw.rope=QD(TA.sw.rope+QA*(TA.swDown?3.4:0),12,58);'),
# TASM2 cadence: auto-release at arc end, hold chains the next cast
('  // no street-drag: near ground and slow -> let go',
'''  // TASM2 cadence: one web = one arc; past the bottom and rising away the
  // web lets go by itself, holding the button chains the next cast
  if(TA.sw.hasBot&&GD.y>-.14){__spDetach(!1),TA.sw.cool=TA.lmb?.14:.26}
  // no street-drag: near ground and slow -> let go'''),
# zip: gyro overlays; endK moved into __spZipCancel (covers manual + auto cancel)
('function __spZipCancel(){let QA=SP;QA.zip.on=!1,QA.zip.cool=.35}',
 'function __spZipCancel(){let QA=SP;QA.zip.endK=Math.hypot(k.x,k.z)>7.5?"run":"crouch",QA.zip.on=!1,QA.zip.cool=.35}'),
(' else if(TA.zip.on){TA.zip.t+=QA,TA.mode="zip";',
 ' else if(TA.zip.on){TA.zip.t+=QA,TA.mode="zip";\n  TA.zip.t>.55&&TA.ovCool<=0&&Math.random()<.35&&__spOv(Math.random()<.5?"zipGyroL":"zipGyroR",.7,1.1);'),
# ground: combat-idle run entry overlay + landing damp
('    FQ?(TA.moveT=0,TA.stoppedT=0):(TA.moveT+=QA,TA.stoppedT+=QA);',
'''    FQ?(TA.moveT=0,TA.stoppedT=0):(TA.moveT+=QA,TA.stoppedT+=QA),
    TA.comboT<1.4&&FQ&&TA.stoppedT<.02&&TA.ovCool<=0&&__spOv("idle2Run",.4,1.2);'''),
('    k.x=Og(k.x,GD.x*Xr,17,QA),k.z=Og(k.z,GD.z*Xr,17,QA),k.y=Math.max(-34,k.y-34*QA);',
'''    k.x=Og(k.x,GD.x*Xr,17,QA),k.z=Og(k.z,GD.z*Xr,17,QA),k.y=Math.max(-34,k.y-34*QA);
    TA.landT>0&&!TA.landRoll&&(k.x=Og(k.x,0,10,QA),k.z=Og(k.z,0,10,QA));'''),
# air: roof-jump variants right after leaving a ledge at speed
('  else{TA.airT+=0;',
'''  else{TA.airT+=0;
   TA.airT<.22&&TA.speedPrev>11&&k.y<1.5&&TA.ovCool<=0&&__spOv(Math.random()<.3?"pkRoofStar":"pkRoof",.7,1.15);'''),
# wall walk-up entry vs air catch
('    T.copy(ww.point).addScaledVector(WA.n,.5),b=!1,TA.airT=0,TA.dive=!1,\n    __spOv("toWall",.42,1.1),i.scuff(T.clone(),WA.n)}}}}',
'    T.copy(ww.point).addScaledVector(WA.n,.5),TA.airT=0,TA.dive=!1,\n    __spOv(b?"idle2Wall":"toWall",.42,1.1),i.scuff(T.clone(),WA.n),b=!1}}}}'),
# landing bookkeeping: landT lock + roll decision
(''' if(!TA.prevB&&b&&TA.prevVy<-8){
  i.scuff(T.clone(),dB),TA.prevVy<-17&&(e.impact(),sA=Math.max(sA,.085));
  TA.sw.quitT>0&&(TA.sw.quitT=0)}''',
''' if(!TA.prevB&&b&&TA.prevVy<-8){
  i.scuff(T.clone(),dB),TA.prevVy<-17&&(e.impact(),sA=Math.max(sA,.085));
  TA.landT=.62,TA.landRoll=Math.hypot(k.x,k.z)>11||TA.prevVy<-26||TA.diveLand,TA.diveLand=!1;
  TA.sw.quitT>0&&(TA.sw.quitT=0)}'''),
# combat-idle entry + idle fidgets (before landing bookkeeping)
(' // --- landing bookkeeping ---',
''' // v6: combat-idle entry + idle fidgets
 TA.comboT<1.4&&TA.attackT<=0&&!TA.gfiSet&&(TA.gfiSet=!0,__spOv("idle2NI",.35,1));
 TA.comboT>1.4&&(TA.gfiSet=!1);
 if(b&&TA.attackT<=0&&TA.finT<=0&&TA.ctrT<=0&&TA.dodgeT<=0&&!TA.sw.attached&&!TA.zip.on&&!TA.wall.on){
  FQ?TA.idleFxT=0:TA.idleFxT+=QA;
  TA.idleFxT>7&&TA.speed<2&&(TA.fxAlt=!TA.fxAlt,__spOv(TA.fxAlt?"idleTricky":"idle2I",1.4,1),TA.idleFxT=0)}
 // --- landing bookkeeping ---'''),
# state export additions
(' dodge:{t:QA.dodgeT,dir:QA.dodgeDir},ctrT:QA.ctrT,ctrDir:QA.ctrDir,finT:QA.finT,ultT:QA.ultT,',
 ' dodge:{t:QA.dodgeT,dir:QA.dodgeDir,alt:QA.dodgeDir==="A"},ctrT:QA.ctrT,ctrDir:QA.ctrDir,ctrPre:QA.ctrPre,finT:QA.finT,ultT:QA.ultT,ultAlt:QA.ultAlt,\n sealT:QA.sealT,landT:QA.landT,landRoll:QA.landRoll,pullT:QA.pullT,pullFailT:QA.pullFailT,hSpd:Math.hypot(k.x,k.z),swVert:QA.swVert,swVertAlt:QA.swVertAlt,'),
(' zip:{t:QA.zip.t,endT:QA.zip.endT,on:QA.zip.on,kind:QA.zip.kind},',
 ' zip:{t:QA.zip.t,endT:QA.zip.endT,on:QA.zip.on,kind:QA.zip.kind,endK:QA.zip.endK},'),
('v5 :: TASM2-exact swing core + full clip wiring', 'v6 :: TASM2-exact swing core + virtual-sky anchor + full clip wiring'),
]

M = patches(M, MODULE_PATCHES, "module")
C = patches(C, CONTROLLER_PATCHES, "controller")
M6.write_text(M)
C6.write_text(C)
print(f"module v6: {len(M)} B   controller v6: {len(C)} B")

for f in (M6, C6):
    r = subprocess.run(["node", "--check", str(f)], capture_output=True, text=True)
    if r.returncode != 0:
        print("SYNTAX FAIL", f.name, ":\n", r.stderr[:1500])
        sys.exit(1)
    print("  ok: node --check", f.name)

# ---- swap into index.html --------------------------------------------------
must1 = lambda p, w: sys.exit(f"ANCHOR FAIL {w}: count={html.count(p)}") if html.count(p) != w else None
must1(Y3_START, 1); must1(Y3_END, 1); must1(SI_HEAD, 1)
CMARK = V6 if (V6 in html) else V5
must1(CMARK, 1)

i = html.find(Y3_START); j = html.find(Y3_END)
old_len = j - i
html = html[:i] + M.encode() + html[j:]
print(f"  ok: y3 module swapped ({old_len} -> {len(M.encode())} bytes)")

i = html.find(CMARK); j = html.find(SI_HEAD) + len(SI_HEAD)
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

MOD.write_bytes(html)
print(f"output: {len(html)} bytes  sha256 {hashlib.sha256(html).hexdigest()}")
