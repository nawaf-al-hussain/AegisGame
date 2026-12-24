/* ===== SPIDER-SYSTEM v6.1 :: skill attacks, landing tiers, wall transitions ====
   v6.1 gap pass: skills on X/U/J/K/L/T (heavy d7 chain, range e5/e6+e7, float
   launcherS->launcher->f6, rush d4->d5 x2 + dash, web twist, web clap), punch/
   kick/blow combo extras, landing severity (jumpEnd/jumpIdleEnd/landS/landB/
   diveStraight/roll/jumpHiEnd), standing high jump (jump_from_idle_high),
   swing idle transitions (swIdleDown/swMoveDown2Idle/swHeadFix/swUp2/
   swMoveUpToDown/swIdleJump), wall climb cycle + walk<->run, quit variants
   (ovOutP1-4/ovOutDive/ovOutBack/ovAirDive), shootEnd, gRun2I, wPullOK,
   zip rotate tricks, 3-cycle idle fidgets (sign), hopL, entKick, spFist2 =====
   v4 kept: swingverse camera (drawn yaw/pitch, free coast, shoulder lead),
   wall crawl/run/mantle/jump, catapult, parkour vaults/hurdles, combat.

   v5 changes (the "swinging is bad" fix):
   - the per-frame tangential energy pump is GONE. TASM2's pendulum is
     conservative: gravity accelerates the arc, the rope constraint redirects
     velocity along the tangent, and speed comes from ONE attach impulse.
   - steering rotates the swing plane toward the drawn camera heading with
     length-preserving tangential rotation (no lateral force, no speed gain)
   - rope: hold W to reel in, S to pay out and descend (swMoveDown), tiny
     passive slack; min 9 / max 55
   - release converts arc speed to a projectile: bottom half of the arc gives
     x1.09 + up pop, rising half keeps velocity + small lift
   - anchor: VIRTUAL sky point 13.5 m ahead of travel, 34.5 m above the
     eye (TASM2 fact fix: the web NEVER attaches to a building, no raycast)
   - hedgehop: chest-high obstacle under the arc plays swing_basic_hedgehop
   - speed cap 39 (was 47 with pump -> tetherball orbits)
   - landing severity: roll / landB / landS / dive-straight; deep jump flag
   - dodge->F switches to the TASM2 b-chain (normalattack0X_b1..b5)
   v6.3 changes (engine-constant port, AmazingSpiderMan2ReverseEng):
   - MCSettings.xml 1:1 (cm->m x.01): run 7.0 / dash 18.0 with the
     DashPrepareTime 2s window + DashAcc 3 m/s^2 ramp, wall crawl 11 /
     wall run 12 (WalkToRunHoldTime 1.5s)
   - swing: speed cap 55 (SwingSpeedMax 5500), start-acc 600ms @ .5
     (SwingStartAccTime/AccRate), no-input decel .16 (SlowDownRate),
     manual release cap 25 (SwingOutSpeedMax), swing-out gravity
     rise 40-50 (ThrowUpGravitySpeedMin/Max) / fall 30
     (SwignDownThrowUpGravitySpeed), dock anchor 32m (MaxGrabDist 3200),
     silk 40m (SilkPredLen 4000)
   - air model: jump-arc inertial 100 toward 10/13 (InertialFront/
     FromIdleMaxSpeed/FromDashMaxSpeed), plain-fall terminal -12
     (FallingMaxSpeed 1200) with 1/2 steer (FallingInertial), dive
     terminal -30 (DiveMaxSpeed 3000) inertial 25 (DiveInertialFront),
     jump gravity 22 idle / 24 run / 27 hold, wall-jump gravity
     30->40 ramp (WallJumpInitGravity/Acc/Max), wall leave speed 5
     with gravity 18 (JumpOutOfWallSpeed/Gravity)
   - blends: idle-class fades 100ms (MCAnimBlendInfo.bin idle record)  */var SPDUR={"airA1":1.4333,"airA2":1.3333,"airA3":1.5,"airA4":1.5333,"airA5":1.5333,"airA6":1.4667,"airA6b":0.4667,"airB1":1,"airB1b":0.4667,"airCtr":0.8667,"airDodL":0.7333,"airDodR":0.7333,"airE":0.3333,"airQt":0.6333,"avoid":1.0,"b11":1.0,"b1t2":1.0,"b21":1.0,"b22":1.0,"b23":1.0,"b24":0.8,"b2t2":0.8,"b2t3":0.7667,"b31":0.9,"b32":1.2333,"b33":1.5,"b33b":1.2,"b3t2":0.9,"b42":1.5667,"b43":1.1667,"blow":1.6333,"c1":0.9333,"c2":0.9667,"c3":0.7333,"c4":0.9,"c5":0.7,"c6":0.8333,"c7":1.1667,"catAir":0.6667,"catCance":0.6667,"catReady":0.4,"catShoot":0.6667,"clap1":1.1,"clap2":1.3667,"climb1":0.8333,"climb2":0.8,"climb3":0.5333,"climb3b":0.6333,"ctrB":1.1667,"ctrBk":3.0,"ctrBkFr":1.2667,"ctrBkRg":1.5,"ctrF":1.6667,"ctrFr":1.3,"ctrFrRg":1.6333,"ctrL":1.1667,"ctrLRg":1.5,"ctrR":0.8667,"ctrRRg":1.5,"die":2.0,"die2FI":2.6,"dive":0.9333,"diveStraight":1.6667,"dodgeB":0.8667,"dodgeF":0.8667,"dodgeL":0.8667,"dodgeR":0.8667,"eleDodG":0.9,"entKick":0.2667,"entStart":0.4,"fall":0.5333,"farIn":0.5,"fin1":3.2667,"fin1t2":3.4,"fin2":2.1667,"fin3":1.8667,"finFinal":4.9,"floatHurt":1.0,"gFIdle":1.0,"gRun":0.6,"gRun2I":0.3333,"heavy":2.2333,"heavy1t2":1.8667,"heavyA3t1":2.2667,"hold":1.8333,"holdB":2.0,"hop":1.1333,"hopL":1.0333,"hurdleL":0.9,"hurdleR":0.7667,"hurt":0.7333,"idle":1.3333,"idle2I":0.6667,"idle2NI":0.6667,"idle2Run":0.5,"idle2Wall":0.3333,"idleTricky":3.0,"jump":0.5667,"jumpBetween":1.0,"jumpDeep":1.3333,"jumpEnd":0.8667,"jumpHiEnd":0.6667,"jumpHigh":0.6667,"jumpHighDive":0.6667,"jumpHighStart":0.6,"jumpIdle":0.2,"jumpIdleEnd":0.6667,"jumpIdleRise":0.4,"jumpRise":0.2,"kickA2t3":1.5667,"kickA3t4":1.0,"landB":0.7333,"landS":0.7333,"launcher":1.5,"launcherS":1.1333,"ovAirDive":0.4667,"ovAirJump":0.9333,"ovOut1":1.3333,"ovOut2":1.3333,"ovOut3":1.3333,"ovOut4":1.3333,"ovOutBack":0.2667,"ovOutDive":0.8667,"ovOutP1":0.6667,"ovOutP2":0.6667,"ovOutP3":0.6667,"ovOutP4":0.6667,"ovOutParaDive":0.3333,"ovQuit":1.4333,"ovQuitFL":1.3333,"ovQuitFR":1.3333,"pkCar1":0.1667,"pkCar2":0.1,"pkCar3":0.5667,"pkJump":0.4667,"pkJumpBal":0.7667,"pkJumpCar":0.9,"pkRoof":2.8667,"pkRoofStar":0.1333,"preCtB":0.5333,"preCtBL":0.5333,"preCtBR":0.5333,"punchA1":1.0,"punchA1t2":0.9333,"qtRoll":1.1667,"qtRollL":1.1333,"qtRollR":1.1667,"range3":1.8,"roll":1.0,"run":0.6,"runClimb":0.8333,"runStop":0.4,"seal1":0.5,"seal2":0.9333,"seal3":0.8333,"sealHold":1.3667,"sealW1":0.7667,"sealW2":1.0667,"shoot":0.2667,"shootEnd":0.5,"sign":3.3333,"skill1":1.2,"skill2":2.0,"skill2b":0.3667,"skill2c":0.3,"skill2d":0.6667,"farAtk":1.1667,"skillF":2.1667,"skillH":1.7333,"skillR":0.9667,"skillR2":1.3333,"spFist":2.3,"spFist2":2.3333,"spShield":1.3,"struggle":2.0,"struggleUp":2.0,"sw2AtkB":1.0667,"sw2AtkL":0.9333,"sw2AtkR":1.0,"swBackSp":2.5667,"swBoth":1.0667,"swDown":0.1333,"swEnd":1.4333,"swFail":1.0,"swFirst":1.1667,"swHead":0.6667,"swHead2Out":0.2667,"swHeadDown":1.0,"swHeadFix":1.3,"swHedgehop":1.3333,"swIdle":0.6667,"swIdleDown":0.8333,"swIdleJump":0.6,"swLoop":1.3333,"swMoveDown":0.6667,"swMoveDown2Idle":1.0,"swMoveUpToDown":0.6667,"swRh1":0.6667,"swRh2":0.6667,"swRh3":0.6667,"swRh4":0.6667,"swStart":0.7333,"swStart2Head":0.2667,"swStartG":0.6667,"swStartGUp":1.2,"swStartL":1.0,"swStartPara":0.6667,"swStartR":1.0,"swUp":1.0,"swUp2":1.3333,"swVert1":0.7667,"swVert2":0.7667,"swWallRunL":0.5333,"swWallRunR":0.5333,"toWall":0.6333,"turnL":0.2333,"turnR":0.2333,"ult":4.8333,"ultFinal":2.0,"ultHit1":0.0667,"ultHit2":0.0667,"ultHit3":0.0667,"ultHit4":0.0667,"ultHit5":0.0667,"ultHit6":0.0667,"ultPre":0.6667,"vault":1.0,"wGround":0.6,"wHopEnd":0.4,"wHopEndLoop":0.2,"wHopStart":0.2333,"wJump":0.6667,"wJumpEnter":0.2667,"wLeave":1.0,"wLeaveT":0.7667,"wOut":0.7667,"wPull":0.8,"wPullFail":0.3333,"wPullLoop":0.3333,"wPullOK":1.2,"wRoofDnRun":0.9333,"wRun2Walk":0.4333,"wRunRoofAir":0.9,"wRunRoofDown":0.5,"wRunRoofLand":0.7667,"wWalk2Run":0.6,"walk":1.0667,"wallIdle":2.0,"wallRoof":1.1333,"wallRun":0.5333,"wallWalk":0.8,"webTwist":0.9333,"z1":1.1333,"z1t2":1.1333,"z2":1.1333,"z3":1.3667,"zip2Cr":0.8667,"zip2Run":1.0333,"zipCast":0.7333,"zipCast2":0.2,"zipCastL":0.2,"zipCastL2":1.1333,"zipCastR":0.2,"zipFly":0.6667,"zipGyroL":0.7333,"zipGyroR":0.7333,"zipHand":1.7,"zipLand":0.7333,"zipRotL":0.7333,"zipRotR":0.7333,"zipStep":2.1333,"cIdle":1.0,"cRun":0.533,"cFloatIdle":2.0,"cHurtLie":1.067,"cCarriedUp":2.0,"cTalk":3.167,"airDash":1.4,"airDash2":1.4,"airFa1":1.5667,"airFa2":2.0333,"airFa3":1.6667,"airFa4":2.6,"airFa5":2.5,"airAtk1":1.1,"airAtk1e":1,"airAtk2":1.9667,"airAtk3":1.3,"airAtk4":0.8333,"airAtk5":1.5,"airFall":1.2,"airFall1":2.6667,"airFall2":1.2667,"airCtr2":1,"airCtrB":1.1667,"airGyro":2.5,"airE2":0.7,"crIdle":1.3333,"crZipL":0.2,"crZipR":0.2,"crZip2":0.2,"catGet":2.8333,"catShootS":0.5,"ctrRg2D":0.3333,"preCtBB":0.5333,"preCtBF":0.5333,"entKickE":1,"entStartK":0.4};
typeof globalThis<"u"&&(globalThis.__SPDUR=SPDUR);
/* ===== v6.3 TASM2 engine constants - MCSettings.xml/MCCombatSettings.xml
   1:1 port (Gameloft units are cm; x.01 -> m). Names kept verbatim. ===== */
var T2={scale:.01,walk:3.1,run:7.0,dash:18.0,dashAcc:3.0,dashPrepMs:2000,
 wall:{walk:11.0,run:12.0,walkToRunHoldMs:1500,roofUp:-23.0,outUp:-30.0,roofMove:1.0,toWall:.25,
  wallJumpG0:30.0,wallJumpGAcc:70.0,wallJumpGMax:40.0,outOfWallSpeed:5.0,outOfWallG:18.0},
 dock:{maxGrabDist:32.0,maxVerticalDist:10.0,toIdleMs:1200,preSpeed:40.0,idleSpeed:30.0,nearEndDist:1.0},
 swing:{silkLen:40.0,wholeCityMaxH:400,slowDown:.16,startAcc:.6,startAccRate:.5,speedMax:55.0,
  outSpeedMax:25.0,outGMin:40.0,outGMax:50.0,outGFall:30.0,swingAgainMs:50,airFront:.038,airStrafe:.08,
  clearPad:3.2,watchdog:2.0,reelRate:14.0,ropeMin:12.0,ropeMax:58.0},
 jump:{idleG:22.0,holdG:27.0,runG:24.0,diveG:40.0,fallMax:12.0,diveMax:30.0,inertial:100.0,
  inertialDash:130.0,dashMax:13.0,jumpMax:10.0,diveInertial:25.0,fallInertialF:1.0,fallInertialS:2.0},
 combat:{superAttackHp:90,landSearchRange:15.0,airSearchRange:30.0,landPriorLockDist:5.9,airPriorLockDist:10.0},
 blend:{idleMs:100}};
typeof globalThis<"u"&&(globalThis.__T2=T2);
/* ===== v6.5 graphml payload layer (dossier ch.12 Table 9 + Appendix C) =====
   Values [D] verbatim from MC.graphml f32 payloads; readings [I] per ch.12.
   Units: radii in meters; counter window read as frames@30fps; blends as
   fractions; StraightUp_1/2 = per-tier cm/s magnitudes (x.01 -> m/s^2 accel). */
var T2G={attachR:15.276948,attachRLo:15.148748,attachBlend:0.058212,attachBlendMove:0.057468,
 startBlendA:0.125,startBlendB:0.5,swingArc:2.0,
 ctrPreWindow:12.206299,ctrWindowS:12.206299/30,ctrNearR:15.276948,ctrFarR:15.148748,ctrSuperR:15.149765,ctrBackR:14.711762,
 landAirSplit:14.276948,landAirSplit2:14.276917,ctxLo:14.213244,ctxHi:14.958118,
 bossR1:48.825195,bossR2:55.815723,runBrake:59.614571,standToWall:100.0,
 flags:[8.0,32.0,-32.0,-128.0],airWallJudge:[-127.999992,8.0],climbToWall:-8.0,onWallToGround:-31.999998,sentinel:-1.0,
 stUp1:[-35.0,-38.0,-40.0,-42.0],stUp2:[-54.0,-58.0,-60.0,-62.0],stUpTier:0,stUpVmax:45.0,
 lodDistance:40,lodInSight:16,lodOutSight:64,
 webMax:8,webRegenMs:1100,webSkillMax:16,
 combo1:50,combo2:80,combo3:100,superDmgTier:0.5,finisherCombo:6,doubleTapS:0.32};
typeof globalThis<"u"&&(globalThis.__T2G=T2G);
var SP={mode:"ground",myaw:null,cy:null,cp:null,idleT:9,lean:0,leanPrev:null,
 sw:{attached:!1,anchor:new gE,rope:0,t:0,quitT:0,cool:0,fromGround:!1,side:0,kind:"basic",first:!0,groundAlt:!1,rhN:0,reelT:0,ropeTo:0,stuckT:0,surfH:0,refusN:0},
 zip:{on:!1,target:new gE,dir:new gE,t:0,endT:0,cool:0,kind:"short"},
 lmb:!1,rmb:!1,lmbT:0,shotCool:0,combo:0,comboT:9,attackT:0,shootT:0,chainB:0,atkKind:"",
 finT:0,finPrev:9,finCool:0,ultT:0,ultCool:0,ultHits:[0,0,0],
 superT:0,superTier:0,oneHit:0,webAmmo:8,webMax:8,webRegenT:0,
 dodgeT:0,dodgeDir:"B",dodgeAlt:!1,dodgeV:new gE,ctrT:0,ctrDir:"F",ctrPre:"B",ctrCool:0,ctrRg:!1,dodgeChain:0,
 sealT:0,finUsed:0,pullT:0,pullFailT:0,pullOK:!1,pullDir:new gE,idleFxT:3,fxAlt:!1,gfiSet:!1,ultAlt:!1,catAirQ:0,catShootQ:0,landT:0,landRoll:!1,landDive:!1,landFloat:0,swVert:!1,swVertAlt:!1,skillT:0,skillKind:"",skillHits:[],skillCool:0,skillAlt:!1,highJump:!1,swRecT:0,fxN:0,airAtkT:0,airStage:0,airAlt:!1,airCool:0,dodgeSpT:0,carryT:0,
 stUpT:0,stUpStage:0,airTapT:0,crouch:!1,sealKind:"",ovQ:[],
 jumpBuf:0,jumpT:9,airT:9,groundedT:9,landVy:0,dive:!1,diveLand:!1,swDown:!1,
 moveT:9,stoppedT:9,speedPrev:0,ov:null,ovT:0,ovCool:0,ovTs:1,shotEvt:[],prevB:!0,prevVy:0,webCastT:0,
 spDn:0,vaultCool:0,swOutT:0,swOutG:46,wallJumpT:9,outWallT:0,dashT:0,holdJump:!1,runJump:!1,dashLaunch:!1,
 wall:{on:!1,mode:"crawl",n:new gE,up:new gE,right:new gE,runDir:1,t:0,cool:0,charge:0,mvT:0,mantleT:0,climbT:0,climbN:0,top:new gE}};
function __spActive(){return m===27&&J==="play"&&!ZA.dead}
function __spCy(){return SP.cy==null?V:SP.cy}
function __spCp(){return SP.cp==null?BA:SP.cp}
function __spLookMark(){SP.idleT=0}
function __spCamYaw(){return __spCy()}
function __spCamPitch(){return __spCp()}
function __spCamSide(){return .52+QD(SP.lean,-1,1)*.3}
function __spOv(QA,TA,UA){let JB=SP,TS=UA||1;JB.ov=QA,JB.ovT=(SPDUR[QA]||TA||.5)/TS,JB.ovCool=JB.ovT+.28}
function __spDetach(QA){let TA=SP;if(!TA.sw.attached)return;
 TA.sw.attached=!1,TA.sw.quitT=SPDUR.swEnd||.42,TA.sw.cool=.26,TA.sw.reelT=0,TA.sw.stuckT=0;
 if(QA&&!b){k.length()>T2.swing.outSpeedMax&&k.setLength(T2.swing.outSpeedMax),TA.swOutT=2.5,TA.swOutG=T2.swing.outGMin+Math.random()*(T2.swing.outGMax-T2.swing.outGMin);
  let JB=new gE().copy(T).addScaledVector(QE,1.05).sub(TA.sw.anchor).normalize();
  JB.y<0?(k.multiplyScalar(1.09),k.y+=3.4):k.y+=1.2}}
function __spOutOv(){let QA=k.length();return +H("KeyS")&&!+H("KeyW")&&QA>4?"ovOutBack":k.y>7?(QA<22?"ovOutP1":QA<30?"ovOutP2":QA<38?"ovOutP3":"ovOutP4"):QA<18?"ovOut1":QA<26?"ovOut2":QA<34?"ovOut3":Math.random()<.5?"swHead2Out":"ovOut4"}
function __spZipCancel(){let QA=SP;QA.zip.endK=Math.hypot(k.x,k.z)>7.5?"run":"crouch",QA.zip.on=!1,QA.zip.cool=.35}
function __spZipKind(QA,TA){let JB=QA.x*Math.cos(__spCy())-QA.z*Math.sin(__spCy());
 if(QA.y>.55)return"twohands";if(JB>.45)return"right";if(JB<-.45)return"left";return TA<20?"short":"long"}
function __spZipCast(){let QA=SP;if(QA.zip.cool>0||QA.sw.attached||QA.zip.on)return;
 QA.wall.on&&__spWallOff();
 let TA=uQ(),JB=og(__spCy(),__spCp()),zQ=Eg(TA,JB,62,.3,!1,!0);
 if(zQ&&zQ.point.y>TA.y-30){QA.zip.on=!0,QA.zip.t=0,QA.zip.endT=0,QA.swOutT=0,QA.zip.target.copy(zQ.point),QA.zip.dir.copy(zQ.point).sub(TA).normalize(),QA.zip.kind=__spZipKind(QA.zip.dir,TA.distanceTo(zQ.point)),QA.sw.quitT=0,gQ("Web zip",.7)}
 else QA.zip.cool=.3}
function __spWebShot(){let QA=SP;if(QA.shotCool>0)return;
 if(QA.webAmmo<=0){gQ("Web fluid   /   regenerating",.7),e.click();return}
 QA.webAmmo--,QA.shotCool=.42,QA.shootT=(SPDUR.shoot||1.1667)+(SPDUR.shootEnd||.5),b&&QA.attackT<=0&&QA.ovCool<=0&&__spOv("farIn",.3,1.4);
 let TA=uQ(),JB=og(__spCy(),__spCp()),zQ=Eg(TA,JB,46,.5,!1,!0);
 let FQ=zQ?zQ.point:new gE().copy(TA).addScaledVector(JB,46);
 QA.shotEvt.push({from:TA.clone().addScaledVector(JB,.55),to:FQ.clone(),stick:!!zQ});
 if(zQ){let LQ=zQ.point,Lt=24*LA.damage;
  ZA.incidents&&ZA.incidents.area(LQ,2.3,Lt,JB,"web"),s.hit(LQ,JB,1.2,!0),e.impact(!1)}e.click()}
function __spComboHit(QA,TA){let JB=og(__spCy(),0),zQ=new gE().copy(uQ()).addScaledVector(JB,1.5);
 let DMG=TA==="b"?[26,28,30,33,40]:[30,33,36,40,45,58],mx=TA==="b"?5:6;
 let FQ=(QA||1)>=mx?3.05:2.35;
 let LQ=__spStrike(DMG[Math.min(mx,Math.max(1,QA||1))-1]);
 SP.superT+=1,__spSuperSync();
 ZA.incidents&&ZA.incidents.area(zQ,FQ,LQ,JB,"melee"),s.hit(zQ,JB,1.3,!0),e.combat("hit"),sA=Math.max(sA,(QA||1)>=mx-1?.11:.045)}
/* v6.5 Super Status (dossier ch.10/13): tiers at 50/80/100 combo hits, damage
   per tier, one-hit on crossing, persists through damage until Spidey is down */
function __spStrike(QA){let TA=SP,d=QA*LA.damage*(1+T2G.superDmgTier*TA.superTier);
 if(TA.oneHit){d*=10,TA.oneHit=0,gQ("One-hit   /   combo reward",.8)}return d}
function __spSuperTier(){let s=SP.superT;return s>=T2G.combo3?3:s>=T2G.combo2?2:s>=T2G.combo1?1:0}
function __spSuperSync(){let TA=SP,nt=__spSuperTier();
 nt>TA.superTier&&(TA.oneHit=1,gQ("Super Status   /   tier "+nt,1));
 nt<TA.superTier&&(TA.oneHit=0),TA.superTier=nt}
function __spFinisher(){let TA=SP,D=SPDUR||{};TA.finT=((D.fin1||3.27)+(D.fin1t2||3.4)+(D.fin2||2.17)+(D.fin3||1.87))/.95,TA.finPrev=9,TA.finCool=6,TA.combo=0,TA.attackT=TA.finT,TA.moveT=0,TA.finUsed=1,gQ("Finisher",.9)}
function __spFinPulse(){let QA=SP,TA=og(__spCy(),0),JB=new gE().copy(T).addScaledVector(TA,2.3);
 ZA.incidents&&ZA.incidents.area(JB,3.5,__spStrike(96),TA,"finisher"),s.hit(JB,TA,1.8,!0),
 i.wave(JB,4.4),e.impact(!1),sA=Math.max(sA,.13),QA.combo=0,QA.superT+=1,__spSuperSync()}
function __spUltimate(){let TA=SP,D=SPDUR||{},dz4=(D.z3||1.37)/1.12,dz3=(D.z2||1.13)/1.12,dz2=(D.z1t2||1.13)/1.12,dz1=(D.z1||1.13)/1.12,du=(D.ult||4.83)/1.24,dp=(D.ultPre||.67)/1.24;TA.ultT=dp+du+dz1+dz2+dz3+dz4,TA.ultCool=15,TA.attackT=TA.ultT,TA.ultHits=[dz4,dz3+dz4,dz2+dz3+dz4],TA.moveT=0,TA.ultAlt=!TA.ultAlt,gQ("Ultimate web-strike",1.1),e.click()}
function __spUltPulse(QA){let TA=SP,JB=og(__spCy(),0),zQ=new gE().copy(T).addScaledVector(JB,3.4);
 ZA.incidents&&ZA.incidents.area(zQ,4.4,__spStrike(47),JB,"ultimate"),s.hit(zQ,JB,1.9,!0),
 i.wave(zQ,4.2),e.combat("hit"),sA=Math.max(sA,.09),TA.superT+=1,__spSuperSync();
 for(let FQ=0;FQ<4;FQ++){let LQ=FQ*1.5708+QA*.8,Lt=zQ.clone().add(new gE(Math.cos(LQ)*3.2,1.7+Math.sin(LQ*2)*.9,Math.sin(LQ)*3.2));
  TA.shotEvt.push({from:uQ().clone().addScaledVector(JB,.6),to:Lt,stick:!1})}}
function __spDodge(){let TA=SP,fw=+H("KeyW")-H("KeyS"),sd=+H("KeyD")-H("KeyA"),cy=__spCy();
 let GD=og(cy,0).multiplyScalar(fw).addScaledVector(dB,sd);
 GD.lengthSq()>.02?GD.normalize():GD.copy(dB).multiplyScalar(-1);
 TA.dodgeT=.52,TA.dodgeV.copy(GD).multiplyScalar(9.6);
 {let hs=Math.hypot(k.x,k.z);
  TA.dodgeDir=fw<0||!fw&&!sd?(TA.dodgeAlt=!TA.dodgeAlt,TA.dodgeAlt?"A":"B"):fw>0?"F":hs>6?(Math.random()<.5?"QL":"QR"):sd<0?"L":"R"}
 TA.dodgeChain=(TA.dodgeDir==="B"||TA.dodgeDir==="A")?TA.dodgeChain+1:0,
 TA.chainB=(TA.chainB%3)+1,
 k.x=GD.x*9.6,k.z=GD.z*9.6,k.y=Math.max(k.y,1.3),TA.moveT=0,TA.stoppedT=0,
 Math.random()<.18&&(TA.dodgeSpT=SPDUR.eleDodG||.9,TA.dodgeT=Math.max(TA.dodgeT,TA.dodgeSpT),TA.dodgeDir="G")}
function __spCounter(){let TA=SP,JB=og(__spCy(),0),zQ=new gE().copy(T).addScaledVector(JB,1.9);
 /* v6.5 dossier ch.6.3/12.4: near/far counter variant by aim distance (Table 9
    radii 15.276948 near / 15.148748 far [D]); pre-counter variant by dodge pattern */
 let aim=Eg(uQ(),og(__spCy(),__spCp()),T2G.bossR2,.5,!1,!0),aimD=aim?aim.distance:T2G.ctrBackR;
 TA.ctrPre=TA.dodgeDir==="L"?"BL":TA.dodgeDir==="R"?"BR":TA.dodgeDir==="F"?"BF":TA.dodgeChain>=2?"BB":"B",
 TA.ctrDir=aimD>T2G.ctrNearR?(TA.dodgeDir==="L"?"LRg":TA.dodgeDir==="R"?"RRg":TA.dodgeDir==="F"?"FrRg":"BkRg"):TA.dodgeDir==="G"?"B":TA.dodgeDir,
 TA.ctrRg=aimD>T2G.ctrNearR,
 TA.ctrPreD=SPDUR["preCt"+TA.ctrPre]||.53,TA.ctrT=TA.ctrPreD+(SPDUR["ctr"+TA.ctrDir]||1.1)+(TA.ctrRg?SPDUR.ctrRg2D||.3333:0),
 TA.dodgeT=0,TA.ctrCool=1.3,TA.attackT=TA.ctrT,TA.combo=0,TA.moveT=0,TA.superT+=1,__spSuperSync();
 ZA.incidents&&ZA.incidents.area(zQ,2.9,__spStrike(54),JB,"counter"),s.hit(zQ,JB,1.5,!0),
 e.combat("hit"),sA=Math.max(sA,.08),gQ("Counter",.7)}
/* v6.5 seal variant picked by target position (dossier ch.6.4 ChoiceSealEnemy):
   wall behind -> shoot-to-wall/on-wall, ground by distance (long-kick/jump-to/plain),
   Super Status hold = super seal */
function __spSeal(){let TA=SP,D=SPDUR||{};
 let aim=Eg(uQ(),og(__spCy(),__spCp()),T2G.attachR,.5,!1,!0);
 if(TA.superTier>0)TA.sealKind="sealHold";
 else if(aim&&aim.normal&&aim.normal.y<.5)TA.sealKind=aim.distance<8?"sealW2":"sealW1";
 else if(!aim||aim.distance>6)TA.sealKind="seal1";
 else TA.sealKind=aim.distance>3?"seal2":"seal3";
 TA.sealT=D[TA.sealKind]||.9,TA.attackT=TA.sealT,TA.moveT=0,gQ("Seal   /   "+TA.sealKind,.7)}
function __spWallOff(){let TA=SP;TA.wall.on=!1,TA.wall.cool=.42,TA.wall.charge=0,TA.wall.mvT=0,TA.spDn=0}
function __spWallBasis(){let QA=SP.wall;QA.up.set(0,1,0).addScaledVector(QA.n,-QA.n.y),QA.up.lengthSq()>1e-5&&QA.up.normalize(),
 QA.right.set(QA.up.y*QA.n.z-QA.up.z*QA.n.y,QA.up.z*QA.n.x-QA.up.x*QA.n.z,QA.up.x*QA.n.y-QA.up.y*QA.n.x).normalize()}
function __spWallJump(){let TA=SP,QA=TA.wall,JB=QA.n.clone().multiplyScalar(9.6);JB.y=Math.max(JB.y,8.7),JB.addScaledVector(QA.right,(+H("KeyD")-H("KeyA"))*5.5);
 k.copy(JB),b=!1,TA.airT=0,TA.wallJumpT=0,TA.swOutT=0,TA.outWallT=0,__spWallOff(),__spOv("wJump",.5,.95),i.scuff(T.clone(),QA.n),sA=Math.max(sA,.05)}
function __spCatapult(){let TA=SP,QA=TA.wall,zQ=QA.charge;
 let GD=QA.n.clone().multiplyScalar(.5).addScaledVector(QE,.86).normalize();
 k.copy(GD).multiplyScalar(20.5+14.5*zQ),b=!1,TA.airT=0,TA.dive=!1;
 __spWallOff(),__spOv("catShootS",.5,1),TA.catShootQ=.55,TA.catAirQ=1.2,i.scuff(T.clone(),QA.n),e.impact(!1),
 sA=Math.max(sA,.07+.05*zQ),gQ("Catapult   /   "+Math.round(20.5+14.5*zQ)+" m/s",.9)}
function __spVault(){let TA=SP,cy=__spCy(),GD=og(cy,0);
 let pg=Eg(T.clone().addScaledVector(QE,.95),GD,1.4,.4,!1,!0);
 if(!pg)return;
 let wE=pg.point.clone().addScaledVector(GD,-.06);wE.y=T.y+.32;
 let Xr=Eg(wE,QE,2.3,.32,!1,!0),De=Xr?.32+Xr.distance:0;
 if(De<.45||De>1.5)return;
 let ww=wE.clone();ww.y=T.y+De+.75;
 if(Eg(ww,GD,1.6,.3,!1,!0))return;
 k.copy(GD).multiplyScalar(Math.max(k.length(),9.6)),
 k.y=QD(Math.sqrt(68*(De+.35)),6.2,10.8),b=!1,TA.airT=0,TA.vaultCool=.8,TA.moveT=0,e.click();
 let br=+H("KeyD")-H("KeyA");
 De>.95?__spOv(["pkCar1","pkCar2","pkCar3"][Math.random()*3|0],.8,1.35):
  De<.75?__spOv(br>0?"hurdleR":br<0?"hurdleL":Math.random()<.5?"hop":"hopL",.62,1.7):
  __spOv(Math.random()<.5?"vault":"runClimb",.85,1.15)}
function __spSkill(QA){let TA=SP;
 if(!b||TA.skillT>0||TA.attackT>0||TA.finT>0||TA.ultT>0||TA.ctrT>0||TA.dodgeT>0||TA.skillCool>0||TA.sw.attached||TA.zip.on||TA.wall.on)return;
 /* v6.5 dossier ch.10: heavy tier (heavy1_d7 chain) is Super Status only */
 if(QA==="KeyX"&&__spSuperTier()<=0){gQ("UI_Need_Skill   /   Super Status",1.1),e.click();return}
 TA.skillAlt=!TA.skillAlt,
 TA.skillKind=QA==="KeyX"?"Heavy":QA==="KeyU"?"Range":QA==="KeyJ"?"Float":QA==="KeyK"?"Rush":QA==="KeyL"?"Twist":"Clap";
 TA.skillKind==="Range"&&(TA.webMax=T2G.webSkillMax);
 {let D=SPDUR||{},L2=TA.skillKind==="Heavy"?[D.heavyA3t1||2.27,D.heavy1t2||1.87,D.heavy||2.23]:TA.skillKind==="Range"?[D.skillR||.97,TA.skillAlt?D.range3||1.8:D.skillR2||1.33]:TA.skillKind==="Float"?[D.launcherS||1.13,D.launcher||1.5,D.skillF||2.17]:TA.skillKind==="Rush"?[D.skill1||1.2,D.skill2||2,TA.skillAlt?D.skill2c||.3:D.skill2b||.37]:TA.skillKind==="Twist"?[D.webTwist||.93]:[D.clap1||1.1,D.clap2||1.37];
  TA.skillT=L2.reduce((a,c)=>a+c,0),
  TA.skillHits=TA.skillKind==="Twist"?[L2[0]*.45]:TA.skillKind==="Rush"?[L2[1]+L2[2],L2[2]]:[L2[L2.length-1]]}
 TA.skillCool=TA.skillT+2.2,TA.attackT=TA.skillT,TA.moveT=0,TA.combo=0,TA.comboT=0,
 gQ("Skill   /   "+TA.skillKind,.7),e.click()}
function __spKey(QA,TA){
 if(TA==="Space"){QA.preventDefault();
  let JB=SP;
  if(JB.wall.on){QA.repeat||(JB.spDn=1e-4);return !0}
  if(JB.sw.attached){H("KeyS")?(__spDetach(!1),__spOv("ovAirDive",.5,1),k.y=Math.min(k.y,-6)):(__spDetach(!0),k.length()>16?__spOv("ovAirJump",.5):k.length()<7&&__spOv("swIdleJump",.6,1.1));return !0}
  if(!b&&!JB.zip.on&&!JB.dive&&!JB.sw.attached){
   /* v6.5 dossier ch.4/10: double-tap JUMP in the air = StraightUp pull-up,
      upgrade tiers raise height (StraightUp_1/2 per-tier magnitudes) */
   if(JB.stUpT<=0){
    if(JB.airTapT>0){JB.airTapT=0,JB.stUpT=SPDUR.swVert1||.77,JB.stUpStage=1,TA.moveT=0,gQ("Straight up   /   tier "+(T2G.stUpTier|0),.7)}
    else JB.airTapT=T2G.doubleTapS}
   return !0}
  if(b)JB.jumpBuf=.3;
  return !0}
 if(TA==="KeyE"){let JB=SP;
  if(JB.wall.on){let zE=JB.wall.charge>.04;__spWallOff(),k.copy(JB.wall.n).multiplyScalar(-T2.wall.outOfWallSpeed),JB.outWallT=1,__spOv(zE?"catCance":"wLeaveT",zE?.5:.4,zE?1.1:1.2);return !0}
  if(JB.sw.attached){__spDetach(!1),JB.dive=!0;
   let zQ=+H("KeyD")-H("KeyA");
   __spOv(zQ>0?"ovQuitFR":zQ<0?"ovQuitFL":k.y<-3?"ovOutDive":"ovQuit",zQ?.55:.4)}
  return !0}
 if(TA==="KeyC"){let JB=SP;
  if(!QA.repeat&&JB.attackT<=0&&!JB.sw.attached&&!JB.zip.on&&!JB.wall.on&&JB.finT<=0&&JB.ultT<=0&&JB.ctrT<=0){
   if(b){JB.dodgeT>0&&JB.dodgeT<.46&&JB.ctrCool<=0?__spCounter():JB.dodgeT<=0&&__spDodge()}
   else if(JB.dodgeT<=0&&!JB.sw.attached){let zQ2=+H("KeyD")-H("KeyA");
    if(zQ2===0){JB.dodgeT=SPDUR.airCtr||.87,JB.dodgeDir="A",__spOv("airCtr",.4,1),k.y=Math.max(k.y,2.6)}
    else{JB.dodgeT=SPDUR[zQ2<0?"airDodL":"airDodR"]||.5,JB.dodgeDir="A",__spOv(zQ2>0?"airDodR":"airDodL",.5,1),
     k.x+=dB.x*(zQ2>=0?8.5:-8.5),k.z+=dB.z*(zQ2>=0?8.5:-8.5),k.y=Math.max(k.y,2.2)}
    JB.airAtkT=0,JB.airStage=0}}
  return !0}
 if(TA==="KeyZ"){let JB=SP;
  /* v6.5 dossier ch.10: heavy/ultimate tier is Super Status only */
  if(!QA.repeat&&__spSuperTier()>0&&JB.ultCool<=0&&JB.attackT<=0&&!JB.sw.attached&&!JB.zip.on&&!JB.wall.on&&JB.finT<=0&&JB.dodgeT<=0&&JB.ctrT<=0){
   __spUltimate()}
  else if(!QA.repeat&&__spSuperTier()<=0)gQ("UI_Need_Skill   /   Super Status",1.1);
  return !0}
 if(TA==="KeyQ"){__spWebShot();return !0}
 if(TA==="KeyF"){let JB=SP;
  if(!b&&!JB.sw.attached&&!JB.zip.on&&!JB.wall.on&&!JB.dive&&JB.finT<=0&&JB.ultT<=0&&JB.ctrT<=0&&JB.skillT<=0&&JB.dodgeT<=0&&JB.ctrT<=0&&JB.attackT<=0&&JB.airCool<=0){
   /* v6.5 fb ladder fb1->fb3->fb4->fb5->fb6 (ch.9) then MCAerialCombo attack01..05 + stormpunch_end */
   let D=SPDUR||{},seg=[D.airE||.3333,D.airA1||1.4333,D.airA4||1.5333,D.airA5||1.5333,D.airAtk1||1.1,D.airAtk2||1.9667,D.airAtk3||1.3,D.airAtk4||.8333,D.airAtk5||1.5];
   if(JB.airAtkT<=0){JB.airStage=0,JB.airAlt=!JB.airAlt}
   let fN=JB.airAlt?(D.airB1||1)+(D.airB1b||.47):(D.airA6||1.47)+(D.airA6b||.47),ke=D.airAtk1e||1;
   if(JB.airAtkT<=0)JB.airAtkT=seg[0]+fN+ke,TA.moveT=0;
   else if(JB.airStage<9){JB.airStage++;
    let rem=fN+ke;for(let zY=JB.airStage;zY<9;zY++)rem+=seg[zY];
    JB.airAtkT=rem}
   TA.airCool=.14}
  else if(b&&JB.attackT<=0&&JB.zip.on===!1&&JB.sw.attached===!1&&JB.finT<=0&&JB.ultT<=0&&JB.dodgeT<=0&&JB.ctrT<=0&&JB.wall.on===!1){
   if(JB.combo>=T2G.finisherCombo&&JB.comboT<1.4&&JB.finCool<=0)__spFinisher();
   else{
    /* v6.5 dossier ch.6.1: MCFarToTarget -> far_attack when the target is distant */
    if(JB.combo<=0){let fa=Eg(uQ(),og(__spCy(),__spCp()),30,.5,!1,!0);
     if(fa&&fa.distance>T2G.ctxHi){__spOv("farIn",.4,1.2),JB.attackT=SPDUR.farAtk||1.1667,JB.atkKind="far",JB.comboT=0,TA.moveT=0,e.click();return !0}}
    JB.combo===1&&Math.hypot(k.x,k.z)>7&&__spOv(Math.random()<.45?"entKick":(+H("KeyD")-H("KeyA"))>0?"sw2AtkR":(+H("KeyD")-H("KeyA"))<0?"sw2AtkL":"sw2AtkB",.45,1.2),
    JB.combo===1&&Math.hypot(k.x,k.z)<=3&&(Math.random()<.4?__spOv("punchA1",.45,1.15):(__spOv("entStart",.45,1.15),JB.ovQ.push({k:"entStartK",ts:1.1},{k:"entKick",ts:1},{k:"entKickE",ts:1}))),
    JB.combo=JB.combo>=(JB.chainB>0?5:T2G.finisherCombo)?1:JB.combo+1,
    JB.combo===4&&Math.random()<.6&&__spOv(["spFist","spShield","spFist2"][Math.random()*3|0],.55,1.1),
    JB.combo===5&&Math.random()<.45&&__spOv("kickA2t3",.55,1.1),
    JB.combo===6&&__spOv(Math.random()<.5?"blow":"kickA3t4",.6,1.05),
    JB.attackT=JB.chainB>0?[.75,.5,.5,.5,.9][JB.combo-1]||.6:(SPDUR[["c1","c3","c4","c5","c6","c7"][JB.combo-1]]||.8)*.85,
    JB.comboT=0,__spComboHit(JB.combo,JB.chainB>0?"b":"a")}}
  return !0}
 if(TA==="KeyV"){let JB=SP;
  if(!QA.repeat&&JB.pullT<=0&&JB.pullFailT<=0&&!JB.sw.attached&&!JB.zip.on&&!JB.wall.on&&JB.finT<=0&&JB.ultT<=0&&JB.attackT<=0&&JB.ctrT<=0&&JB.dodgeT<=0){
   let pg=uQ(),GD=og(__spCy(),__spCp()),Xr=Eg(pg,GD,26,.5,!1,!0);
   if(Xr){JB.pullT=SPDUR.wPull||.8,JB.pullDir.copy(Xr.point).sub(pg).normalize(),JB.pullOK=Xr.distance>4.5,
    k.addScaledVector(JB.pullDir,JB.pullOK?12:2),b&&(k.y=Math.max(k.y,4.5),b=!1,TA.airT=0)}
   else JB.pullFailT=SPDUR.wPullFail||.33}
  return !0}
 if(TA==="KeyX"||TA==="KeyU"||TA==="KeyJ"||TA==="KeyK"||TA==="KeyL"||TA==="KeyT"){__spSkill(TA);return !0}
 if(TA==="ControlLeft"||TA==="ControlRight"){let JB=SP;
  /* v6.5 crouch stance (dossier ch.8: five crouch_* clips, stealth-adjacent) */
  if(!QA.repeat&&b&&!JB.sw.attached&&!JB.zip.on&&!JB.wall.on&&JB.attackT<=0&&JB.finT<=0&&JB.ultT<=0&&JB.ctrT<=0&&JB.dodgeT<=0){
   JB.crouch=!JB.crouch,JB.moveT=0}
  return !0}
 if(TA==="Digit5"||TA==="Digit6"||TA==="Tab")return !0;
 return !1}
function __spKeyUp(QA){let TA=SP;
 if(QA==="Space"&&TA.spDn>0){TA.spDn=0;
  TA.wall.on&&(TA.wall.charge>.04?__spCatapult():__spWallJump())}}
function __spMouse(QA,TA){
 if(QA===0){let JB=SP;
  if(JB.lmb=!!TA,TA)JB.lmbT=0,__spZipCancel();
  else{if(JB.sw.attached){__spOv(__spOutOv(),.5),__spDetach(!0)}
   else if(JB.lmbT<.26&&b&&JB.shotCool<=0&&JB.mode==="ground")__spWebShot()}}
 else if(QA===2){if(SP.rmb=!!TA,TA)__spZipCast();else SP.zip.on&&__spZipCancel()}}
function __spStance(){let QA=SP;
 return QA.wall.on?(QA.wall.charge>.04?"Catapult":QA.wall.mode==="run"?"Wall run":"Wall crawl"):
  QA.ultT>0?"Ultimate":QA.finT>0?"Finisher":QA.ctrT>0?"Counter":QA.dodgeT>0?"Dodge":
  QA.skillT>0?"Skill   /   "+QA.skillKind:QA.superTier>0?"Super x"+QA.superTier:QA.sw.attached?"Web swing":QA.zip.on?"Web zip":QA.attackT>0?"Combo":QA.crouch?"Crouch":!b?QA.dive?"Dive":"Airborne":H("ShiftLeft","ShiftRight")?"Sprint":"Ground"}
function __spState(){let QA=SP,TA=QA.shotEvt;QA.shotEvt=[];
 return{pos:T,vel:k,anchor:QA.sw.anchor,side:QA.sw.side,ropeOn:QA.sw.attached,
  mode:QA.mode,sw:{t:QA.sw.t,fromGround:QA.sw.fromGround,quitT:QA.sw.quitT,attached:QA.sw.attached,kind:QA.sw.kind,startD:+(QA.sw.startD||0).toFixed(3)},
  zip:{t:QA.zip.t,endT:QA.zip.endT,on:QA.zip.on,kind:QA.zip.kind,endK:QA.zip.endK},dive:QA.dive,diveLand:QA.diveLand,swDown:QA.swDown,
  jumpT:QA.jumpT,airT:QA.airT,groundedT:QA.groundedT,landVy:QA.landVy,
  moveT:QA.moveT,stoppedT:QA.stoppedT,speedPrev:QA.speedPrev,
  attackT:QA.attackT,combo:QA.combo,comboT:QA.comboT,chainB:QA.chainB,shootT:QA.shootT,ov:QA.ov,ovT:QA.ovT,ovTs:QA.ovTs,
  wall:{on:QA.wall.on,mode:QA.wall.mode,charge:+QA.wall.charge.toFixed(2),chargeStart:QA.wall.chargeStart||0,mvT:QA.wall.mvT,mantleT:QA.wall.mantleT,climbT:+QA.wall.climbT.toFixed(2),climbN:QA.wall.climbN,
   n:{x:+QA.wall.n.x.toFixed(2),y:+QA.wall.n.y.toFixed(2),z:+QA.wall.n.z.toFixed(2)}},
  dodge:{t:QA.dodgeT,dir:QA.dodgeDir,alt:QA.dodgeDir==="A"},ctrT:QA.ctrT,ctrDir:QA.ctrDir,ctrPre:QA.ctrPre,ctrRg:QA.ctrRg,finT:QA.finT,ultT:QA.ultT,ultAlt:QA.ultAlt,airAtkT:+Math.max(0,QA.airAtkT).toFixed(3),airAlt:QA.airAlt,dodgeSpT:+QA.dodgeSpT.toFixed(3),
 sealT:QA.sealT,sealKind:QA.sealKind,landT:+QA.landT.toFixed(3),landRoll:QA.landRoll,landDive:QA.landDive,landFloat:QA.landFloat,highJump:QA.highJump,skillT:QA.skillT,skillKind:QA.skillKind,skillAlt:QA.skillAlt,swRecT:+QA.swRecT.toFixed(2),vyPrev:+QA.prevVy.toFixed(2),pullT:QA.pullT,pullFailT:QA.pullFailT,hSpd:Math.hypot(k.x,k.z),swVert:QA.swVert,swVertAlt:QA.swVertAlt,swDownT:+(QA.swDownT||0).toFixed(2),ctrPreD:+(QA.ctrPreD||0).toFixed(3),
 stUpT:+QA.stUpT.toFixed(2),stUpStage:QA.stUpStage,crouch:QA.crouch,atkKind:QA.atkKind,superTier:QA.superTier,superT:QA.superT,oneHit:QA.oneHit,webAmmo:QA.webAmmo,
  grounded:b,vy:k.y,speed:k.length(),yaw:V,myaw:QA.myaw,shotEvt:TA}}
/* --- Spider-Man camera tuning, consumed by the shared boom in Ce() --- */
function __spCamFov(){let QA=SP,TA=k.length(),JB=55.5+Math.min(13,TA*.16);
 QA.sw.attached&&(JB+=4.5),QA.zip.on&&(JB+=3.5),!b&&QA.dive&&(JB+=7),
 QA.wall.on&&(JB+=QA.wall.mode==="run"?6.5:2.5),QA.ultT>0&&(JB+=6),QA.finT>0&&(JB+=4.5);
 return JB}
function __spCamBoom(){let QA=SP,TA=k.length();
 if(QA.wall.on)return QA.wall.mode==="run"?5.2:QA.wall.charge>.04?4.9:4.25;
 if(QA.ultT>0)return 5;
 if(QA.finT>0)return 4.7;
 if(QA.sw.attached)return 4.55+Math.min(1.25,TA*.028);
 if(QA.zip.on)return 4.15;
 if(!b)return QA.dive?5.25:4.4;
 return (H("ShiftLeft","ShiftRight")?4.05:3.6)+Math.min(.4,TA*.02)}
function __spStep(QA){QA=Math.min(Math.max(QA,0),.05);
 let TA=SP,fwIn=HA.forward||XI.forward||+H("KeyW")-H("KeyS"),sdIn=HA.side||XI.side||+H("KeyD")-H("KeyA"),JB=H("KeyE"),zQ=H("ShiftLeft","ShiftRight");
 // --- swingverse camera: the drawn basis (cy/cp) eases toward the mouse
 //     intent (V/BA); keys never write the intent, movement/aim are drawn ---
 TA.cy==null&&(TA.cy=V),TA.cp==null&&(TA.cp=BA),TA.leanPrev==null&&(TA.leanPrev=TA.cy);
 TA.idleT+=QA;
 {let oG=1-Math.exp(-QA*(b&&!TA.sw.attached&&!TA.wall.on?25:15));
  TA.cy+=Math.atan2(Math.sin(V-TA.cy),Math.cos(V-TA.cy))*oG;
  TA.cp+=(BA-TA.cp)*oG}
 // free coast assist: the eye drifts behind the travel only while the hand
 // left the view alone (idleT) and the pace is high; a mouse move resets it
 if(TA.idleT>.55){let _A=Math.hypot(k.x,k.z),GQ2=null;
  (TA.sw.attached||TA.zip.on||!b)&&_A>4.5?GQ2=Math.atan2(-k.x,-k.z):
   b&&_A>6&&fwIn>0&&(GQ2=Math.atan2(-k.x,-k.z));
  if(GQ2!=null&&(!b||Math.cos(GQ2-TA.cy)>.35)){
   let Dv=Math.atan2(Math.sin(GQ2-TA.cy),Math.cos(GQ2-TA.cy));
   TA.cy+=QD(Dv*1.85,-1.42,1.42)*XA.smoothstep(TA.idleT,.56,1.45)*XA.smoothstep(_A,5,15)*QA}}
 {let ww=QA>1e-5?Math.atan2(Math.sin(TA.cy-TA.leanPrev),Math.cos(TA.cy-TA.leanPrev))/QA:0;
  TA.leanPrev=TA.cy,TA.lean=Og(TA.lean,QD(ww*.28,-1,1),8,QA)}
 // camera boom basis follows the DRAWN view exactly
 WB.copy(og(__spCy(),__spCp())),dB.set(Math.cos(__spCy()),0,-Math.sin(__spCy()));
 TA.sw.cool-=QA,TA.zip.cool-=QA,TA.shotCool-=QA,TA.attackT-=QA,TA.shootT-=QA,TA.jumpBuf-=QA,TA.jumpT+=QA,TA.airT+=QA,TA.groundedT+=QA,TA.lmbT+=QA,TA.sw.quitT-=QA,TA.zip.endT-=QA,TA.webCastT-=QA,TA.comboT+=QA,TA.ovT-=QA,TA.ovCool-=QA,
 TA.finT-=QA,TA.finCool-=QA,TA.ultT-=QA,TA.ultCool-=QA,TA.dodgeT-=QA,TA.ctrT-=QA,TA.ctrCool-=QA,TA.vaultCool-=QA,TA.skillT-=QA,TA.skillCool-=QA,
 TA.landT-=QA,TA.sealT-=QA,TA.pullT-=QA,TA.pullFailT-=QA,TA.catAirQ-=QA,TA.catShootQ-=QA,TA.airAtkT-=QA,TA.airCool-=QA,TA.dodgeSpT-=QA,TA.swOutT-=QA,TA.outWallT-=QA,TA.wallJumpT+=QA,TA.stUpT-=QA,TA.airTapT-=QA;
 TA.landT<=0&&TA.landT>-QA&&(TA.highJump=!1,TA.landFloat=0);
 TA.stUpT<=0&&TA.stUpT>-QA&&(TA.stUpStage===1?(T2G.stUpTier>0?(TA.stUpStage=2,TA.stUpT=SPDUR.swVert2||.77):(TA.stUpStage=0)):TA.stUpStage=0);
 TA.attackT<=0&&TA.atkKind==="far"&&(TA.atkKind="");
 /* v6.5 Super Status sync: tiers 50/80/100, one-hit on crossing (ch.13) */
 __spSuperSync();
 /* v6.5 web fluid regen (Web_Shoot_Restrict gate, ch.10) */
 if(TA.webAmmo<TA.webMax){TA.webRegenT+=QA;TA.webRegenT>=T2G.webRegenMs/1e3&&(TA.webAmmo++,TA.webRegenT=0)}else TA.webRegenT=0;
 /* v6.5 overlay follow-up queue (entry flourishes, catapult chain) */
 if(TA.ovT<=0&&TA.ovQ.length){let ovq=TA.ovQ.shift();__spOv(ovq.k,.45,ovq.ts||1)}
 TA.catShootQ>0&&TA.catShootQ-QA<=0&&__spOv("catShoot",.5,1);
 TA.catAirQ>0&&TA.catAirQ-QA<=0&&__spOv("catAir",.5,1);
 TA.pullT<=0&&TA.pullT>-QA&&TA.pullOK&&(TA.pullOK=!1,__spOv("wPullOK",.4,1),TA.carryT=1.2),
  TA.carryT>0&&(TA.carryT-=QA,TA.carryT<=0&&TA.pullT<=0&&__spOv("cCarriedUp",1.4,1));
 TA.comboT>1.1&&(TA.combo=0);
 /* v6.5 seal after finisher: variant by target position (ch.6.4) */
 TA.finT<=0&&TA.finT>-QA&&TA.finUsed&&(TA.finUsed=0,__spSeal());
 TA.dive=JB;
 let WA=TA.wall;
 WA.cool-=QA;
 // --- wall system ---------------------------------------------------------
 if(WA.on){TA.mode="wall",WA.t+=QA,WA.mvT-=QA,WA.climbT-=QA;
  if(WA.mantleT>0){WA.mantleT-=QA,k.set(0,0,0),
   T.lerp(WA.top,1-Math.exp(-QA*6.5)),
   WA.mantleT<=0&&(b=!0,TA.groundedT=0,TA.landVy=-1,WA.cool=.7)}
  else{__spWallBasis();
   let hb=Eg(T.clone().addScaledVector(WA.n,1.35),new gE().copy(WA.n).negate(),1.75,.32,!1,!0);
   if(!hb){__spWallOff(),k.copy(WA.n).multiplyScalar(-2),__spOv("wLeaveT",.4,1.2)}
   else{T.lerp(new gE().copy(hb.point).addScaledVector(WA.n,.5),Math.min(1,QA*12)),k.set(0,0,0);
    TA.spDn>0&&(TA.spDn+=QA,WA.charge=QD((TA.spDn-.24)/.72,0,1));
    WA.chargeStart=TA.spDn>0&&WA.charge<=.04?1:0;
    if(fwIn>0){let wE=T.clone().addScaledVector(WA.n,-.15);wE.y+=1.05;
     let Xr=Eg(wE,QE,2.5,.45,!1,!0);
     if(!Xr){let De=wE.clone().addScaledVector(WA.n,-.9);De.y+=2.45;
      let ww=Eg(De,C0,2.8,.3,!1,!0);
      ww&&ww.normal.y>.65&&(WA.top.copy(ww.point).addScaledVector(WA.n,.55),WA.mantleT=1.05,__spOv("wallRoof",1.05,1))}}
    if(WA.mantleT<=0){
     fwIn>0&&WA.mode==="crawl"&&WA.n.y<.18&&WA.t>T2.wall.walkToRunHoldMs/1e3&&TA.spDn<=0&&(WA.mode="run",WA.t=0,WA.runDir=og(__spCy(),0).dot(WA.right)>=0?1:-1,TA.ovCool<=0&&__spOv("wWalk2Run",.5,1));
     if(WA.mode==="run"){
      let GD=T2.wall.run;
      k.copy(WA.right).multiplyScalar(WA.runDir*GD),k.y=Math.max(-2.5,k.y-8*QA);
      let Xr=Eg(T.clone().addScaledVector(QE,1),k.clone().normalize(),1.5,.34,!1,!0);
      (!Xr||WA.t>3)?(Math.hypot(k.x,k.z)>8.5?
        /* v6.5 dossier ch.5.3: AutoEdgeJump -> wall_run_to_roof_air auto-vaults roof edges at speed */
        (k.copy(WA.right).multiplyScalar(WA.runDir*10.5).addScaledVector(WA.n,4.5).addScaledVector(QE,9.5),__spOv("wRunRoofAir",.5,1)):
        (k.copy(WA.right).multiplyScalar(WA.runDir*10.5).addScaledVector(WA.n,4.5).addScaledVector(QE,7.5),__spOv("wOut",.5,1)),
       b=!1,__spWallOff()):
       fwIn<0&&(WA.mode="crawl",TA.ovCool<=0&&__spOv("wRun2Walk",.5,1),k.set(0,0,0))
     }else{
      let GD=WA.up.clone().multiplyScalar(fwIn).addScaledVector(WA.right,sdIn);
      if(GD.lengthSq()>.03&&TA.spDn<=0){GD.normalize();
       let Xr=T2.wall.walk,De=Eg(T.clone().addScaledVector(QE,1.05),GD,Xr*QA+.06,.34,!1,!0);
       T.addScaledVector(GD,De?Math.max(0,De.distance-.035):Xr*QA),WA.mvT=.14,GD.y>0&&WA.climbT<=0&&(WA.climbN=(WA.climbN||0)%4+1,WA.climbT=SPDUR[WA.climbN===4?"climb3b":"climb"+WA.climbN]||.92)}
      k.set(0,0,0)}}}}}
 // --- wall attach probe ----------------------------------------------------
 else if(!TA.sw.attached&&!TA.zip.on&&WA.cool<=0&&TA.attackT<=0&&TA.finT<=0&&TA.ultT<=0&&TA.dodgeT<=0&&TA.ovT<=0){
  let wE=T.clone().addScaledVector(QE,1.05),
  Xr=k.lengthSq()>5?k.clone().normalize():og(__spCy(),__spCp()),
  De=b?(fwIn>0?1.02:0):k.y<5.5?1.3:0;
  if(De>0){let ww=Eg(wE,Xr,De,.34,!1,!0);
   if(ww&&ww.normal.y<.42&&ww.normal.y>-.62){
    let topHit=Eg(ww.point.clone().addScaledVector(ww.normal,.35).addScaledVector(QE,1.6),C0,2.4,.3,!1,!0);
    if(!(topHit&&topHit.normal.y>.7&&topHit.point.y<T.y+1.35)){
    WA.on=!0,WA.t=0,WA.charge=0,WA.mvT=0,WA.mantleT=0,WA.n.copy(ww.normal),__spWallBasis();
    let br=Math.hypot(k.x,k.z);
    if(!b&&br>8.5){WA.runDir=k.dot(WA.right)>=0?1:-1,WA.mode="run",k.copy(WA.right).multiplyScalar(WA.runDir*Math.min(br,T2.wall.run)),k.y=Math.min(k.y,2)}
    else WA.mode="crawl",k.set(0,0,0);
    T.copy(ww.point).addScaledVector(WA.n,.5),TA.airT=0,TA.dive=!1,
    __spOv(b?"idle2Wall":"toWall",.42,1.1),i.scuff(T.clone(),WA.n),b=!1}}}}
 // jump is consumed FIRST so a pending jump is never pre-empted by the swing cast
 if(TA.jumpBuf>0&&b&&!TA.sw.attached&&!TA.zip.on&&!TA.wall.on&&TA.attackT<=0&&TA.finT<=0&&TA.ultT<=0&&TA.dodgeT<=0){
  k.y=Math.hypot(k.x,k.z)<3?15.1:13.4,TA.highJump=Math.hypot(k.x,k.z)<3,TA.runJump=Math.hypot(k.x,k.z)>=3,TA.dashLaunch=Math.hypot(k.x,k.z)>13,TA.swOutT=0,TA.outWallT=0,TA.jumpBuf=0,TA.jumpT=0,b=!1,TA.airT=0,sA=Math.max(sA,.012),i.scuff(T.clone(),dB)}
 let FQ=fwIn||sdIn;
 // --- swing cast (LMB held): TASM2 fact fix - the web NEVER attaches to a
 //     building; it fires to a VIRTUAL anchor in the sky ahead of travel.
 //     v6.6 SS2.4-1 (CheckInstantAction, dossier ch.12.1): the environment is
 //     tested BEFORE attaching - a downward surface probe under the arc-bottom
 //     column enforces arc-bottom clearance rope <= (anchor.y-surfH)-3.2.
 //     Too long = reel the rope in; cannot clear = raise the anchor
 //     (InstantToWebDrag-style lift, capped); tall wall ahead = refuse the
 //     cast and play FailSwing (dossier behavior for a broken swing). ---
 if(TA.lmb&&!TA.sw.attached&&!TA.zip.on&&TA.sw.cool<=0&&TA.webCastT<=0&&TA.attackT<=0&&TA.finT<=0&&TA.ultT<=0){
  let pg=uQ(),hs2=Math.hypot(k.x,k.z),
  fw2=hs2>3?new gE(k.x/hs2,0,k.z/hs2):og(__spCy(),0),
  hit=new gE().copy(pg).addScaledVector(fw2,12);hit.y=pg.y+30;
  let rope0=pg.distanceTo(hit),
  pr=Eg(new gE(hit.x,hit.y+.4,hit.z),C0,rope0+T2.swing.clearPad,.3,!1,!0),
  surfH=pr?hit.y+.4-pr.distance:hit.y-rope0-T2.swing.clearPad,
  maxRope=pr?pr.distance-.4-T2.swing.clearPad:rope0,refuse=!1;
  if(maxRope<T2.swing.ropeMin){
   // SS2.4-1 raise: put the anchor above the blocker so the arc bottom
   // clears it (InstantToWebDrag-style lift, ch.12.1); the down-probe can
   // never report a surface above pg.y+30.4, so the raised rope always fits
   // the silk budget - refuse stays reserved for pathological geometry
   hit.y=surfH+T2.swing.ropeMin+T2.swing.clearPad,rope0=pg.distanceTo(hit),maxRope=T2.swing.ropeMin,
   rope0>T2.swing.ropeMax&&(refuse=!0)}
  if(refuse)TA.sw.cool=.9,TA.sw.surfH=surfH,TA.sw.refusN=(TA.sw.refusN||0)+1,__spOv("swFail",.5,1);
  else{
  TA.webCastT=.06,TA.wall.on&&__spWallOff();
  TA.sw.attached=!0,TA.sw.t=0,TA.sw.quitT=0,TA.sw.hasBot=!1,TA.sw.stuckT=0,TA.sw.anchor.copy(hit),TA.sw.rope=QD(rope0,T2.swing.ropeMin,T2.swing.ropeMax),TA.sw.ropeTo=maxRope<rope0?maxRope:0,TA.sw.reelT=TA.sw.ropeTo?TA.sw.rope-TA.sw.ropeTo:0,TA.sw.surfH=surfH,TA.sw.side=TA.sw.side^1,TA.sw.fromGround=b,TA.swOutT=0,TA.outWallT=0,TA.wallJumpT=9;
  TA.sw.kind=TA.sw.first?"first":b?(TA.sw.groundAlt=!TA.sw.groundAlt,"ground"+(TA.sw.groundAlt?"Up":"")):
   fwIn<0?"back":k.y<-13?"para":sdIn>0?"right":sdIn<0?"left":("rh"+((TA.sw.rhN++%4)+1));
  TA.sw.first=!1,TA.sw.startD=SPDUR[TA.sw.kind==="first"?"swFirst":TA.sw.kind==="ground"?"swStartG":TA.sw.kind==="groundUp"?"swStartGUp":TA.sw.kind==="left"?"swStartL":TA.sw.kind==="right"?"swStartR":TA.sw.kind==="both"?"swBoth":TA.sw.kind==="back"?"swBackSp":TA.sw.kind==="para"?"swStartPara":TA.sw.kind==="rh1"?"swRh1":TA.sw.kind==="rh2"?"swRh2":TA.sw.kind==="rh3"?"swRh3":TA.sw.kind==="rh4"?"swRh4":"swStart"]||.34,TA.swVertAlt=!TA.swVertAlt;
  b?(k.addScaledVector(dB,6.8),k.y=Math.max(k.y,7.8),b=!1):k.addScaledVector(dB,2.4);
  // SS2.4-5 entry energy: applied AFTER the clearance decision, oriented along
  // the camera heading - a standstill cast still produces a full arc
  {let GD2=new gE().copy(T).addScaledVector(QE,1.05).sub(TA.sw.anchor).normalize(),
   vt=k.clone().addScaledVector(GD2,-k.dot(GD2)),ts=vt.length();
   if(ts<9&&TA.sw.rope>10){vt.lengthSq()<.5?vt.copy(og(__spCy(),0)):vt.normalize(),
    k.addScaledVector(vt,(9-ts)*.9)}}}}
 // --- swing pendulum: TASM2 rope constraint (conservative) -----------------
 if(TA.sw.attached){TA.sw.t+=QA,TA.mode="swing";
  {let _sd=H("KeyS");TA.swRecT-=QA,!_sd&&TA.swDown&&(TA.swRecT=(k.length()<7?SPDUR.swMoveDown2Idle:SPDUR.swHeadFix)||.55),TA.swDownT=_sd?(TA.swDownT||0)+QA:0,TA.swDown=_sd}
  TA.sw.t>TA.sw.startD&&TA.sw.t-QA<=TA.sw.startD&&TA.ovCool<=0&&__spOv("swStart2Head",.5,1);
  k.y-=20.5*QA;
  let GD=new gE().copy(T).addScaledVector(QE,1.05).sub(TA.sw.anchor),Xr=GD.length();
  GD.divideScalar(Xr||1);
  TA.swVert=GD.y<-.8&&Xr>14;
  Xr>10&&GD.y<-.3&&(TA.sw.hasBot=!0);
  // plane steering: rotate the tangential velocity toward the drawn camera
  // heading, tangential SPEED preserved (length-restore, no energy gain)
  {let vt=k.clone().addScaledVector(GD,-k.dot(GD)),vts=vt.length();
   if(vts>3&&Xr>5){let fw=og(__spCy(),0),fwT=fw.clone().addScaledVector(GD,-fw.dot(GD));
    if(fwT.lengthSq()>.05){fwT.normalize();
     let mix=Math.min(1,1.7*QA),nv=vt.clone().multiplyScalar(1-mix).addScaledVector(fwT,mix);
     if(nv.lengthSq()>1e-3){let rad=k.dot(GD);
      k.copy(GD).multiplyScalar(rad).addScaledVector(nv.normalize(),vts)}}}}
  {let vt3=k.clone().addScaledVector(GD,-k.dot(GD)),v3=vt3.length();
   TA.sw.t<T2.swing.startAcc&&v3>1&&v3<25&&k.addScaledVector(vt3.normalize(),v3*(T2.swing.startAccRate/T2.swing.startAcc)*QA);
   (fwIn||sdIn)||v3>1&&k.addScaledVector(vt3.normalize(),-v3*T2.swing.slowDown*QA);
   // v6.6 SS2.4-2 stuck-swing watchdog: geometry-pinned (spd<3, no descend
   // intent, no clearance reel) for > 2 game-s -> dossier FailSwing, so a
   // dead dangle can never last
   TA.sw.stuckT=v3<3&&!TA.swDown&&TA.sw.reelT<=0&&TA.sw.t>1?TA.sw.stuckT+QA:0;
   TA.sw.stuckT>T2.swing.watchdog&&(__spOv("swFail",.5,1),__spDetach(!1),TA.sw.cool=.6)}
  // rope control: SS2.4-1 clearance reel (rope -> ropeTo at reelRate), S pays
  // out (descend), slight passive slack
  TA.sw.reelT>0&&(TA.sw.rope=Math.max(TA.sw.ropeTo,TA.sw.rope-T2.swing.reelRate*QA),TA.sw.reelT=TA.sw.rope>TA.sw.ropeTo?TA.sw.rope-TA.sw.ropeTo:0);
  TA.sw.rope=QD(TA.sw.rope+QA*(TA.swDown?3.4:0),T2.swing.ropeMin,T2.swing.ropeMax);
  if(Xr>TA.sw.rope){let De=Xr-TA.sw.rope;T.addScaledVector(GD,-De);
   let ww=k.dot(GD);ww>0&&k.addScaledVector(GD,-ww);
   // angle-gated assist: only under the anchor, away from the cap
   let vt2=k.clone().addScaledVector(GD,-k.dot(GD));
   GD.y<-.32&&vt2.length()<24&&vt2.lengthSq()>1&&k.addScaledVector(vt2.normalize(),5.2*QA)}
  k.lengthSq()>3025&&k.setLength(T2.swing.speedMax);
  // hedgehop: chest-high obstacle right under the arc
  if(TA.ovCool<=0&&k.length()>12){let hh=Eg(T.clone().addScaledVector(QE,1.1),k.clone().normalize(),2.6,.4,!1,!0);
   hh&&hh.point.y<T.y+1.7&&__spOv("swHedgehop",.55,1.25)}
  // TASM2 cadence: one web = one arc; past the bottom and rising away the
  // web lets go by itself, holding the button chains the next cast
  if(TA.sw.hasBot&&GD.y>-.14){__spDetach(!1),TA.sw.cool=TA.lmb?.14:.26}
  // v6.6 SS2.4-3 rooftop-aware street-drag: downward ray (any surface),
  // not the street-only M.ground - near-roof-and-slow lets go over any deck
  let dH=Eg(new gE(T.x,T.y+.6,T.z),C0,8.2,.3,!1,!0),gH=dH?dH.point.y:M.ground(T.x,T.z);
  (T.y<gH+2.2&&k.length()<9)&&__spDetach(!1);
  TA.sw.t>12&&k.lengthSq()<9&&__spDetach(!1)}
 // --- zip grapple physics ---
 else if(TA.zip.on){TA.zip.t+=QA,TA.mode="zip";
  TA.zip.t>.55&&TA.ovCool<=0&&Math.random()<.35&&__spOv(["zipGyroL","zipGyroR","zipRotL","zipRotR"][Math.random()*4|0],.7,1.1);
  let GD=new gE().copy(TA.zip.dir).multiplyScalar(Math.min(30,11+T.distanceTo(TA.zip.target)*.55));
  k.lerp(GD,1-Math.exp(-QA*8.5)),k.lengthSq()>1600&&k.setLength(40);
  let Xr=uQ().distanceTo(TA.zip.target);
  (Xr<4.6||TA.zip.t>3)&&__spZipCancel();
  TA.zip.on===!1&&(k.multiplyScalar(.32),k.y=Math.max(k.y,4.6),TA.zip.endT=SPDUR[TA.zip.endK==="run"?"zip2Run":TA.zip.endK==="crouch"?"zip2Cr":"zipLand"]||.5)}
 // --- ground locomotion / airborne ---
 else if(!TA.wall.on){TA.mode=b?"ground":"air";
  if(b){TA.airT=0;
   if(TA.dodgeT>0){k.x=Og(k.x,TA.dodgeV.x,26,QA),k.z=Og(k.z,TA.dodgeV.z,26,QA),k.y=Math.max(-34,k.y-34*QA)}
   else if(TA.finT>0||TA.ultT>0||TA.ctrT>0||TA.attackT>.15){k.x=Og(k.x,0,22,QA),k.z=Og(k.z,0,22,QA),k.y=Math.max(-34,k.y-34*QA)}
   else{
    let GD=og(__spCy(),0).multiplyScalar(fwIn).addScaledVector(dB,sdIn*.96);
    GD.lengthSq()>1&&GD.normalize();
    TA.crouch&&(FQ||TA.attackT>0)&&(TA.crouch=!1);
    TA.dashT=zQ&&fwIn>0?TA.dashT+QA:0;
    let Xr=(zQ?(TA.dashT<T2.dashPrepMs/1e3?T2.run:T2.run+Math.min(T2.dash-T2.run,(TA.dashT-T2.dashPrepMs/1e3)*T2.dashAcc)):T2.run)*(fwIn<0?.55:1);
    FQ?(TA.moveT=0,TA.stoppedT=0):(TA.moveT+=QA,TA.stoppedT+=QA),
    TA.comboT<1.4&&FQ&&TA.stoppedT<.02&&TA.ovCool<=0&&__spOv("idle2Run",.4,1.2);
    k.x=Og(k.x,GD.x*Xr,17,QA),k.z=Og(k.z,GD.z*Xr,17,QA),k.y=Math.max(-34,k.y-34*QA);
    TA.landT>0&&!TA.landRoll&&(k.x=Og(k.x,0,10,QA),k.z=Og(k.z,0,10,QA));
    if(TA.jumpBuf>0){k.y=Math.hypot(k.x,k.z)<3?15.1:13.4,TA.highJump=Math.hypot(k.x,k.z)<3,TA.runJump=Math.hypot(k.x,k.z)>=3,TA.dashLaunch=Math.hypot(k.x,k.z)>13,TA.swOutT=0,TA.outWallT=0,TA.jumpBuf=0,TA.jumpT=0,b=!1,TA.airT=0,sA=Math.max(sA,.012),i.scuff(T.clone(),dB)}
    else TA.vaultCool<=0&&TA.attackT<=0&&TA.dodgeT<=0&&k.length()>7.5&&__spVault()}}
  else{TA.airT+=0;
   TA.airT<.22&&TA.speedPrev>11&&k.y<1.5&&TA.ovCool<=0&&__spOv(Math.random()<.3?"pkRoofStar":"pkRoof",.7,1.15);
   let GD=og(__spCy(),0).multiplyScalar(fwIn).addScaledVector(dB,sdIn*.96);
   /* v6.5 straight-up pull-up (StraightUp_1/2 per-tier magnitudes, ch.12.2) */
   if(TA.stUpT>0){let ar=(TA.stUpStage===2?T2G.stUp2:T2G.stUp1)[Math.min(3,T2G.stUpTier|0)]||T2G.stUp1[0];
    k.y=Math.min(T2G.stUpVmax,k.y+(-ar)*QA)}
   else if(JB){GD.lengthSq()>0&&(GD.normalize(),k.x+=GD.x*T2.jump.diveInertial*QA,k.z+=GD.z*T2.jump.diveInertial*QA),
    k.y=Math.max(-T2.jump.diveMax,k.y-T2.jump.diveG*QA),
    k.length()>T2.jump.diveMax&&k.setLength(T2.jump.diveMax)}
   else if(TA.swOutT>0){GD.lengthSq()>0&&(GD.normalize(),k.x+=GD.x*T2.jump.fallInertialF*QA,k.z+=GD.z*T2.jump.fallInertialS*QA),
    k.y=Math.max(-T2.jump.diveMax,k.y-(k.y>0?TA.swOutG||46:T2.swing.outGFall)*QA)}
   else if(k.y>0){let cap=TA.dashLaunch?T2.jump.dashMax:T2.jump.jumpMax,hs0=Math.hypot(k.x,k.z);
    if(GD.lengthSq()>0&&hs0<cap){GD.normalize(),k.x+=GD.x*T2.jump.inertial*QA,k.z+=GD.z*T2.jump.inertial*QA;
     let hs1=Math.hypot(k.x,k.z);hs1>cap&&(k.x*=cap/hs1,k.z*=cap/hs1)}
    let hs2=Math.hypot(k.x,k.z);
    hs2>cap&&(hs2=Math.max(cap,hs2-T2.jump.inertial*QA),k.x*=hs2/Math.hypot(k.x,k.z),k.z*=hs2/Math.hypot(k.x,k.z)),
    k.y=Math.max(-53,k.y-(TA.wallJumpT<1.5?Math.min(T2.wall.wallJumpG0+T2.wall.wallJumpGAcc*TA.wallJumpT,T2.wall.wallJumpGMax):+H("Space")?T2.jump.holdG:TA.runJump?T2.jump.runG:T2.jump.idleG)*QA)}
   else{k.y=Math.max(-T2.jump.fallMax,k.y-(TA.wallJumpT<1.5?Math.min(T2.wall.wallJumpG0+T2.wall.wallJumpGAcc*TA.wallJumpT,T2.wall.wallJumpGMax):TA.outWallT>0?T2.wall.outOfWallG:T2.jump.idleG)*QA),
    GD.lengthSq()>0&&(GD.normalize(),k.x+=GD.x*T2.jump.fallInertialF*QA,k.z+=GD.z*T2.jump.fallInertialS*QA)}}}
 // finisher / ultimate pulses + lock
 if(TA.finT>0){let _fb=(SPDUR.fin3||1.87)/.95;if(TA.finPrev>_fb&&TA.finT<=_fb)__spFinPulse();TA.finPrev=TA.finT}
 if(TA.ultT>0){for(let pi=0;pi<3;pi++)TA.ultHits[pi]>0&&(TA.ultHits[pi]-=QA,TA.ultHits[pi]<=0&&__spUltPulse(pi));
  k.x=Og(k.x,0,20,QA),k.z=Og(k.z,0,20,QA),k.y=Math.max(-8,k.y-12*QA)}
 if(TA.skillT>0)for(let pi=0;pi<TA.skillHits.length;pi++){let ht=TA.skillHits[pi];
  if(ht>0){TA.skillHits[pi]=ht-QA;
   if(TA.skillHits[pi]<=0){let JB=og(__spCy(),0),zQ=new gE().copy(T).addScaledVector(JB,TA.skillKind==="Range"?11:2.2),
    DMG=TA.skillKind==="Heavy"?88:TA.skillKind==="Range"?46:TA.skillKind==="Float"?38:TA.skillKind==="Rush"?34:TA.skillKind==="Twist"?52:58;
    ZA.incidents&&ZA.incidents.area(zQ,TA.skillKind==="Range"?3.4:3.1,DMG*LA.damage,TA.skillKind==="Float"?new gE(0,1,0):JB,TA.skillKind==="Twist"?"web":"melee"),
    s.hit(zQ,JB,1.6,!0),e.combat("hit"),sA=Math.max(sA,.09),
    TA.skillKind==="Rush"&&pi===0&&(k.addScaledVector(JB,8.5),TA.moveT=0)}}}
 // --- integrate + capsule sweep (shared world colliders) ---
 mQ=Math.max(0,mQ-QA),TA.prevB=b;
 let GD2=k.clone().multiplyScalar(QA);
 if(GD2.lengthSq()>1e-10){let Xr=GD2.clone().normalize(),De=GD2.length(),ww=null;
  for(let br of[.39,.975,1.56]){let UT=Eg(T.clone().addScaledVector(QE,br),Xr,De+.004,.38,!1,!0);UT&&(!ww||ww.distance>UT.distance)&&(ww=UT)}
  if(!ww)T.add(GD2);
  else{let br=Math.max(0,ww.distance-.009);T.addScaledVector(Xr,br);
   let UT=ww.normal,Mc=Math.min(0,k.dot(UT)),Dv=k.y;
   k.addScaledVector(UT,-Mc),ww.normal.y>.7&&k.y<0&&(b=!0,TA.landVy=Math.min(Dv,TA.prevVy),k.y=Math.max(k.y,-2),
    TA.diveLand=TA.dive,TA.dive=!1),
   ww.normal.y>.7&&Dv<-17&&(e.impact(),i.scuff(T.clone(),dB),sA=Math.max(sA,.09));
   let TQ=k.clone().multiplyScalar(QA*(1-Math.min(1,br/De)));
   if(TQ.lengthSq()>1e-6){let Ei=TQ.length(),ti=TQ.normalize(),qb=null;
    for(let Og2 of[.39,.975,1.56]){let rA2=Eg(T.clone().addScaledVector(QE,Og2),ti,Ei,.38,!1,!0);rA2&&(!qb||qb.distance>rA2.distance)&&(qb=rA2)}
    T.addScaledVector(ti,qb?Math.max(0,qb.distance-.008):Ei)}}}
 // --- ground probe (deck/structure standing) ---
 if(!b&&!TA.zip.on&&!TA.sw.attached&&!TA.wall.on&&k.y<=0&&k.y>-1.05){
  let Xr=Eg(T.clone().addScaledVector(QE,.39),C0,.045,.38,!1,!0);
  Xr&&Xr.normal.y>.7&&(T.y+=.031-Xr.distance,k.y=0,b=!0,TA.landVy=Math.min(TA.prevVy,-1),
   TA.diveLand=TA.dive,TA.dive=!1)}
 // --- terrain clamp / water / city limits / ceiling ---
 let Mc=M.ground(T.x,T.z);
 if(T.y<=Mc+.025){
  TA.landVy=Math.min(TA.prevVy,k.y),!TA.prevB&&TA.dive&&(TA.diveLand=!0,TA.dive=!1),
  T.y=Mc+.021,k.y=Math.max(0,k.y);
  if(M.ground.isWater(T.x,T.z))T.y=Math.max(T.y,Mc+.2);
  b=!0,TA.swOutT=0}
 T.y>Cf&&(T.y=Cf,k.y=Math.min(0,k.y),TA.sw.attached&&(__spOv("swFail",.5,1),__spDetach(!1)),TA.zip.on&&__spZipCancel(),TA.wall.on&&__spWallOff());
 (Math.abs(T.x)>895||T.z>895||T.z<-1311)&&(T.x=QD(T.x,-895,895),T.z=QD(T.z,-1311,895),TA.sw.attached&&__spDetach(!1),TA.zip.on&&__spZipCancel(),TA.wall.on&&__spWallOff(),gQ("City limits   /   R to return",1.4));
 (FA.hover(T,k)||KA.reject(T,k))&&(TA.sw.attached&&__spDetach(!1),TA.zip.on&&__spZipCancel(),TA.wall.on&&__spWallOff(),k.y=Math.max(k.y,2),b=!1);
 // wall ends the moment the body stands (terrain, deck, mantle completion)
 b&&TA.wall.on&&(TA.ov==="wallRoof"&&TA.ovT>0||__spOv("wGround",.5,1.1),__spWallOff());
 // --- body yaw: Spider-Man turns his BODY toward movement/velocity/the wall;
 //     the camera yaw stays with the mouse (no feedback, no auto-orbit) ---
 {let TQ;
  if(TA.wall.on)TQ=Math.atan2(WA.n.x,WA.n.z);
  else if(TA.finT>0||TA.ultT>0||TA.ctrT>0||TA.attackT>0){let Dv=og(__spCy(),0);TQ=Math.atan2(-Dv.x,-Dv.z)}
  else if(TA.dodgeT>0)TQ=Math.atan2(-TA.dodgeV.x,-TA.dodgeV.z);
  else if(TA.sw.attached||TA.zip.on||!b){let Dv=Math.hypot(k.x,k.z);TQ=Dv>2.2?Math.atan2(-k.x,-k.z):null}
  else if(FQ){let Dv=og(__spCy(),0).multiplyScalar(fwIn).addScaledVector(dB,sdIn*.96);
   TQ=Dv.lengthSq()>.04?Math.atan2(-Dv.x,-Dv.z):null}
  else TQ=null;
  if(TQ!=null){let Dv=Math.atan2(Math.sin(TQ-TA.myaw),Math.cos(TQ-TA.myaw));
   TA.myaw+=Dv*(1-Math.exp(-QA*(TA.wall.on?15:b?11.5:4.8)))}}
 // --- turnback one-shot: sharp reversal while running plays the TASM2 turn clip ---
 if(b&&FQ&&TA.attackT<=0&&TA.dodgeT<=0&&TA.ovCool<=0&&k.length()>6.5){
  let TQ=og(__spCy(),0).multiplyScalar(fwIn).addScaledVector(dB,sdIn*.96);
  if(TQ.lengthSq()>.04){TQ.normalize();
   let Dv=k.length(),ww=k.x/Dv,k8=k.z/Dv,De=TQ.x*ww+TQ.z*k8;
   if(De<-.55){let qQ2=ww*TQ.z-k8*TQ.x;__spOv(qQ2>0?"turnR":"turnL",.42)}}}
 // --- shared output flags (camera/HUD/audio world hooks read these) ---
 p=!1,KB=!1,CB=0,O=0,Y=0,_=0,tA=0,mQ=0,AQ=2,rQ=0,sB=2,VA=0,IB=0,GA=0,uA=0,gA=0,PA=!1,Xg=0,hg=0;
 MB=Og(MB,zQ&&b?1:0,10,QA),S=Og(S,TA.sw.attached?sdIn*.34:0,7,QA),x=Og(x,0,7,QA),JA=Og(JA,sdIn,9,QA),RA=Og(RA,0,7,QA),OA=k.length(),sA=Math.max(0,sA-QA*2.2),aA=Math.max(0,aA-QA*3);
 // v6: combat-idle entry + idle fidgets
 TA.comboT<1.4&&TA.attackT<=0&&!TA.gfiSet&&(TA.gfiSet=!0,__spOv("idle2NI",.35,1));
 TA.comboT>1.4&&(TA.gfiSet=!1);
 if(b&&TA.attackT<=0&&TA.finT<=0&&TA.ctrT<=0&&TA.dodgeT<=0&&!TA.sw.attached&&!TA.zip.on&&!TA.wall.on){
  FQ?TA.idleFxT=0:TA.idleFxT+=QA;
  TA.idleFxT>7&&TA.speed<2&&(TA.fxN=((TA.fxN||0)+1)%4,__spOv(TA.fxN===3?"cTalk":TA.fxN===2?"sign":TA.fxN===1?"idleTricky":"idle2I",1.4,1),TA.idleFxT=0)}
 // --- landing bookkeeping ---
 if(!TA.prevB&&b&&TA.prevVy<-8){
  i.scuff(T.clone(),dB),TA.prevVy<-17&&(e.impact(),sA=Math.max(sA,.085));
  {let lr=Math.hypot(k.x,k.z)>11||TA.prevVy<-26,hs=Math.hypot(k.x,k.z);
   /* v6.5: air-combat landing catches with the float_fight_fallon family (MCAerialCombo Falling) */
   TA.landFloat=TA.airAtkT>0?(TA.prevVy<-18?1:2):0,
   TA.airAtkT=0,TA.airStage=0,TA.swOutT=0,TA.stUpT=0,TA.stUpStage=0,
   TA.landRoll=lr,TA.landDive=TA.diveLand&&!lr&&hs<7,
   TA.landT=TA.landFloat?SPDUR[TA.landFloat===1?"airFall1":"airFall2"]||1.2:lr?SPDUR.roll||1:TA.landDive?SPDUR.diveStraight||1.67:TA.highJump?SPDUR.jumpHiEnd||.67:TA.landVy<-24&&!lr&&!TA.diveLand?SPDUR.cHurtLie||1.067:TA.landVy<-17?SPDUR.landB||.73:TA.landVy<=-8.2&&TA.speedPrev<9?(TA.speedPrev<3?SPDUR.jumpIdleEnd:SPDUR.jumpEnd)||.73:SPDUR.landS||.73,
   TA.diveLand=!1,
   /* v6.5 ch.13: "enemy attacks won't end combos and Super Status until Spidey is down" */
   TA.landVy<-24&&!lr&&(TA.superT=0,TA.oneHit=0,__spSuperSync())}
  TA.sw.quitT>0&&(TA.sw.quitT=0)}
 TA.speedPrev=k.length(),TA.prevVy=k.y}
if(typeof globalThis<"u")globalThis.__SPD=()=>({mode:SP.mode,swing:SP.sw.attached,rope:+SP.sw.rope.toFixed(1),swReel:SP.sw.reelT>0?1:0,swStuck:+(SP.sw.stuckT||0).toFixed(2),swSurf:SP.sw.surfH?+SP.sw.surfH.toFixed(1):0,swRefuse:SP.sw.refusN||0,zip:SP.zip.on,grounded:b,fly:p,suit:m,jsMode:J,
 pos:[+T.x.toFixed(1),+T.y.toFixed(1),+T.z.toFixed(1)],vy:+k.y.toFixed(1),vel:+k.length().toFixed(1),yaw:+V.toFixed(2),
 cy:SP.cy==null?null:+SP.cy.toFixed(2),cp:SP.cp==null?null:+SP.cp.toFixed(2),idleT:+SP.idleT.toFixed(2),lean:+SP.lean.toFixed(2),
 myaw:SP.myaw==null?null:+SP.myaw.toFixed(2),shakeA:sA,
 wall:{on:SP.wall.on,mode:SP.wall.mode,charge:+SP.wall.charge.toFixed(2)},
 stance:__spStance()});
